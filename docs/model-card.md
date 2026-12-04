
# Model Card - SafeHer Module B

## 1. Model Information

- Version: logreg-v1.0
- Updated: 2026-12-04
- Data and ML: Member 4
- Backend and system integration: Member 2
- Selected model: Logistic Regression
- Task: Binary classification of recorded
  women-relevant incidents at cell-week level.
- Application output: Relative historical risk score.

The backend serves precomputed historical risk
scores. It does not perform real-time prediction
or online model training.

## 2. Dataset

- Source: Karnataka Police FIR records via Kaggle.
- Training period: 2016-2022.
- Historical scoring period: 2023.
- Grid resolution: 0.005 degrees.
- Spatial grid cells: 441.
- Weekly periods after warm-up: 406.
- Total cell-week observations: 179,046.
- Positive observations: 1,835.
- Positive rate: Approximately 1.02%.
- Model input features: 24.

The modelling region is larger than the application's
3 km central Bengaluru routing study area.

Incident-level research data is retained locally.
The application uses aggregated historical risk scores.

## 3. Feature Engineering

The model uses historical spatial and temporal
features, including:

- Previous-week incident counts.
- Historical rolling incident counts.
- Historical expanding averages.
- Neighbouring grid cell incident counts.
- Weeks since previous recorded incidents.
- Calendar and seasonal features.

Integration improvements:

- Fixed spatial grid independent of incident locations.
- Within-cell historical feature calculations.
- Shifted rolling and expanding features.
- Previous-week neighbouring cell features.
- Twelve-week warm-up period.
- Removal of current-period target-related features.
- Exclusion of estimated police station proximity
  features to reduce data leakage.

## 4. Models Evaluated

- Logistic Regression
- Random Forest
- XGBoost
- Base-rate baseline

## 5. Evaluation Methodology

### Time Holdout

- Training: 2016-2022.
- Testing: 2023.
- Training observations: 156,114.
- Testing observations: 22,932.

### Location Holdout

- Training observations: 136,416.
- Testing observations: 42,630.
- Held-out grid cells: 105.

Historical features remain available for held-out
locations. This evaluation does not establish
performance in locations with no historical data.

Random splitting was avoided because nearby
cell-week observations may be correlated.

## 6. Final Evaluation Results

| Split | Model | PR-AUC | ROC-AUC | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| Time | Baseline | 0.0204 | 0.5000 | 0.000 | 0.000 | 0.000 |
| Time | Logistic Regression | 0.0543 | 0.7261 | 0.034 | 0.808 | 0.064 |
| Time | Random Forest | 0.0402 | 0.6991 | 0.066 | 0.011 | 0.018 |
| Time | XGBoost | 0.0418 | 0.6973 | 0.039 | 0.444 | 0.071 |
| Location | Baseline | 0.0122 | 0.5000 | 0.000 | 0.000 | 0.000 |
| Location | Logistic Regression | 0.0317 | 0.7292 | 0.025 | 0.655 | 0.048 |
| Location | Random Forest | 0.0304 | 0.7270 | 0.039 | 0.013 | 0.020 |
| Location | XGBoost | 0.0314 | 0.7243 | 0.034 | 0.283 | 0.061 |

## 7. Model Selection

Logistic Regression was selected because it achieved
the highest PR-AUC in both evaluation splits.

PR-AUC is prioritised because recorded women-relevant
incidents are rare relative to all cell-week observations.

The model has limited precision and is not suitable
for issuing automated personal safety warnings.

The evaluation results were used for model selection.
An independent final evaluation is still required.

## 8. Historical Risk Score Generation

Logistic Regression was trained on 2016-2022 data
and used to generate scores for 2023.

Weekly model scores were averaged for each grid cell.

Cells with sufficient historical records were assigned
relative percentile-based risk scores between 0 and 1.

| Risk Level | Score Range | Total Cells |
|---|---|---|
| Low | Below 0.50 | 199 |
| Medium | 0.50 to below 0.85 | 140 |
| High | 0.85 and above | 61 |
| Unknown | Insufficient historical records | 41 |
| Total | | 441 |

These scores are relative historical rankings,
not probabilities of crime or personal victimisation.

## 9. Backend Integration

The exported risk scores are stored in:

module-b/models/risk_scores.csv

API endpoints:

- GET /risk/
- GET /risk/zones
- POST /routing/

The frontend displays aggregated historical risk zones.

The routing engine combines road distance and
sampled historical risk scores using weighted
Dijkstra routing.

## 10. Limitations

- The source contains registration dates rather
  than verified offence dates.
- Clock-time information is unavailable.
- Selected travel time does not change risk scores.
- Recorded incidents are affected by reporting bias.
- Under-reporting affects the reliability of estimates.
- Residential crime coordinates may be approximate.
- Police station coordinates are estimated.
- Street lighting and POI density are not integrated.
- Class imbalance limits model precision.
- Results cannot be generalised to other regions.
- Historical scores do not reflect current conditions.
- Some route alternatives may overlap or be identical.
- Road restrictions and route suitability have not
  been independently validated.
- Low historical risk does not guarantee safety.

## 11. Ethical Considerations

- Do not expose individual FIR records through the API.
- Keep incident-level research data local.
- Review dataset redistribution permissions.
- Do not label neighbourhood residents as dangerous.
- Do not present risk scores as crime probabilities.
- Do not claim that any recommended route is safe.
- Clearly communicate historical data limitations.

## 12. Integration Testing

- Risk API tests: 9 passed.
- Routing API tests: 11 passed.
- Total Module B API tests: 20 passed.

API test success does not establish ML prediction
accuracy or real-world navigation safety.

## 13. Pending Research Improvements

- Independent model evaluation.
- Feature importance analysis.
- Confusion matrix documentation.
- Updated and independently verified datasets.
- Improved spatial and temporal coverage.

## 14. Changelog

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-11-27 | Initial ML baseline |
| 1.0 | 2026-12-04 | Corrected feature engineering, updated evaluation, historical risk export and backend integration |

## Disclaimer

SafeHer is an academic prototype that provides
historical relative risk information and route
recommendations. It does not guarantee personal safety.
