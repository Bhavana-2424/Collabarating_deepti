"""
Module B — B6/B7: model training and honest evaluation.

Trains the roadmap's model ladder on the cell-week feature table and evaluates it the
way the roadmap demands: **a time holdout and a location holdout**, not a random split.

Why the split choice is the whole game
--------------------------------------
A random train/test split on spatial data flatters the model badly. Neighbouring
cell-weeks are almost identical, so a random split lets the model memorise the map and
report an AUC that collapses in real use. So we report three numbers:

    1. TIME holdout      train 2016-2022, test 2023          <- "will it work next year?"
    2. LOCATION holdout  hold out whole columns of the map   <- "will it work on a new street?"
    3. baseline          always-predict-the-base-rate        <- "is it better than nothing?"

The last one is not optional. With a 1.1 % positive rate, PR-AUC looks impressive until
you see the baseline is already 0.011, and accuracy of 0.99 means nothing at all.

Usage
-----
    python module-b/models/train.py

Owner: Member 4. Deliverables #7.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score, brier_score_loss, confusion_matrix,
    f1_score, precision_score, recall_score, roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

DATA = Path("module-b/data/features_grid.csv")
OUT = Path("module-b/models")
RANDOM_STATE = 42

TARGET = "target"
# Columns that identify a row or would leak the label. Never feed these to a model.
DROP = [
    "cell_id",
    "period_start",
    "target",
    "risk_class",
    "n_women_crime",
    "n_incidents",
    "n_public_safety",
    "dist_nearest_station_m",
    "stations_within_2km"
]


def load() -> tuple[pd.DataFrame, list[str]]:
    df = pd.read_csv(DATA, parse_dates=["period_start"])
    feats = [c for c in df.columns if c not in DROP and df[c].dtype != object]
    print(f"rows: {len(df):,}   features: {len(feats)}   positives: {int(df[TARGET].sum()):,}"
          f" ({df[TARGET].mean():.2%})")
    return df, feats


# --------------------------------------------------------------------------------------
# Splits
# --------------------------------------------------------------------------------------
def time_split(df: pd.DataFrame, test_year: int = 2023):
    """Train on everything strictly before test_year, test on test_year."""
    tr = df[df["period_start"].dt.year < test_year]
    te = df[df["period_start"].dt.year == test_year]
    print(f"  TIME split  train {tr['period_start'].min().date()}..{tr['period_start'].max().date()}"
          f" ({len(tr):,})  |  test {te['period_start'].min().date()}..{te['period_start'].max().date()}"
          f" ({len(te):,})")
    return tr, te


def location_split(df: pd.DataFrame, n_blocks: int = 5, holdout_block: int = 0):
    """
    Hold out vertical strips of the map.

    The 403 cells sit on a regular grid, so we cut the map into `n_blocks` longitude
    bands and hold one out entirely. That answers "does this generalise to a street the
    model has never seen?", which a random split cannot answer.
    """
    lat = pd.to_numeric(df["cell_id"].str.split("_").str[0])
    lon = pd.to_numeric(df["cell_id"].str.split("_").str[1])
    col = ((lon - lon.min()) / (lon.max() - lon.min()) * n_blocks).astype(int).clip(0, n_blocks - 1)
    tr = df[col != holdout_block]
    te = df[col == holdout_block]
    print(f"  LOCATION split  held-out band {holdout_block}/{n_blocks}"
          f"  ({te['cell_id'].nunique()} cells): train {len(tr):,}  test {len(te):,}")
    return tr, te


# --------------------------------------------------------------------------------------
# Models — the roadmap ladder, plus a do-nothing baseline
# --------------------------------------------------------------------------------------
def build_models() -> dict:
    models = {
        "baseline_rate": None,   # handled specially
        "logreg": Pipeline([
            ("scale", StandardScaler()),
            ("clf", LogisticRegression(
                class_weight="balanced", max_iter=2000, random_state=RANDOM_STATE)),
        ]),
        "random_forest": RandomForestClassifier(
            n_estimators=300, min_samples_leaf=20, max_depth=14,
            class_weight="balanced_subsample", n_jobs=-1, random_state=RANDOM_STATE),
    }
    try:
        from xgboost import XGBClassifier
        models["xgboost"] = XGBClassifier(
            n_estimators=400, max_depth=4, learning_rate=0.05,
            subsample=0.8, colsample_bytree=0.8,
            scale_pos_weight=20, eval_metric="aucpr",
            n_jobs=-1, random_state=RANDOM_STATE, tree_method="hist",
        )
    except ImportError:
        print("  (xgboost not installed — skipping that rung of the ladder)")
    return models


def metrics(y: np.ndarray, p: np.ndarray, threshold: float) -> dict:
    yhat = (p >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, yhat, labels=[0, 1]).ravel()
    return {
        "n": int(len(y)),
        "positives": int(y.sum()),
        # ranking quality — does the model put risky cell-weeks near the top?
        "pr_auc": round(float(average_precision_score(y, p)), 4),
        "roc_auc": round(float(roc_auc_score(y, p)), 4),
        # decision quality at the chosen threshold
        "precision": round(float(precision_score(y, yhat, zero_division=0)), 4),
        "recall": round(float(recall_score(y, yhat, zero_division=0)), 4),
        "f1": round(float(f1_score(y, yhat, zero_division=0)), 4),
        # calibration — are the probabilities meaningful, or just a ranking?
        "brier": round(float(brier_score_loss(y, p)), 6),
        "tp": int(tp), "fp": int(fp), "fn": int(fn), "tn": int(tn),
    }


def prequential_eval(df: pd.DataFrame, feats: list[str], target_rate_recall: float = 0.60) -> dict:
    """
    Choose an operating threshold on the *training* period only, then score the test
    period once. Tuning the threshold on the test set is the second most common way to
    fake a good result, so we do not do it.
    """
    results = {}
    for split_name, (tr, te) in {
        "time": time_split(df),
        "location": location_split(df),
    }.items():
        Xtr, ytr = tr[feats].values, tr[TARGET].values
        Xte, yte = te[feats].values, te[TARGET].values
        base = float(ytr.mean())
        results[split_name] = {}

        # 0. the do-nothing baseline: every row gets the training base rate
        p0 = np.full(len(yte), base)
        results[split_name]["baseline_rate"] = metrics(yte, p0, threshold=1.1)

        models = build_models()
        for name, model in models.items():
            if model is None:
                continue
            if name == "logreg":
                Xtr_, Xte_ = Xtr, Xte
            else:
                Xtr_, Xte_ = Xtr, Xte
            model.fit(Xtr_, ytr)
            # Threshold picked on TRAIN probabilities only: take the score below which
            # only (1 - target_recall) of the *positive* training rows fall. This gives a
            # real operating point, instead of flagging 60 % of the whole map (which is
            # what a quantile of all scores would do).
            ptr = model.predict_proba(Xtr_)[:, 1]
            thr = float(np.quantile(ptr[ytr == 1], 1 - target_rate_recall))
            p = model.predict_proba(Xte_)[:, 1]
            m = metrics(yte, p, thr)
            m["threshold_from_train"] = round(thr, 4)
            results[split_name][name] = m
            print(f"    {name:14s} PR-AUC {m['pr_auc']:.4f}  ROC-AUC {m['roc_auc']:.4f}"
                  f"  P {m['precision']:.3f}  R {m['recall']:.3f}  (thr {thr:.3f})")
    return results


def feature_importance(df: pd.DataFrame, feats: list[str]) -> list[dict]:
    """Train the forest on the full table and report what it actually uses."""
    rf = RandomForestClassifier(
        n_estimators=400, min_samples_leaf=20, max_depth=14,
        class_weight="balanced_subsample", n_jobs=-1, random_state=RANDOM_STATE)
    rf.fit(df[feats].values, df[TARGET].values)
    imp = pd.Series(rf.feature_importances_, index=feats).sort_values(ascending=False)
    return [{"feature": k, "importance": round(float(v), 5)} for k, v in imp.items()]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    df, feats = load()

    print("\nevaluating (thresholds come from the training period only)...")
    results = prequential_eval(df, feats)

    print("\nfeature importance...")
    imp = feature_importance(df, feats)
    for row in imp[:10]:
        print(f"    {row['feature']:32s} {row['importance']:.4f}")

    report = {
        "generated_by": "module-b/models/train.py",
        "target": TARGET,
        "target_meaning": ">=1 women-relevant crime in this ~550 m cell this week",
        "n_rows": int(len(df)),
        "n_features": len(feats),
        "features": feats,
        "positive_rate": round(float(df[TARGET].mean()), 5),
        "splits": {
            "time": "train <=2022, test 2023",
            "location": "5 longitude bands, band 0 held out entirely",
        },
        "threshold_policy": (
            "operating threshold = 40th percentile of TRAIN probabilities "
            "(targets ~60% recall); never tuned on test"
        ),
        "metrics": results,
        "feature_importance_top15": imp[:15],
        "do_not_report": [
            "random-split accuracy (meaningless at 1.1% positives)",
            "accuracy from a majority-class predictor (would be 98.9% and useless)",
        ],
    }
    path = OUT / "metrics.json"
    path.write_text(json.dumps(report, indent=2))
    print(f"\nwrote {path}")

    # a compact human-readable table for the report
    lines = ["| split | model | PR-AUC | ROC-AUC | precision | recall | F1 |", "|---|---|---|---|---|---|---|"]
    for split, models in results.items():
        for name, m in models.items():
            lines.append(
                f"| {split} | {name} | {m['pr_auc']:.4f} | {m.get('roc_auc', float('nan')):.4f} "
                f"| {m.get('precision', float('nan')):.3f} | {m.get('recall', float('nan')):.3f} "
                f"| {m.get('f1', float('nan')):.3f} |")
    (OUT / "metrics_table.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nwrote {OUT / 'metrics_table.md'}")


if __name__ == "__main__":
    main()
