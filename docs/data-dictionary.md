# Module B — Data Dictionary

**Owner:** Member 4 · **Deliverable #2**
**Table:** `module-b/data/study_area_incidents.csv` — 46,649 rows × 38 columns
**Study area:** Bengaluru City core, `lat 12.91–13.01`, `lon 77.53–77.63` (≈ 11 × 11 km)
**Window:** 2016-01-01 → 2024-03-10 · **modelling window 2016–2023** = 43,265 rows

Everything below is a column in the cleaned table. If a column is not listed here it does
not exist, and that is deliberate — the raw file's 34 columns have been cut to 38 by
dropping PII and adding derived fields.

---

## 1. One-line orientation

Each **row = one FIR (First Information Report)** filed at a Karnataka police station,
with the location of the offence and the day it was registered. It is *not* one victim
and *not* one offender; a single FIR can name several victims and several accused.

---

## 2. Time columns

| Column | Type | Meaning | Notes |
|--------|------|---------|-------|
| `date` | date | Registration date, `YYYY-MM-DD` | Built from year+month+day. **Day precision only.** |
| `year` | int | 2016–2024 | 2024 is a **partial year** (ends 10 March). |
| `month` | int | 1–12 | |
| `day` | int | 1–31 | |
| `weekday` | int | 0 = Monday … 6 = Sunday | |
| `weekday_name` | text | `Monday` … `Sunday` | For charts. |
| `is_weekend` | 0/1 | Sat or Sun | |
| `season` | text | `summer` (Jan–May), `monsoon` (Jun–Sep), `post_monsoon` (Oct–Nov), `winter` (Dec) | Karnataka rainfall cycle, not Western seasons. |
| `quarter` | int | 1–4 | |
| `day_of_year` | int | 1–366 | For seasonality plots. |
| `time_slot` | text | always `"day"` | ⚠️ **Placeholder.** The source has no clock time, so every incident is "day". Do not build a day/night model on this. |
| `in_modelling_window` | 0/1 | 1 if 2016 ≤ year ≤ 2023 | Use `df[df.in_modelling_window == 1]` for all training. Excludes the partial 2024. |

> **🚨 The single biggest limitation of this dataset:** there is **no hour of day**.
> Any feature table with `hour` in the roadmap's list cannot be built from this source.
> We substitute day-level seasonality (weekday, month, season) and say so in the model card.

---

## 3. Place columns

| Column | Type | Meaning | Notes |
|--------|------|---------|-------|
| `district` | text | District label from the FIR | In this extract 47,171 rows say `Bengaluru City`; ~1 % say `Karnataka Railways`, `Bengaluru Dist` etc. because the coordinate sits in the box but the station belongs elsewhere. Harmless; do not filter on it unless you want the pure Bengaluru City view. |
| `police_station` | text | Station that registered the FIR (raw `UnitName`) | 102 distinct stations in the extract. Trailing spaces exist in some names (`"Byatarayanapura  PS"`) — strip before grouping. |
| `unit_id` | int | Stable numeric station code | **Prefer this over the name** for joins; names are inconsistent. |
| `latitude` | float | WGS84 latitude of the offence | Real GPS, 6 dp. |
| `longitude` | float | WGS84 longitude of the offence | Real GPS, 6 dp. |
| `place_of_offence` | text | Free-text location description | Often duplicated inside itself (`"Near Church, Near Church"`). Messy, low-cardinality-useful. |
| `is_public_place` | 0/1 | Keyword flag: text contains public place / road / market / bus stand / park / conveyance / station … | **Heuristic, not a ground truth field.** ~25 % of women-crime rows flag as public. |
| `distance_from_ps_km` | float | Distance from the police station, in km, parsed from `"WEST FROM PS 12 KM"` style text | Median-imputed where unparseable. Treat as a coarse proxy only. |
| `beat_name` | text | Police beat | |
| `village_area` | text | Village / locality name | |

> **On coordinates:** these are genuine per-incident GPS points, but the accuracy varies.
> Urban rows are usually street-level. Rural rows can be the village centroid, and
> home-based crimes (cruelty by husband, dowry) are frequently pinned near the station's
> beat centre rather than the house. Aggregate to a grid or a KDE surface — never trust a
> single point as the exact doorway.

---

## 4. Crime columns (the important ones)

Raw values are preserved in `crime_group` / `crime_head`; the flags below are derived by
`module-b/preprocessing/clean.py`.

| Column | Type | Meaning |
|--------|------|---------|
| `crime_group` | text | Broad police category, e.g. `THEFT`, `MOLESTATION`, `POCSO`. 40+ values. |
| `crime_head` | text | Sub-category, e.g. `Public Place`, `Husband`, `Dowry Prohibition`. |
| `is_women_crime` | 0/1 | **The modelling target.** 1 if the offence is legally a crime against a woman. |
| `is_public_safety` | 0/1 | 1 for public-space offences (robbery, dacoity, burglary, intimidation, riots, hurt, attempt to murder). |
| `is_administrative` | 0/1 | 1 for non-crime / administrative rows (CrPC, Police Act, COTPA, negligent act, accidents, missing person). |
| `severity` | 0–3 | 3 = rape, 2 = any women-crime, 1 = public-safety, 0 = other. Drives the map colour scale. |

### What counts as `is_women_crime = 1`

By `crime_group` ∈
`MOLESTATION`, `INSULTING MODESTY OF WOMEN (EVE TEASING)`, `CRIMES RELATED TO WOMEN`,
`CRUELTY BY HUSBAND`, `POCSO`, `IMMORAL TRAFFIC`, `SEXUAL HARASSMENT`, `RAPE`
— or by `crime_head` ∈ `RAPE`, `GANG RAPE`, `RAPE WITH MURDER`, `CUSTODIAL RAPE`,
`DOWRY HARASEMENT`, `DOWRY PROHIBITION`.

**Result: 2,117 rows in the extract, 1,955 of them inside 2016–2023.**

| `crime_group` | Rows in extract | What it actually covers |
|---------------|----------------:|-------------------------|
| `MOLESTATION` | 749 | Sexual harassment / assault on a woman. Heads split by where: `Public Place` 290, `Other Places` 283, `Private Place` 159, `Attempt To Commit` 12, `Public Conveyance` 5. |
| `CRIMES RELATED TO WOMEN` | 479 | Dowry prohibition (head carries the count). |
| `CRUELTY BY HUSBAND` | 332 | Domestic cruelty (IPC 498A). `Husband` 155, `Husband And Relative(S) In Law` 153. |
| `POCSO` | 301 | Child sexual offences. **This is the largest hidden caveat** — see below. |
| `INSULTING MODESTY OF WOMEN (EVE TEASING)` | 50 | Street-level eve teasing. |
| `IMMORAL TRAFFIC` | 120 | Immoral Traffic (Prevention) Act. |

### ⚠️ Three traps in this labelling

1. **`POCSO` is not all "rape".** In this file the `crime_head` for POCSO rows is mostly
   `Rape` (220) or `Others` (79). If you filter on `crime_head == "Rape"` alone you mix
   adult rape with child sexual assault, which are different offences with different
   reporting behaviour. Filter on `crime_group` too.
2. **`MISSING PERSON` + head `Women` (2,336 rows) is NOT a crime against a woman.** It is a
   missing-person report. It is deliberately excluded from `is_women_crime`. Students
   routinely include it by keyword-matching "Women" and inflate their target 2×.
3. **`CrimeHead_Name` is frequently a *place*, not an offence.** For `MOLESTATION` the head
   reads `Public Place` / `Private Place`. Do not treat `crime_head` as a category of crime.

---

## 5. Victim / accused columns

| Column | Type | Meaning |
|--------|------|---------|
| `victim_count` | int | Total victims on the FIR |
| `victim_female`, `victim_male`, `victim_girl`, `victim_boy` | int | Victims by age/sex bucket (`girl`/`boy` = juvenile) |
| `accused_count` | int | Number of accused named |
| `fir_stage` | text | Case status: `Pending Trial`, `Convicted`, `Dis/Acq`, … |
| `fir_type` | text | `Heinous` / `Non Heinous` |
| `complaint_mode` | text | `Written`, `Sue-moto by Police`, … |

> Victim counts are **counts only** — no names, no ages, no addresses. Those were dropped.

---

## 6. Columns deliberately dropped (and why)

| Column | Why dropped |
|--------|-------------|
| `IOName` | Investigating officer's **name** — direct personal data |
| `Internal_IO` | Internal officer ID — re-identifiable |
| `KGID` | FIR key that could be joined back to the original record |
| `ActSection` | Long free text; not needed, and it embeds case narrative |
| `Arrested Male/Female/Count`, `Accused_ChargeSheeted Count`, `Conviction Count` | Outcome fields. Keeping them would let the model **peek at the future** (you cannot know a conviction when predicting risk). |

That last point is a real ML trap worth stating in review: outcome columns are
*leakage*. We removed them for correctness, not just for size.

---

## 7. Quick usage examples

```python
import pandas as pd

df = pd.read_csv("module-b/data/study_area_incidents.csv", parse_dates=["date"])

# training rows only (excludes partial 2024)
train = df[df.in_modelling_window == 1]

# the women-crime subset
women = train[train.is_women_crime == 1]          # 1,955 rows

# incidents per station
df.groupby("police_station").size().sort_values(ascending=False).head(10)

# to a GeoDataFrame for mapping
import geopandas as gpd
gdf = gpd.GeoDataFrame(
    df, geometry=gpd.points_from_xy(df.longitude, df.latitude), crs="EPSG:4326"
).to_crs("EPSG:32643")   # UTM 43N — metres, needed for KDE/DBSCAN distances
```

## 8. Companion files

| File | Rows | What it is |
|------|-----:|------------|
| `study_area_incidents.csv` | 46,649 | The table described above |
| `police_stations.csv` | 102 | One row per station: mean lat/lon of its own incidents, incident count, women-crime count. **A station's coordinates here are an estimate, not an official location.** |
| `district_ranking.csv` | 40 | All-Karnataka geocoded incident counts per district, for the study-area justification |
| `clean_summary.json` | — | Machine-readable build record |

**Status:** complete for B2. Reviewed against the raw file on 2026-11-27.

## Integration Update - 2026-12-04

The incident-level dataset is retained locally
and excluded from the integrated application snapshot.

The final map colours are determined by exported
ML-based historical risk percentiles, not the
incident severity column.

Earlier incident counts are preliminary statistics.
Refer to the final feature metadata and model card
for the integrated model's statistics.

Individual incident coordinates and victim-related
fields must not be exposed through the application.