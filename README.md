<<<<<<< HEAD

# SafeHer – Women Safety Platform

## Project Overview

SafeHer is a women-focused platform that combines
women-for-women ride booking with historical safety
risk mapping and risk-aware route recommendations.

The project aims to support safer mobility for women
through technology, machine learning and geospatial
analysis.

## Project Modules

### Module A – Women-for-Women Ride Booking

- User registration and authentication
- Women driver registration
- Driver verification by administrators
- Driver discovery and availability
- Ride booking and booking management
- Ratings and reviews
- Passenger and driver interfaces

### Module B – Safety Mapping and Route Recommendations

- Interactive safety map
- Machine learning-based historical risk assessment
- Colour-coded historical risk zones
- Location-based risk assessment
- Shortest route recommendation
- Lower-risk route recommendation
- Balanced route recommendation
- Risk-weighted Dijkstra routing
- Integration with OpenStreetMap road networks

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, FastAPI |
| Database | SQLite, SQLAlchemy |
| Authentication | JWT |
| Machine Learning | Scikit-learn |
| Data Processing | Pandas, NumPy |
| Geospatial Analysis | OSMnx, NetworkX, Shapely, PyProj |
| Interactive Maps | Leaflet.js, OpenStreetMap |
| API Testing | Swagger UI, Pytest |
| Version Control | Git, GitHub |

## System Architecture

    User Interface
          |
          v
    FastAPI Backend
          |
          +-- Authentication
          +-- Driver Management
          +-- Ride Booking
          +-- Reviews
          +-- Historical Risk Assessment
          +-- Route Recommendation
          |
          +-- SQLite Database
          +-- ML Risk Scores
          +-- Geospatial Road Network

## Machine Learning

The following models were evaluated:

- Logistic Regression
- Random Forest
- XGBoost

Logistic Regression was selected for generating
historical relative risk scores.

Training period: 2016–2022

Historical scoring period: 2023

Spatial grid resolution: 0.005 degrees

Total model grid cells: 441

Risk classifications:

- Green: Low relative historical risk
- Yellow: Medium relative historical risk
- Red: High relative historical risk
- Grey: Unknown or insufficient historical data

Risk scores represent relative historical risk,
not the probability of a crime occurring.

## Geospatial Routing

The routing system uses a directed driving road
network extracted from OpenStreetMap.

Study area:

- Central Bengaluru
- Centre: 12.9716, 77.5946
- Radius: 3 kilometres

Dijkstra's algorithm is used with different edge
weights to generate shortest, lower-risk and
balanced route recommendations.

Route options may overlap or be identical.

## Project Structure

    women-safety-platform/
    |
    |-- backend/
    |   |-- database/
    |   |-- models/
    |   |-- routes/
    |   |-- schemas/
    |   |-- services/
    |   |-- utils/
    |   |-- tests/
    |   |-- main.py
    |   |-- requirements.txt
    |
    |-- frontend/
    |   |-- index.html
    |   |-- maps/
    |       |-- index.html
    |       |-- script.js
    |       |-- style.css
    |
    |-- module-b/
    |   |-- data/
    |   |-- features/
    |   |-- models/
    |   |-- notebooks/
    |   |-- preprocessing/
    |   |-- geospatial/
    |
    |-- dataset/
    |-- docs/
    |-- bengaluru_road_graph.graphml
    |-- README.md

## Installation and Execution

### 1. Clone the Repository

```bash
git clone https://github.com/Kusuma-L/women-safety-platform.git
cd women-safety-platform
git checkout module-b-integration
```

### 2. Create a Virtual Environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```powershell
python -m pip install -r backend/requirements.txt
```

### 4. Configure Environment Variables

Configure the backend environment variables
required for authentication and database access.

Do not commit secret keys or .env files to GitHub.

### 5. Start the Backend

```powershell
cd backend
python -m uvicorn main:app --reload
```

Backend:

http://127.0.0.1:8000

Swagger API documentation:

http://127.0.0.1:8000/docs

### 6. Start the Frontend

Open frontend/index.html using the Live Server
extension in Visual Studio Code.

Module A:

http://127.0.0.1:5500/frontend/index.html

Module B:

http://127.0.0.1:5500/frontend/maps/index.html

Keep the backend running while using the frontend.

## Safety Mapping API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /risk/ | Historical location risk |
| GET | /risk/zones | Historical risk grid |
| POST | /routing/ | Route recommendations |

## Testing

Run the Module B automated tests from the backend
directory:

```powershell
python -m pytest tests -v
```

Latest test results:

| Test Category | Passed |
|---|---|
| Risk Assessment | 9 |
| Route Recommendation | 11 |
| Total | 20 |

Module B API test pass rate: 100%

Module A functionality was also manually tested.

## Team Contributions

| Member | Responsibility |
|---|---|
| Member 1 | Frontend Development and User Interface |
| Member 2 | Backend Development, API Development and System Integration |
| Member 3 | Dataset Support and Geospatial Engineering |
| Member 4 | Testing, Data Processing and Machine Learning |

## Sustainable Development Goals

- SDG 5 – Gender Equality
- SDG 9 – Industry, Innovation and Infrastructure
- SDG 11 – Sustainable Cities and Communities
- SDG 16 – Peace, Justice and Strong Institutions

## Limitations

- This project is an academic prototype.
- Risk estimates are based on historical reported incidents.
- Historical risk does not guarantee personal safety.
- Routing is restricted to the selected Bengaluru study area.
- Real-time crime and traffic information are not integrated.
- Travel time selection does not currently change risk scores.
- Actual ride dispatch and payment processing are not implemented.
- Driver verification is a prototype administrative workflow.
- Road network and historical data may contain inaccuracies.

## Future Enhancements

- Real-time safety alerts
- Emergency SOS functionality
- Live ride tracking
- Expanded geographical coverage
- Time-sensitive risk prediction
- Secure payment integration
- Enhanced driver identity verification
- Mobile application development

## Acknowledgements

- Project guide: Dr. Archana B N
- Department of Computer Science and Engineering (Data Science)
- Sai Vidya Institute of Technology
- OpenStreetMap contributors
- Historical dataset contributors

## Disclaimer

SafeHer provides historical risk information and
route recommendations for academic demonstration
purposes. It does not guarantee the safety of any
location, journey or individual.
=======
# Collabarating_deepti
Advanced
>>>>>>> b782e0887a591ec87200146b33fcad76bacd4b39
