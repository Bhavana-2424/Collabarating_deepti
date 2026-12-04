from fastapi.testclient import TestClient
from main import app
from copy import deepcopy

client = TestClient(app)

VALID_REQUEST = {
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


def test_valid_route_request():
    response = client.post("/routing/", json=VALID_REQUEST)

    assert response.status_code == 200

    data = response.json()

    assert data["is_mock"] is False
    assert len(data["routes"]) > 0


def test_invalid_coordinates():
    data = deepcopy(VALID_REQUEST)
    data["origin"]["lat"] = 100

    response = client.post("/routing/", json=data)

    assert response.status_code == 422


def test_same_origin_destination():
    data = deepcopy(VALID_REQUEST)
    data["destination"] = data["origin"].copy()

    response = client.post("/routing/", json=data)

    assert response.status_code == 400


def test_invalid_preference():
    data = deepcopy(VALID_REQUEST)
    data["preference"] = "invalid"

    response = client.post("/routing/", json=data)

    assert response.status_code == 422


def test_missing_required_fields():
    response = client.post("/routing/", json={})

    assert response.status_code == 422


def test_route_geometry():
    response = client.post("/routing/", json=VALID_REQUEST)

    assert response.status_code == 200

    routes = response.json()["routes"]

    assert len(routes) > 0

    for route in routes:

        assert route["distance_km"] > 0
        assert len(route["geometry"]) >= 2

        for point in route["geometry"]:
            assert -90 <= point["lat"] <= 90
            assert -180 <= point["lon"] <= 180


def test_route_risk_scores():
    response = client.post("/routing/", json=VALID_REQUEST)

    assert response.status_code == 200

    routes = response.json()["routes"]

    assert len(routes) > 0

    for route in routes:

        assert route["risk_score"] is not None
        assert 0 <= route["risk_score"] <= 1


def test_outside_study_area():
    data = deepcopy(VALID_REQUEST)

    data["origin"] = {
        "lat": 13.1007,
        "lon": 77.5963
    }

    response = client.post("/routing/", json=data)

    assert response.status_code == 400
    assert "outside" in response.json()["detail"].lower()


def test_route_alternatives():
    response = client.post("/routing/", json=VALID_REQUEST)

    assert response.status_code == 200

    routes = response.json()["routes"]

    route_types = {
        route["route_type"] for route in routes
    }

    assert "shortest" in route_types
    assert "balanced" in route_types
    assert "lower_risk" in route_types


def test_shortest_route_distance():
    response = client.post("/routing/", json=VALID_REQUEST)

    assert response.status_code == 200

    routes = response.json()["routes"]

    shortest = next(
        route for route in routes
        if route["route_type"] == "shortest"
    )

    for route in routes:
        assert shortest["distance_km"] <= route["distance_km"]


def test_preferred_route_order():
    data = deepcopy(VALID_REQUEST)
    data["preference"] = "lower_risk"

    response = client.post("/routing/", json=data)

    assert response.status_code == 200

    assert response.json()["routes"][0]["route_type"] == "lower_risk"