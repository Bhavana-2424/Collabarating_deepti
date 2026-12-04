
# SafeHer - Module B Backend API

## 1. Overview

Module B provides historical location-based risk
assessment and risk-aware route recommendations.

The backend uses FastAPI, precomputed ML risk scores
and an OpenStreetMap driving road network.

## 2. Base URL

Backend: http://127.0.0.1:8000

Swagger: http://127.0.0.1:8000/docs

## 3. Safety Risk API

Endpoint: GET /risk/

### Input Parameters

- lat: Latitude (-90 to 90)
- lon: Longitude (-180 to 180)
- time: Travel date and time in ISO 8601 format

### Example Request

GET /risk/?lat=12.9716&lon=77.5946&time=2026-12-04T18:00:00

### Response Fields

- lat
- lon
- time
- risk_score
- risk_level
- model_version
- data_timestamp
- coverage
- limitations
- is_mock

Risk scores range from 0 to 1.

Risk levels:

- low
- medium
- high
- unknown

Unknown risk is represented by a null score.

The scores are historical relative rankings,
not real-time crime probabilities.

## 4. Historical Risk Zones API

Endpoint: GET /risk/zones

Returns aggregated risk grid cells whose centres
fall within the central Bengaluru study area.

### Response Fields

- zones
- total_zones
- model_version
- data_timestamp
- limitations
- is_mock

Each zone contains:

- cell_lat
- cell_lon
- cell_size
- risk_score
- risk_level
- coverage

Grid resolution: 0.005 degrees.

Boundary cells may extend beyond the study circle.

Individual incident records are not returned.

## 5. Route Recommendation API

Endpoint: POST /routing/

### Sample Request

```json
{
    "origin": {
        "lat": 12.9716,
        "lon": 77.5946
    },
    "destination": {
        "lat": 12.9815,
        "lon": 77.6068
    },
    "time": "2026-12-04T18:00:00+05:30",
    "preference": "balanced"
}
```

### Route Preferences

- shortest: Minimum road distance.
- lower_risk: Risk-weighted road distance.
- balanced: Combination of distance and risk.

### Response Fields

- origin
- destination
- routes
- model_version
- data_timestamp
- limitations
- is_mock

Each route contains:

- route_type
- distance_km
- estimated_duration_min
- risk_score
- geometry

Geometry contains latitude and longitude points
representing the road route.

Travel duration is currently unavailable.

Some route alternatives may overlap or be identical.

## 6. Study Area

- Location: Central Bengaluru
- Centre latitude: 12.9716
- Centre longitude: 77.5946
- Radius: 3000 metres
- Road network: OpenStreetMap driving network
- Geographic CRS: EPSG:4326
- Metric CRS: EPSG:32643

Routing requests outside the study area are rejected.

## 7. HTTP Status Codes

- 200: Successful request.
- 400: Invalid routing location, outside study area,
  identical or excessively close endpoints.
- 404: No connected route found.
- 422: Invalid or missing input.
- 500: Internal server error.

## 8. Backend Architecture

    Frontend
        |
    FastAPI Routes
        |
    Service Layer
        |
        |-- Historical Risk Scores
        |-- Geospatial Road Graph
        |-- Risk-weighted Dijkstra Routing

Required runtime files:

- module-b/models/risk_scores.csv
- bengaluru_road_graph.graphml

## 9. Running the Backend

From the backend directory:

```powershell
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

Configure the local .env file using .env.example
before starting the application.

## 10. Automated Testing

```powershell
python -m pytest tests -v
```

Results as of 2026-12-04:

- Risk API: 9 passed
- Routing API: 11 passed
- Total: 20 passed
- Failed: 0

## 11. Integration Status

- API contracts: Completed
- Input validation: Completed
- ML risk score integration: Completed
- Road network integration: Completed
- Historical risk estimation: Completed
- Route calculation: Completed
- Risk zone visualization: Completed
- Frontend integration: Completed
- Module B API testing: Completed

## 12. Limitations

- Model version: logreg-v1.0.
- Historical scoring period: 2023.
- Risk scores do not change with travel time.
- No live crime or traffic information.
- Unknown risk must not be treated as low risk.
- Routes are snapped to nearby road network nodes.
- Risk-weighted routes exclude edges with unknown risk.
- Individual road restrictions are not independently
  validated.
- Historical risk scores do not guarantee safety.

SafeHer is an academic prototype and is not a
certified personal safety or navigation system.
