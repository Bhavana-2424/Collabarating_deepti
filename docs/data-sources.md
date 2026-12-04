# Module B — Data Sources Register

**Owner:** Member 4 (Data / ML)
**Last updated:** 2026-11-27
**Status:** Decided. One primary dataset selected, one fallback, two rejected.

This document is deliverable **#1** in the Module B roadmap. It records every dataset we
considered, what it actually contains, its licence, and *why* it was accepted or rejected.
Its main job is to protect the team at review time: if someone asks "why this data?", the
answer is here.

---

## 1. Summary decision

| | |
|---|---|
| **Dataset chosen** | `FIR DETAILS (KARNATAKA POLICE)` — incident-level FIR records |
| **Source** | https://www.kaggle.com/datasets/vanshangaria/fir-details-karnataka-police |
| **Licence** | **Apache 2.0** (declared on the Kaggle dataset page metadata) |
| **Raw size** | 1,674,734 rows × 34 columns, 547 MB CSV |
| **Time span** | 2016 – 2024, **day-level** dates (`FIR_YEAR`, `FIR_MONTH`, `FIR_Day`) |
| **Geography** | 41 districts, 1,054 police stations, **real GPS lat/lon on 29 % of rows** (487,240 inside the Karnataka bounding box) |
| **Study area** | Bengaluru City core box — see §4 |
| **Verdict** | **Accepted.** The only Indian dataset we found that is simultaneously real, incident-level, woman-crime-relevant, and carries genuine coordinates. |

---

## 2. Why not NCRB (the obvious first choice)

NCRB's *Crime in India* tables are the official national statistic, but they **cannot
support this project**:

- They are **district-level yearly aggregates**. One row = "Kasaragod district, 2022, 47
  dowry deaths". There is no per-incident row.
- There is **no latitude/longitude** and **no timestamp** anywhere in the release.
- Therefore: no heatmap, no KDE, no DBSCAN, no "incidents within 500 m", no time-of-day
  feature. That deletes the whole geospatial half of Module B.

NCRB data is still useful as an **external sanity check** on our totals later (trend shape,
district ranking), and is kept as a *validation reference*, not a model input.

---

## 3. Full source comparison

| # | Source | Granularity | Coordinates | Time | Licence | Verdict |
|---|--------|-------------|-------------|------|---------|---------|
| 1 | **Karnataka Police FIR (Kaggle)** | **per incident** | ✅ real lat/lon, 29 % | day-level, 2016–24 | Apache 2.0 | **✅ CHOSEN** |
| 2 | NCRB Crime in India, district tables (`distcrimes.dataful.in`, `indiadataportal`) | district-year | ❌ | yearly | varies / none stated | ❌ no geometry |
| 3 | Delhi PCR spatio-temporal incidents (Kaggle `ankurzing`) | per incident | ✅ masked to ~street grid | timestamp, 2019–21 | see page | 🟡 fallback |
| 4 | `data.opencity.in` Karnataka Crime Data 2025 | district aggregate + PDFs | ❌ | yearly | — | ❌ aggregate only, site returns 403 |
| 5 | `data.gov.in` NCRB resources | district aggregate | ❌ | yearly | GoI terms | ❌ aggregate, endpoint returns 503 |

**Why Bengaluru/Karnataka over Delhi (#3):** dataset #3 is genuinely good and has
hour-level timestamps, but it covers a different state from the rest of our platform, is
masked to a coarse street grid, and stops in March 2021. Dataset #1 keeps the whole team
inside one police jurisdiction, gives us 9 years, and gives us the real
`CrimeGroup_Name` taxonomy used by Karnataka Police — which maps directly onto the
crime categories our UI already shows.

---

## 4. Study area selection — the numbers, not an opinion

The brief says *"smaller region which has most of the crime incidents."* We screened
candidate areas on **density of women-relevant incidents per km²**, because raw counts
just reward whichever area is largest.

**Step 1 — district ranking** (all-Karnataka, geocoded incidents):

| Rank | District | Geocoded incidents | 2016–2023 |
|------|----------|-------------------:|----------:|
| 1 | **Bengaluru City** | **130,767** | **118,270** |
| 2 | Bengaluru Dist | 35,061 | 32,966 |
| 3 | Tumakuru | 28,500 | 26,754 |
| 4 | Belagavi Dist | 26,727 | 25,475 |
| 5 | Vijayapur | 16,957 | 16,182 |

Bengaluru City holds **3.7× more** geocoded incidents than the runner-up. The choice is
not close.

**Step 2 — how tight a box can we cut?** (centred on the densest 2.2 km grid cell,
12.96 °N / 77.58 °E, which alone held 6,249 incidents)

| Box | Approx. size | Area | Incidents | Density |
|-----|-------------|-----:|----------:|--------:|
| ±0.025° | 5.6 × 5.4 km | 30 km² | 18,253 | 608 / km² |
| ±0.04° | 8.9 × 8.6 km | 77 km² | 35,714 | 465 / km² |
| **±0.05°** | **11.1 × 10.8 km** | **121 km²** | **47,171** | **393 / km²** |
| ±0.075° | 16.6 × 16.2 km | 270 km² | 76,197 | 282 / km² |
| ±0.10° | 22.2 × 21.6 km | 480 km² | 94,692 | 197 / km² |

**Decision: the ±0.05° box — `lat 12.91–13.01`, `lon 77.53–77.63`.**

Rationale, in plain terms:

- **It is small** — 11 × 11 km is a walkable, recognisable slice of central Bengaluru.
  That satisfies the brief.
- **It is dense** — 47,171 real incidents, 393 per km². Tightening further to 5.6 km
  costs us 61 % of the data for a density gain that we do not need; KDE and DBSCAN are
  already well-fed at 47 k points.
- **It is usable** — only **1,975 rows** (4.2 %) fall outside 2016–2023, so cleaning to
  that window costs almost nothing.
- **It is interpretable** — the box contains **32 named police stations**, including
  City Market, Kalasipalya, Upparpet, Halasur, Cubbon Park and Jayanagar. Those are
  real places the team can point at on the map UI, which makes the whole demo legible.

**Contains 2,374 women-relevant incidents** (molestation, eve-teasing, cruelty by
husband, dowry, POCSO/rape, immoral traffic) — **1,955** of them in 2016–2023. That is
the modelling target.

### ⚠️ Honest warning about this study area

This is central Bengaluru — the busiest, best-policed commercial core of the city. Two
consequences the team must state in the report and not paper over:

1. **Reporting bias.** High counts partly reflect *more police stations and more
   reporting*, not only more crime. A dense commercial core will always out-count a
   quiet suburb regardless of true victimisation.
2. **Residential crimes are misattributed.** "Cruelty by husband" and "dowry" happen at
   home, but the FIR coordinate is the **police station's beat centroid**, not the
   house. Location for those rows is approximate at best.

We handle this by (a) modelling on the whole box for volume, (b) flagging the
`is_public_place`-relevant subset separately, and (c) writing both caveats into
`docs/model-card.md`. Doing anything else would be dishonest.

---

## 5. Licence and redistribution

- Kaggle declares the dataset **Apache 2.0**. It is a re-publication of Karnataka Police
  FIR microdata; the underlying records were published by Karnataka State Police /
  Karnataka Police Data Portal.
- **For the team repo:** we commit only a **derived extract** (the study-area slice plus
  a station reference table), not the 547 MB original. `module-b/data/README.md` states
  provenance, licence and how to regenerate.
- **For the write-up:** cite the Kaggle page *and* attribute Karnataka Police as the
  original data owner. Do **not** present this as our own data collection.
- No PII is republished: `IOName`, `KGID`, `Internal_IO`, victim names are **dropped** in
  cleaning (see `docs/data-dictionary.md`).

---

## 6. Reproducing the extract

```bash
# 1. download the raw file (Kaggle account required, ~70 MB zip)
#    https://www.kaggle.com/datasets/vanshangaria/fir-details-karnataka-police
# 2. run the cleaning script
python module-b/preprocessing/clean.py --raw FIR_Details_Data.csv --out module-b/data
```

Or simply use the pre-built extract already in `module-b/data/` — it is checked in and
ready to use in Colab.

---

## 7. Reference list

- Karnataka Police FIR details — https://www.kaggle.com/datasets/vanshangaria/fir-details-karnataka-police (Apache 2.0)
- NCRB district-wise crimes against women — https://distcrimes.dataful.in/datasets/2/
- NCRB CAW district CSV (LGD-coded) — https://ckandev.indiadataportal.com/dataset/crime-statistics
- Delhi spatio-temporal crime incidents — https://www.kaggle.com/datasets/ankurzing/spatio-temporal-crime-incidents
- Karnataka crime data (aggregate) — https://data.opencity.in/dataset/karnataka-crime-data-2025

## Integration Update - 2026-12-04

This update supersedes earlier instructions to
commit or distribute the cleaned incident dataset.

Incident-level data is retained locally because
dates, coordinates and victim-related information
may create re-identification risks.

The application uses aggregated historical risk
scores instead.

The declared dataset licence and redistribution
permissions require independent verification.

Earlier Git commits may still contain incident-level
records and require a coordinated privacy review.