"""
Module B — B5: feature engineering.

Turns the cleaned incident table into a machine-learning table where
**one row = one place-time cell** and the target is
"did a women-relevant crime occur in this cell during this period?"

This is the design that matters most in Module B, so here is the reasoning in plain words:

    The roadmap lists features like "500 m incident count", "time since last incident"
    and "distance to police station". None of those are properties of a *single incident* —
    they are properties of a *place at a moment in time*. So we chop the study area into
    a grid of time-space cells and describe each cell with past-only information.

    That also gives us the honest evaluation the roadmap asks for: train on earlier cells,
    test on later cells (time holdout), and test on held-out parts of the map
    (location holdout, K-Fold by spatial block).

Output
------
    module-b/data/features_grid.csv      one row per (cell, day)
    module-b/data/features_grid.parquet  same, smaller/faster if pyarrow is present
    module-b/features/feature_meta.json  column roles + build config

Owner: Member 4. Deliverable #6.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

# --------------------------------------------------------------------------------------
# Build configuration
# --------------------------------------------------------------------------------------
DATA_DIR = Path("module-b/data")
FEATURE_DIR = Path("module-b/data")

# Grid cell size in degrees.
#   0.005 deg latitude  = ~555 m
#   0.005 deg longitude = ~540 m at 12.96 N
# We round to ~500 m because that is the resolution the roadmap's "500 m incident count"
# feature is defined at, and it is a sensible walking-radius block.
CELL_DEG = 0.005

# Aggregation period. One row per cell per week keeps enough positives per cell to learn
# from (monthly would leave most cells at zero) while still giving ~400 time steps.
PERIOD = "W"  # 'W' = weekly, 'D' = daily

# How many past periods a rolling feature looks back. Only *past* periods are used, so
# nothing in a row can see its own future.
ROLLING_WINDOWS = (4, 12)   # 4 weeks, 12 weeks

# Coordinates are projected to metres for distance maths.
CRS_GEO = "EPSG:4326"
CRS_METRIC = "EPSG:32643"   # UTM zone 43N — correct for Karnataka


# --------------------------------------------------------------------------------------
def load_incidents(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["date"])
    df = df[df["in_modelling_window"] == 1].copy()
    # trailing spaces in station names would otherwise split groups
    df["police_station"] = df["police_station"].str.strip()
    return df


def assign_cells(df: pd.DataFrame) -> pd.DataFrame:
    """Snap each incident to its ~500 m grid cell, and give that cell an integer id."""
    df["cell_lat"] = (np.floor(df["latitude"] / CELL_DEG) * CELL_DEG).round(6)
    df["cell_lon"] = (np.floor(df["longitude"] / CELL_DEG) * CELL_DEG).round(6)
    df["cell_id"] = (
        df["cell_lat"].round(6).astype(str) + "_" + df["cell_lon"].round(6).astype(str)
    )
    # a week identifier that is a real date (the Monday of that week)
    df["period"] = df["date"].dt.to_period(PERIOD)
    df["period_start"] = df["period"].dt.start_time
    return df


def build_grid(inc: pd.DataFrame) -> pd.DataFrame:
    # Fixed geographical grid independent of crime records
    latitudes = np.arange(2582, 2603) * CELL_DEG
    longitudes = np.arange(15506, 15527) * CELL_DEG

    cells = pd.MultiIndex.from_product(
        [latitudes.round(6), longitudes.round(6)],
        names=["cell_lat", "cell_lon"]
    ).to_frame(index=False)

    cells["cell_id"] = (
        cells["cell_lat"].astype(str) + "_" +
        cells["cell_lon"].astype(str)
    )

    periods = pd.DataFrame({
        "period_start": pd.date_range(
            inc["period_start"].min(),
            inc["period_start"].max(),
            freq="W-MON"
        )
    })

    grid = cells.merge(periods, how="cross")

    print(
        f"  lattice: {len(cells)} cells x "
        f"{len(periods)} periods = {len(grid):,} rows"
    )

    return grid


def aggregate_counts(inc: pd.DataFrame) -> pd.DataFrame:
    """Per (cell, period): how many incidents of each kind."""
    g = inc.groupby(["cell_id", "period_start"])
    out = g.agg(
        n_incidents=("latitude", "size"),
        n_women_crime=("is_women_crime", "sum"),
        n_public_safety=("is_public_safety", "sum"),
        n_public_place=("is_public_place", "sum"),
        mean_severity=("severity", "mean"),
        n_stations=("unit_id", "nunique"),
    ).reset_index()
    return out


def add_target(grid: pd.DataFrame) -> pd.DataFrame:
    """
    Target = did at least one women-relevant crime happen in this cell this week?

    Why binary rather than a count: the counts are mostly 0 with a long thin tail, and a
    count model would be dominated by one or two dense cells. A binary "any event this
    week" label is stable, well-posed, and directly usable as a risk flag.
    """
    grid["target"] = (grid["n_women_crime"].fillna(0) > 0).astype("int8")
    return grid


def zero_fill_counts(grid: pd.DataFrame) -> pd.DataFrame:
    """
    Turn "no incident" from NaN into a real 0.

    The left-merge in main() only produces rows for cell-weeks that had an incident, so
    every quiet cell-week arrives as NaN. If that NaN is not replaced by 0, the very next
    shift() turns into NaN, then the one after, and the whole history feature block is
    destroyed — which is exactly what happened on the first build. A missing incident
    count means zero incidents, not unknown.
    """
    count_cols = ["n_incidents", "n_women_crime", "n_public_safety",
                  "n_public_place", "n_stations", "mean_severity"]
    for c in count_cols:
        if c in grid.columns:
            grid[c] = grid[c].fillna(0)
    grid["n_stations"] = grid["n_stations"].astype("int16")
    return grid


def add_lag_rolling(grid: pd.DataFrame) -> pd.DataFrame:
    grid = grid.sort_values(
        ["cell_id", "period_start"]
    ).reset_index(drop=True)

    by_cell = grid.groupby("cell_id", sort=False)

    for lag in (1, 2, 4):
        grid[f"n_women_crime_lag{lag}"] = (
            by_cell["n_women_crime"]
            .shift(lag).fillna(0).astype("float32")
        )

        grid[f"n_incidents_lag{lag}"] = (
            by_cell["n_incidents"]
            .shift(lag).fillna(0).astype("float32")
        )

    for w in ROLLING_WINDOWS:
        grid[f"women_crime_sum_{w}w"] = (
            by_cell["n_women_crime"]
            .transform(
                lambda s: s.shift(1).fillna(0)
                .rolling(w, min_periods=1).sum()
            ).astype("float32")
        )

        grid[f"incidents_mean_{w}w"] = (
            by_cell["n_incidents"]
            .transform(
                lambda s: s.shift(1).fillna(0)
                .rolling(w, min_periods=1).mean()
            ).astype("float32")
        )

    def weeks_since(s: pd.Series, cap: int = 104):
        out, counter = [], cap

        for v in s.fillna(0).values:
            out.append(min(counter, cap))
            counter = 0 if v > 0 else counter + 1

        return pd.Series(
            out, index=s.index, dtype="float32"
        )

    grid["weeks_since_last_women_crime"] = (
        by_cell["n_women_crime"]
        .transform(weeks_since)
    )

    grid["cell_women_crime_mean"] = (
        by_cell["n_women_crime"]
        .transform(
            lambda s: s.shift(1).expanding().mean()
        ).fillna(0)
    )

    grid["cell_incidents_mean"] = (
        by_cell["n_incidents"]
        .transform(
            lambda s: s.shift(1).expanding().mean()
        ).fillna(0)
    )

    return grid


def add_temporal(grid: pd.DataFrame) -> pd.DataFrame:
    ps = grid["period_start"]
    grid["month"] = ps.dt.month.astype("int8")
    grid["weekofyear"] = ps.dt.isocalendar().week.astype("int16")
    grid["year"] = ps.dt.year.astype("int16")
    grid["quarter"] = ps.dt.quarter.astype("int8")
    # cyclical encoding: December and January must be neighbours, which a raw 1..12 int
    # does not express
    grid["month_sin"] = np.sin(2 * np.pi * grid["month"] / 12).round(5)
    grid["month_cos"] = np.cos(2 * np.pi * grid["month"] / 12).round(5)
    grid["week_sin"] = np.sin(2 * np.pi * grid["weekofyear"] / 52).round(5)
    grid["week_cos"] = np.cos(2 * np.pi * grid["weekofyear"] / 52).round(5)
    return grid


def add_spatial(grid: pd.DataFrame, stations: pd.DataFrame) -> pd.DataFrame:
    """
    Static geography per cell: distance to the nearest police station, how many stations
    are within 2 km, and the cell's own coordinates.
    """
    # Why not pyproj: we only need distances across an 11 km box. A local
    # equirectangular projection centred on the study area is accurate to better than
    # 0.1 % over that span, and it removes a dependency a beginner would otherwise have
    # to install. (For anything bigger, switch to UTM 43N via pyproj.)
    LAT0, LON0 = 12.96, 77.58
    M_PER_DEG_LAT = 110_574.0
    M_PER_DEG_LON = 111_320.0 * np.cos(np.radians(LAT0))   # ~108,450 m at 12.96 N

    def to_xy(lon, lat):
        x = (np.asarray(lon) - LON0) * M_PER_DEG_LON
        y = (np.asarray(lat) - LAT0) * M_PER_DEG_LAT
        return x, y

    cells = grid[["cell_id", "cell_lat", "cell_lon"]].drop_duplicates().reset_index(drop=True)
    cx, cy = to_xy(cells["cell_lon"].values, cells["cell_lat"].values)
    sx, sy = to_xy(stations["station_lon"].values, stations["station_lat"].values)

    # brute-force distance matrix: ~1 k cells x ~1 k stations is trivially small
    d = np.sqrt((cx[:, None] - sx[None, :]) ** 2 + (cy[:, None] - sy[None, :]) ** 2)
    cells["dist_nearest_station_m"] = d.min(axis=1).round(1)
    cells["stations_within_2km"] = (d <= 2000).sum(axis=1).astype("int16")

    grid = grid.merge(cells, on=["cell_id", "cell_lat", "cell_lon"], how="left")

        # Calculate neighbouring incidents from previous week only
    nb = grid.copy()

    nb["row"] = (nb["cell_lat"] / CELL_DEG).round().astype(int)
    nb["col"] = (nb["cell_lon"] / CELL_DEG).round().astype(int)

    lookup = nb.set_index(
        ["period_start", "row", "col"]
    )["n_women_crime_lag1"]

    neighbour_counts = np.zeros(len(nb), dtype="float32")

    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr == 0 and dc == 0:
                continue

            keys = pd.MultiIndex.from_arrays([
                nb["period_start"],
                nb["row"] + dr,
                nb["col"] + dc
            ])

            neighbour_counts += (
                lookup.reindex(keys, fill_value=0)
                .to_numpy(dtype="float32")
            )

    grid["neighbour_women_crime"] = neighbour_counts

    return grid


def add_risk_class(grid: pd.DataFrame) -> pd.DataFrame:
    historical_mean = grid["cell_women_crime_mean"]

    percentile = grid.groupby("period_start")[
        "cell_women_crime_mean"
    ].rank(method="average", pct=True)

    grid["risk_class"] = np.select(
        [
            (historical_mean > 0) & (percentile >= 0.85),
            (historical_mean > 0) & (percentile >= 0.50),
            historical_mean > 0
        ],
        ["high", "medium", "low"],
        default="unknown"
    )

    return grid


FEATURE_COLS = [
    # history
    "n_women_crime_lag1", "n_women_crime_lag2", "n_women_crime_lag4",
    "n_incidents_lag1", "n_incidents_lag2", "n_incidents_lag4",
    "women_crime_sum_4w", "women_crime_sum_12w",
    "incidents_mean_4w", "incidents_mean_12w",
    "weeks_since_last_women_crime",
    "cell_women_crime_mean", "cell_incidents_mean",
    # geography
    "dist_nearest_station_m", "stations_within_2km", "neighbour_women_crime",
    "cell_lat", "cell_lon",
    # time
    "month_sin", "month_cos", "week_sin", "week_cos", "year",
]


def main() -> None:
    FEATURE_DIR.mkdir(parents=True, exist_ok=True)

    print("loading incidents...")
    inc = load_incidents(DATA_DIR / "study_area_incidents.csv")
    print(f"  {len(inc):,} rows in the 2016-2023 modelling window")

    inc = assign_cells(inc)
    print(f"  {inc['cell_id'].nunique():,} distinct ~500 m cells touched")

    print("building cell x period lattice...")
    grid = build_grid(inc)

    print("aggregating counts...")
    grid = grid.merge(aggregate_counts(inc),
                      on=["cell_id", "period_start"], how="left")
    grid = zero_fill_counts(grid)

    print("adding target...")
    grid = add_target(grid)

    print("adding lag / rolling history features...")
    grid = add_lag_rolling(grid)

    print("adding temporal features...")
    grid = add_temporal(grid)

    print("adding spatial features (distances to police stations)...")
    stations = pd.read_csv(DATA_DIR / "police_stations.csv")
    grid = add_spatial(grid, stations)

    print("adding risk class...")
    grid = add_risk_class(grid)

        # Exclude the first 12 weeks with insufficient history
    before = len(grid)

    first_period = grid["period_start"].min()
    cutoff = first_period + pd.Timedelta(weeks=12)

    grid = grid[
        grid["period_start"] >= cutoff
    ].reset_index(drop=True)

    print(f"  dropped {before - len(grid):,} warm-up rows")

    keep = (["cell_id", "cell_lat", "cell_lon", "period_start", "year", "month",
             "weekofyear", "quarter"]
            + FEATURE_COLS + ["target", "risk_class",
                              "n_women_crime", "n_incidents", "n_public_safety"])
    keep = list(dict.fromkeys(keep))  # dedupe, preserve order
    out = grid[[c for c in keep if c in grid.columns]].copy()

    csv_path = FEATURE_DIR / "features_grid.csv"
    out.to_csv(csv_path, index=False)
    print(f"\nwrote {csv_path}  ({len(out):,} rows x {len(out.columns)} cols)")

    try:
        out.to_parquet(FEATURE_DIR / "features_grid.parquet", index=False)
        print(f"wrote {FEATURE_DIR / 'features_grid.parquet'}")
        parquet = True
    except Exception as exc:      # pyarrow/fastparquet may be missing
        print(f"  (parquet skipped: {exc})")
        parquet = False

    meta = {
        "built_by": "module-b/features/build_features.py",
        "cell_deg": CELL_DEG,
        "cell_size_m_approx": 550,
        "period": PERIOD,
        "rolling_windows_weeks": list(ROLLING_WINDOWS),
        "crs_geographic": CRS_GEO,
        "crs_metric": CRS_METRIC,
        "n_rows": int(len(out)),
        "n_cells": int(out["cell_id"].nunique()),
        "n_periods": int(out["period_start"].nunique()),
        "target": "target (1 = >=1 women-relevant crime in this cell this week)",
        "positive_rate": round(float(out["target"].mean()), 4),
        "features": FEATURE_COLS,
        "leakage_guard": "all history features are shift(>=1) within cell_id",
        "not_available": ["hour_of_day (source has no clock time)",
                          "street_lighting", "poi_density (needs OSM, M3 task)"],
        "parquet_written": parquet,
    }
    meta_path = Path("module-b/features/feature_meta.json")
    meta_path.write_text(json.dumps(meta, indent=2))
    print(f"wrote {meta_path}")
    print(f"\npositive rate (share of cell-weeks with an event): "
          f"{meta['positive_rate']:.2%}")
    print(f"cells: {meta['n_cells']:,}   periods: {meta['n_periods']:,}")


if __name__ == "__main__":
    main()
