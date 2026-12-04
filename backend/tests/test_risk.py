from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

VALID_PARAMS = {
    "lat": 12.9716,
    "lon": 77.5946,
    "time": "2026-12-04T18:00:00+05:30"
}


def test_valid_risk_request():
    response = client.get("/risk/", params=VALID_PARAMS)

    assert response.status_code == 200

    data = response.json()

    assert data["is_mock"] is False
    assert data["risk_level"] in ["low", "medium", "high"]
    assert 0 <= data["risk_score"] <= 1
    assert data["model_version"] == "logreg-v1.0"


def test_invalid_latitude():
    params = {**VALID_PARAMS, "lat": 100}
    response = client.get("/risk/", params=params)
    assert response.status_code == 422


def test_invalid_longitude():
    params = {**VALID_PARAMS, "lon": 200}
    response = client.get("/risk/", params=params)
    assert response.status_code == 422


def test_missing_parameters():
    response = client.get("/risk/")
    assert response.status_code == 422


def test_invalid_datetime():
    params = {**VALID_PARAMS, "time": "invalid"}
    response = client.get("/risk/", params=params)
    assert response.status_code == 422


def test_unknown_risk_response():
    params = {
        **VALID_PARAMS,
        "lat": 13.1007,
        "lon": 77.5963
    }

    response = client.get("/risk/", params=params)

    assert response.status_code == 200

    data = response.json()

    assert data["risk_score"] is None
    assert data["risk_level"] == "unknown"
    assert data["is_mock"] is False


def test_risk_zones_endpoint():
    response = client.get("/risk/zones")

    assert response.status_code == 200

    data = response.json()

    assert data["is_mock"] is False
    assert data["total_zones"] > 0
    assert data["total_zones"] == len(data["zones"])


def test_risk_zone_values():
    response = client.get("/risk/zones")

    assert response.status_code == 200

    for zone in response.json()["zones"]:

        assert zone["risk_level"] in [
            "low", "medium", "high", "unknown"
        ]

        assert zone["cell_size"] == 0.005

        if zone["risk_level"] == "unknown":
            assert zone["risk_score"] is None
        else:
            assert 0 <= zone["risk_score"] <= 1


def test_historical_risk_time_consistency():
    first = client.get("/risk/", params=VALID_PARAMS)

    second = client.get(
        "/risk/",
        params={
            **VALID_PARAMS,
            "time": "2026-12-04T23:00:00+05:30"
        }
    )

    assert first.status_code == 200
    assert second.status_code == 200

    assert first.json()["risk_score"] == second.json()["risk_score"]