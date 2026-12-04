
# SafeHer - Module B Integrated Workflow

## 1. Team Responsibilities

- Member 1: Frontend and safety map interface.
- Member 2: Backend APIs and system integration.
- Member 3: Geospatial engineering and road network.
- Member 4: Data processing and machine learning.

## 2. Data Preparation

Source: Karnataka Police FIR records via Kaggle.

Incident-level data must be retained locally.
Do not upload individual incident records to GitHub.

To regenerate the cleaned dataset from an
authorised local copy of the original dataset:

```powershell
python module-b/preprocessing/clean.py --raw FIR_Details_Data.csv --out module-b/data
```

## 3. Feature Engineering

From the project root:

```powershell
python module-b/features/build_features.py
```

Final feature dataset:

- 441 spatial grid cells
- 406 weekly periods
- 179,046 cell-week observations
- 1,835 positive observations

Generated feature datasets are excluded from Git.

## 4. Model Training

```powershell
python module-b/models/train.py
```

Models evaluated:

- Logistic Regression
- Random Forest
- XGBoost

Evaluation methods:

- Time holdout
- Location holdout

Logistic Regression was selected based on PR-AUC.

Refer to docs/model-card.md and
module-b/models/metrics_table.md for final results.

## 5. Export Historical Risk Scores

```powershell
python module-b/models/export_risk_scores.py
```

Output:

module-b/models/risk_scores.csv

Risk scores represent historical relative rankings,
not real-time probabilities.

## 6. Geospatial Integration

The road network was generated using OSMnx.

- Network type: drive
- Study radius: 3 kilometres
- Metric CRS: EPSG:32643

Required road network file:

bengaluru_road_graph.graphml

The backend uses NetworkX and weighted Dijkstra
routing to calculate route alternatives.

## 7. Backend Execution

```powershell
cd backend
python -m uvicorn main:app --reload
```

Swagger documentation:

http://127.0.0.1:8000/docs

## 8. Frontend Execution

Open frontend/index.html using VS Code Live Server.

Select Safety Map to access Module B.

The frontend communicates with:

- GET /risk/
- GET /risk/zones
- POST /routing/

## 9. Testing

From the backend directory:

```powershell
python -m pytest tests -v
```

Latest results:

- Risk tests: 9 passed
- Routing tests: 11 passed
- Total: 20 passed

## 10. Data and Repository Security

Do not commit:

- Actual .env files
- Passwords or access tokens
- Local databases
- Virtual environments
- Individual incident datasets
- Generated feature datasets
- Sensitive notebook outputs

Use aggregated risk scores for application execution.

Review historical Git commits and dataset
redistribution permissions before publication.

## 11. Integration Branch

safeher-final

All four members' contributions have been merged
locally into this integration branch.

Final remote publication requires repository review.

## 12. Limitations

- Historical risk assessment only.
- No time-of-day prediction.
- Limited geographical coverage.
- Reporting bias and class imbalance.
- No guarantee of personal safety.

Refer to docs/model-card.md for detailed limitations.
