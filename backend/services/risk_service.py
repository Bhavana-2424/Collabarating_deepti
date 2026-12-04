import csv
import math
from pathlib import Path
from functools import lru_cache
from datetime import datetime

from schemas.risk import RiskRequest, RiskResponse


PROJECT_ROOT = Path(__file__).resolve().parents[2]

RISK_FILE = (
    PROJECT_ROOT / "module-b" / "models" / "risk_scores.csv"
)

CELL_DEG = 0.005

LIMITATIONS = (
    "Relative historical risk based on reported incidents "
    "and 2023 model scores. Not a real-time prediction. "
    "Low risk does not guarantee safety."
)


@lru_cache(maxsize=1)
def load_risk_scores():

    scores = {}

    with RISK_FILE.open(
        "r", encoding="utf-8", newline=""
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            key = (
                round(float(row["cell_lat"]), 6),
                round(float(row["cell_lon"]), 6)
            )

            scores[key] = row

    return scores


def get_cell_risk(lat: float, lon: float):

    cell_lat = round(
        math.floor(lat / CELL_DEG + 1e-9) * CELL_DEG, 6
    )

    cell_lon = round(
        math.floor(lon / CELL_DEG + 1e-9) * CELL_DEG, 6
    )

    scores = load_risk_scores()

    return scores.get((cell_lat, cell_lon))


def calculate_risk(request: RiskRequest) -> RiskResponse:

    row = get_cell_risk(request.lat, request.lon)

    if row is None:

        return RiskResponse(
            lat=request.lat,
            lon=request.lon,
            time=request.time,
            risk_score=None,
            risk_level="unknown",
            model_version=None,
            data_timestamp=None,
            coverage="Outside historical dataset coverage",
            limitations=LIMITATIONS,
            is_mock=False
        )

    score = (
        float(row["risk_score"])
        if row["risk_score"]
        else None
    )

    return RiskResponse(
        lat=request.lat,
        lon=request.lon,
        time=request.time,
        risk_score=score,
        risk_level=row["risk_level"],
        model_version=row["model_version"],
        data_timestamp=datetime.fromisoformat(
            row["data_timestamp"]
        ),
        coverage=row["coverage"],
        limitations=LIMITATIONS,
        is_mock=False
    )

def get_risk_zones():
    from pyproj import Transformer

    transformer = Transformer.from_crs(
        "EPSG:4326",
        "EPSG:32643",
        always_xy=True
    )

    center_x, center_y = transformer.transform(
        77.5946, 12.9716
    )

    zones = []

    for (lat, lon), row in load_risk_scores().items():

        cell_center_lat = lat + CELL_DEG / 2
        cell_center_lon = lon + CELL_DEG / 2

        x, y = transformer.transform(
            cell_center_lon,
            cell_center_lat
        )

        distance = math.hypot(
            x - center_x,
            y - center_y
        )

        if distance > 3000:
            continue

        zones.append({
            "cell_lat": lat,
            "cell_lon": lon,
            "cell_size": CELL_DEG,
            "risk_score": (
                float(row["risk_score"])
                if row["risk_score"]
                else None
            ),
            "risk_level": row["risk_level"],
            "coverage": row["coverage"]
        })

    return {
        "zones": zones,
        "total_zones": len(zones),
        "model_version": "logreg-v1.0",
        "data_timestamp": "2023-12-31T23:59:59",
        "limitations": LIMITATIONS,
        "is_mock": False
    }