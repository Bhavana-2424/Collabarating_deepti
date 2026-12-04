"""
Module B — B2: data cleaning.

Turns the raw Karnataka Police FIR file into a clean, analysis-ready incident table
for the Bengaluru City core study area, plus a station reference table and a
district ranking table.

Usage
-----
    python module-b/preprocessing/clean.py --raw FIR_Details_Data.csv --out module-b/data

If you already have the pre-built extract in module-b/data/ you do NOT need to run
this — it is only needed to regenerate from the 547 MB original.

Owner: Member 4. Deliverable #3 in the roadmap.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

# --------------------------------------------------------------------------------------
# The study area, fixed by the screening in docs/data-sources.md §4.
# Bengaluru City core, 11 x 11 km, 47,171 incidents, 32 police stations.
# --------------------------------------------------------------------------------------
STUDY_BBOX = {
    "lat_min": 12.91,
    "lat_max": 13.01,
    "lon_min": 77.53,
    "lon_max": 77.63,
}

# Karnataka state bounding box. Anything outside is GPS noise and is dropped.
KARNATAKA_BBOX = {"lat_min": 10.5, "lat_max": 19.5, "lon_min": 73.5, "lon_max": 79.0}

# Modelling window. 2024 is a partial year in the source file, so it is excluded from
# training to stop the last period looking like a sudden crime collapse.
TRAIN_YEARS = (2016, 2023)
EXCLUDED_YEAR = 2024

# --------------------------------------------------------------------------------------
# Column handling
# --------------------------------------------------------------------------------------
RENAME = {
    "District_Name": "district",
    "UnitName": "police_station",
    "Unit_ID": "unit_id",
    "FIR_YEAR": "year",
    "FIR_MONTH": "month",
    "FIR_Day": "day",
    "FIR Type": "fir_type",
    "FIR_Stage": "fir_stage",
    "Complaint_Mode": "complaint_mode",
    "CrimeGroup_Name": "crime_group",
    "CrimeHead_Name": "crime_head",
    "Place of Offence": "place_of_offence",
    "Distance from PS": "distance_from_ps",
    "Beat_Name": "beat_name",
    "Village_Area_Name": "village_area",
    "Male": "victim_male",
    "Female": "victim_female",
    "Boy": "victim_boy",
    "Girl": "victim_girl",
    "VICTIM COUNT": "victim_count",
    "Accused Count": "accused_count",
    "Latitude": "latitude",
    "Longitude": "longitude",
}

# Dropped on purpose: direct identifiers (PII) and free text we must not republish.
DROP_PII = ["IOName", "KGID", "Internal_IO", "ActSection", "Arrested Male",
            "Arrested Female", "Arrested Count\tNo.", "Accused_ChargeSheeted Count",
            "Conviction Count"]

# Only these columns are ever needed. Loading all 34 columns of a 547 MB CSV
# exhausts memory on a 2 GB machine, so the reader is given an explicit list.
USECOLS = [
    "District_Name", "UnitName", "Unit_ID",
    "FIR_YEAR", "FIR_MONTH", "FIR_Day",
    "FIR Type", "FIR_Stage", "Complaint_Mode",
    "CrimeGroup_Name", "CrimeHead_Name",
    "Latitude", "Longitude",
    "Place of Offence", "Distance from PS", "Beat_Name", "Village_Area_Name",
    "Male", "Female", "Boy", "Girl", "VICTIM COUNT", "Accused Count",
]

# --------------------------------------------------------------------------------------
# Crime taxonomy -> the platform's safety labels
# --------------------------------------------------------------------------------------
# Tier 1 = an offence whose *legal definition* is a crime against a woman.
#         These are what the risk model is trained and scored on.
TIER1_GROUPS = {
    "MOLESTATION",
    "INSULTING MODESTY OF WOMEN (EVE TEASING)",
    "CRIMES RELATED TO WOMEN",
    "CRUELTY BY HUSBAND",
    "POCSO",
    "IMMORAL TRAFFIC",
    "SEXUAL HARASSMENT",
    "RAPE",
}
TIER1_HEADS = {
    "RAPE",
    "GANG RAPE",
    "RAPE WITH MURDER",
    "CUSTODIAL RAPE",
    "DOWRY HARASEMENT",
    "DOWRY PROHIBITION",
}

# Tier 2 = public-space offences that are not women-specific but dominate the street
#         risk a woman walking alone actually experiences. Used as a *secondary* signal
#         for the hotspot map and as features, never as the primary label.
TIER2_GROUPS = {
    "ROBBERY",
    "DACOITY",
    "BURGLARY - NIGHT",
    "BURGLARY - DAY",
    "CRIMINAL INTIMIDATION",
    "RIOTS",
    "CASES OF HURT",
    "ATTEMPT TO MURDER",
}

# Groups that are administrative / non-crime noise for our purposes.
NOISE_GROUPS = {
    "CrPC",
    "KARNATAKA POLICE ACT 1963",
    "KARNATAKA STATE LOCAL ACT",
    "COTPA, CIGARETTES AND OTHER TOBACCO PRODUCTS",
    "COPY RIGHT ACT 1957",
    "FAILURE TO APPEAR TO COURT",
    "NEGLIGENT ACT",
    "PUBLIC SAFETY",
    "MISSING PERSON",       # kept in the table, but NOT a crime against a woman
    "MOTOR VEHICLE ACCIDENTS NON-FATAL",
    "MOTOR VEHICLE ACCIDENTS FATAL",
}


def _norm(s: pd.Series) -> pd.Series:
    return s.astype(str).str.strip().str.upper()


def add_labels(df: pd.DataFrame) -> pd.DataFrame:
    """Add the tier flags and the binary modelling target."""
    group = _norm(df["crime_group"])
    head = _norm(df["crime_head"])

    df["is_women_crime"] = (
        group.isin(TIER1_GROUPS) | head.isin(TIER1_HEADS)
    ).astype("int8")

    df["is_public_safety"] = group.isin(TIER2_GROUPS).astype("int8")
    df["is_administrative"] = group.isin(NOISE_GROUPS).astype("int8")

    # A single severity-ish score for the map colour scale (0-3).
    df["severity"] = np.select(
        [
            head.isin({"RAPE", "GANG RAPE", "RAPE WITH MURDER", "CUSTODIAL RAPE"}),
            df["is_women_crime"] == 1,
            df["is_public_safety"] == 1,
        ],
        [3, 2, 1],
        default=0,
    ).astype("int8")

    return df


def add_time(df: pd.DataFrame) -> pd.DataFrame:
    """Day-level timestamp + calendar features. Hour is NOT available in this source."""
    df["date"] = pd.to_datetime(
        dict(year=df["year"], month=df["month"], day=df["day"]), errors="coerce"
    )
    bad = df["date"].isna().sum()
    if bad:
        print(f"  ! {bad} rows had an impossible date and were dropped")
        df = df[df["date"].notna()].copy()

    df["weekday"] = df["date"].dt.day_of_week.astype("int8")  # 0 = Monday
    df["weekday_name"] = df["date"].dt.day_name()
    df["day_of_year"] = df["date"].dt.day_of_year.astype("int16")
    df["quarter"] = df["date"].dt.quarter.astype("int8")
    df["is_weekend"] = (df["weekday"] >= 5).astype("int8")

    # Season: Karnataka's monsoon cycle, which drives street-crime patterns.
    df["season"] = pd.cut(
        df["month"], bins=[0, 5, 9, 11, 12],
        labels=["summer", "monsoon", "post_monsoon", "winter"],
    ).astype(str)

    # Shift-based time slot. The source has no hour, so this is a *daily* slot,
    # not a time-of-day slot. Documented as a limitation in the model card.
    df["time_slot"] = "day"  # placeholder: source granularity is one day

    return df


def add_place_flags(df: pd.DataFrame) -> pd.DataFrame:
    """Coarse public-vs-private flag from the free-text place description."""
    p = df["place_of_offence"].astype(str).str.lower()
    public_tokens = ("public place", "bus stand", "bus stop", "market", "road",
                     "street", "park", "conveyance", "bus", "railway", "station",
                     "junction", "circle", "playground", "temple", "mall")
    df["is_public_place"] = p.apply(
        lambda s: int(any(t in s for t in public_tokens))
    ).astype("int8")
    return df


def add_distance(df: pd.DataFrame) -> pd.DataFrame:
    """Parse the free-text "Distance from PS" into a number of kilometres."""
    s = df["distance_from_ps"].astype(str).str.upper().str.strip()

    def parse(v: str) -> float:
        # formats seen: "WEST FROM PS 12 KM", "1 KM TOWARDS SOUTH", "0", "NEAR PS"
        num = "".join(ch if (ch.isdigit() or ch == ".") else " " for ch in v).split()
        if not num:
            return np.nan
        try:
            return float(num[0])
        except ValueError:
            return np.nan

    df["distance_from_ps_km"] = s.apply(parse)
    # Median-impute: a missing distance is not informative, and dropping 30 % of rows
    # over a nuisance field is worse than a simple impute. Flagged in the model card.
    med = df["distance_from_ps_km"].median()
    df["distance_from_ps_km"] = df["distance_from_ps_km"].fillna(med).round(3)
    return df


def clean(df: pd.DataFrame) -> pd.DataFrame:
    print(f"raw rows: {len(df):,}")

    # 1. drop PII columns that exist
    df = df.drop(columns=[c for c in DROP_PII if c in df.columns])

    # 2. rename to snake_case
    df = df.rename(columns={k: v for k, v in RENAME.items() if k in df.columns})

    # 3. numeric coercion
    for c in ("latitude", "longitude"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    for c in ("year", "month", "day", "victim_count", "accused_count",
              "victim_male", "victim_female", "victim_boy", "victim_girl"):
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    # 4. drop rows with no coordinates, then drop coordinates outside Karnataka
    before = len(df)
    df = df[df["latitude"].notna() & df["longitude"].notna()]
    print(f"  dropped {before - len(df):,} rows with no GPS  -> {len(df):,}")

    before = len(df)
    kb = KARNATAKA_BBOX
    df = df[
        df["latitude"].between(kb["lat_min"], kb["lat_max"])
        & df["longitude"].between(kb["lon_min"], kb["lon_max"])
    ]
    print(f"  dropped {before - len(df):,} rows outside Karnataka  -> {len(df):,}")

    # 5. clip to the study area
    before = len(df)
    sb = STUDY_BBOX
    df = df[
        df["latitude"].between(sb["lat_min"], sb["lat_max"])
        & df["longitude"].between(sb["lon_min"], sb["lon_max"])
    ].copy()
    print(f"  clipped to study area: -{before - len(df):,}  -> {len(df):,}")

    # 6. time features + date validity
    df = add_time(df)

    # 7. exclude the partial final year from the modelling flag (kept in the table)
    df["in_modelling_window"] = (
        df["year"].between(*TRAIN_YEARS)
    ).astype("int8")

    # 8. labels, place flags, distance
    df = add_labels(df)
    df = add_place_flags(df)
    df = add_distance(df)

    # 9. deduplicate exact repeats
    before = len(df)
    df = df.drop_duplicates(
        subset=["police_station", "date", "crime_group", "crime_head",
                "latitude", "longitude"]
    )
    print(f"  removed {before - len(df):,} exact duplicates  -> {len(df):,}")

    # 10. tidy column order
    first = ["date", "year", "month", "day", "weekday", "weekday_name", "is_weekend",
             "season", "quarter", "day_of_year", "time_slot",
             "district", "police_station", "unit_id",
             "latitude", "longitude", "crime_group", "crime_head",
             "is_women_crime", "is_public_safety", "is_administrative", "severity",
             "is_public_place", "distance_from_ps_km",
             "victim_count", "victim_female", "victim_male", "victim_girl",
             "victim_boy", "accused_count", "fir_stage", "fir_type", "complaint_mode",
             "place_of_offence", "beat_name", "village_area", "in_modelling_window"]
    ordered = [c for c in first if c in df.columns] + \
              [c for c in df.columns if c not in first]
    return df[ordered].sort_values("date").reset_index(drop=True)


def station_table(df: pd.DataFrame, min_incidents: int = 20) -> pd.DataFrame:
    """Police station reference: location estimated as the mean of its own incidents."""
    g = df.groupby(["district", "police_station", "unit_id"], dropna=False)
    out = g.agg(
        station_lat=("latitude", "mean"),
        station_lon=("longitude", "mean"),
        incidents=("latitude", "size"),
        women_crime_incidents=("is_women_crime", "sum"),
    ).reset_index()
    out = out[out["incidents"] >= min_incidents]
    out["station_lat"] = out["station_lat"].round(6)
    out["station_lon"] = out["station_lon"].round(6)
    return out.sort_values("incidents", ascending=False).reset_index(drop=True)


def read_raw(path: str, chunksize: int = 250_000):
    """
    Stream the raw FIR CSV and keep only what we need.

    Why streaming: the file is 547 MB / 1.67 m rows with 23 text columns. Loading it
    whole needs ~4 GB and gets the process killed on a laptop or a free Colab box.
    So each 250 k-row chunk is filtered down to the Karnataka bounding box *before*
    anything is concatenated, and the district ranking is accumulated on the way
    through. Peak memory stays around 300 MB.

    Returns
    -------
    (study_area_raw, district_counts)
        study_area_raw : rows whose real coordinates fall inside STUDY_BBOX
        district_counts : geocoded incident count per district, whole state
    """
    header = pd.read_csv(path, nrows=0)
    usecols = [c for c in USECOLS if c in header.columns]
    sb, kb = STUDY_BBOX, KARNATAKA_BBOX

    kept: list[pd.DataFrame] = []
    district_counts: dict[str, int] = {}
    n_total = 0

    for i, chunk in enumerate(
        pd.read_csv(path, usecols=usecols, chunksize=chunksize, low_memory=False)
    ):
        n_total += len(chunk)

        lat = pd.to_numeric(chunk["Latitude"], errors="coerce")
        lon = pd.to_numeric(chunk["Longitude"], errors="coerce")
        in_state = (
            lat.between(kb["lat_min"], kb["lat_max"])
            & lon.between(kb["lon_min"], kb["lon_max"])
        )

        # accumulate the state-wide district ranking from this chunk
        if in_state.any():
            vc = chunk.loc[in_state, "District_Name"].value_counts()
            for d, c in vc.items():
                district_counts[d] = district_counts.get(d, 0) + int(c)

        # keep only study-area rows in memory
        in_box = (
            in_state
            & lat.between(sb["lat_min"], sb["lat_max"])
            & lon.between(sb["lon_min"], sb["lon_max"])
        )
        if in_box.any():
            kept.append(chunk.loc[in_box].copy())

        print(f"    chunk {i + 1}: {len(chunk):>7,} read, "
              f"{int(in_box.sum()):>6,} kept  ({n_total:,} total)", end="\r")

    print()
    study_area = (
        pd.concat(kept, ignore_index=True) if kept
        else pd.DataFrame(columns=usecols)
    )
    return study_area, district_counts


def main() -> None:
    ap = argparse.ArgumentParser(description="Clean Karnataka FIR data for Module B")
    ap.add_argument("--raw", required=True, help="path to FIR_Details_Data.csv")
    ap.add_argument("--out", default="module-b/data", help="output directory")
    ap.add_argument("--full", action="store_true",
                    help="also write the all-Karnataka geocoded extract (135 MB)")
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    print("streaming raw file (547 MB, 1.67 m rows) — this takes ~1 minute...")
    sa_raw, district_counts = read_raw(args.raw)

    # ---- district ranking (whole state, geocoded rows only) ----
    print("\nbuilding district ranking...")
    ranking = (
        pd.Series(district_counts, name="geocoded_incidents")
        .sort_values(ascending=False)
        .rename_axis("district")
        .reset_index()
    )
    yr = pd.to_numeric(sa_raw["FIR_YEAR"], errors="coerce")
    recent = (yr >= TRAIN_YEARS[0]) & (yr <= TRAIN_YEARS[1])
    ranking["incidents_2016_2023"] = (
        sa_raw.loc[recent, "District_Name"].value_counts()
        .reindex(ranking["district"]).fillna(0).astype(int).values
    )
    ranking.to_csv(out / "district_ranking.csv", index=False)
    print(f"  wrote district_ranking.csv ({len(ranking)} districts)")

    # ---- the study-area table ----
    print("\ncleaning study area...")
    sa = clean(sa_raw)
    sa.to_csv(out / "study_area_incidents.csv", index=False)
    print(f"  wrote study_area_incidents.csv ({len(sa):,} rows)")

    print("\nbuilding station reference...")
    st = station_table(sa)
    st.to_csv(out / "police_stations.csv", index=False)
    print(f"  wrote police_stations.csv ({len(st)} stations)")

    summary = {
        "study_area": STUDY_BBOX,
        "train_years": list(TRAIN_YEARS),
        "rows": int(len(sa)),
        "rows_in_modelling_window": int(sa["in_modelling_window"].sum()),
        "women_crime_rows": int(sa["is_women_crime"].sum()),
        "police_stations": int(len(st)),
        "date_min": str(sa["date"].min().date()),
        "date_max": str(sa["date"].max().date()),
        "generated_by": "module-b/preprocessing/clean.py",
    }
    (out / "clean_summary.json").write_text(json.dumps(summary, indent=2))
    print("\n" + json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
