# module-b/geospatial — Member 3's area

Nothing from Member 4 lives here. Reserved for the geospatial workstream.

## Contracts handed over by Member 4

| item | value |
|---|---|
| Grid cell size | **0.005°** (≈550 m) — do not change without telling M4 |
| Coordinate system on disk | **EPSG:4326** (plain lat/lon) |
| Metric CRS for distance work | **EPSG:32643** (UTM 43N) |
| Study bbox | `lat 12.91–13.01`, `lon 77.53–77.63` |
| Points file | `module-b/data/study_area_incidents.csv` |
| Stations file | `module-b/data/police_stations.csv` (estimated centroids) |
| Hotspot cells | `getis_ord_cells.csv` + `hotspots_dbscan.csv` from `02_hotspots.ipynb` |

## Open work that only this source cannot answer

Two roadmap features need OSM, not FIR data:

1. **Street lighting** — join OSM `highway=street_lamp` nodes to each grid cell.
2. **POI density** — count bars, ATMs, liquor stores, bus stops, dark alleys per cell.

Both should come out as one row per `cell_id` (same 0.005° grid) so Member 4 can join them
onto `features_grid.csv` and retrain. Deliver as `module-b/geospatial/poi_features.csv`
with columns: `cell_id, street_lamp_count, bar_count, atm_count, bus_stop_count, poi_total`.
