import json
from pathlib import Path

import numpy as np
import pandas as pd

from train import load, build_models, time_split


OUT = Path("module-b/models")
MODEL_VERSION = "logreg-v1.0"


def main():
    print("Loading feature dataset...")

    df, features = load()

    print("Splitting historical data...")

    train_df, test_df = time_split(df, test_year=2023)

    print("Training Logistic Regression model...")

    model = build_models()["logreg"]

    model.fit(
        train_df[features],
        train_df["target"]
    )

    print("Generating historical risk scores...")

    predictions = test_df.copy()

    predictions["model_score"] = model.predict_proba(
        test_df[features]
    )[:, 1]

    risk = predictions.groupby(
        ["cell_id", "cell_lat", "cell_lon"],
        as_index=False
    ).agg(
        model_score=("model_score", "mean"),
        weeks_evaluated=("model_score", "size")
    )

    # Check historical reporting coverage
    coverage = train_df.groupby("cell_id")[
        "n_incidents"
    ].sum()

    risk["historical_incidents"] = (
        risk["cell_id"].map(coverage).fillna(0)
    )

    known = risk["historical_incidents"] > 0

    # Convert model scores into relative percentile scores
    risk["risk_score"] = np.nan

    risk.loc[known, "risk_score"] = (
        risk.loc[known, "model_score"]
        .rank(method="average", pct=True)
        .round(4)
    )

    risk["risk_level"] = np.select(
        [
            known & (risk["risk_score"] >= 0.85),
            known & (risk["risk_score"] >= 0.50),
            known
        ],
        ["high", "medium", "low"],
        default="unknown"
    )

    risk["model_version"] = MODEL_VERSION
    risk["data_timestamp"] = "2023-12-31T23:59:59"
    risk["coverage"] = np.where(
        known,
        "Historical incident records available",
        "Insufficient historical records"
    )

    risk = risk.drop(columns=["model_score"])

    OUT.mkdir(parents=True, exist_ok=True)

    output_path = OUT / "risk_scores.csv"

    risk.to_csv(output_path, index=False)

    metadata = {
        "model": "Logistic Regression",
        "model_version": MODEL_VERSION,
        "training_period": "2016-2022",
        "scoring_period": "2023",
        "total_cells": len(risk),
        "score_type": "Relative historical risk percentile",
        "cell_deg": 0.005,
        "limitations": (
            "Based on historical reported incidents. "
            "Not a live crime prediction or safety guarantee."
        )
    }

    metadata_path = OUT / "risk_metadata.json"

    metadata_path.write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8"
    )

    print("\nRisk score export completed!")
    print("Total cells:", len(risk))

    print("\nRisk level distribution:")
    print(risk["risk_level"].value_counts())

    print("\nGenerated files:")
    print(output_path)
    print(metadata_path)


if __name__ == "__main__":
    main()