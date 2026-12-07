import base64
from datetime import datetime, timedelta
from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from database.connection import Base, get_db
from database.local_upgrade import upgrade_local_db
from main import app
from models.user import User
from schemas.booking import BENGALURU_TIME


def test_upgrade_preserves_old_rows(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    with engine.begin() as db:
        db.exec_driver_sql("CREATE TABLE users (id INTEGER PRIMARY KEY)")
        db.exec_driver_sql("CREATE TABLE bookings (id INTEGER PRIMARY KEY)")
        db.exec_driver_sql("INSERT INTO bookings (id) VALUES (1)")
    upgrade_local_db(engine)
    upgrade_local_db(engine)
    with engine.connect() as db:
        assert db.exec_driver_sql("SELECT booked_for FROM bookings WHERE id=1").scalar_one() == "self"
        assert "profile_photo" in db.exec_driver_sql("SELECT * FROM users").keys()
    engine.dispose()


def test_booking_admin_and_profile(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)

    def test_db():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_db] = test_db
    try:
        with TestClient(app) as client:
            def register(kind):
                email, password = f"{kind}@example.com", "demo-test-password"
                result = client.post("/auth/register", json={
                    "email": email, "password": password, "full_name": f"Demo {kind}", "self_declared_woman": True
                })
                assert result.status_code == 201, result.text
                token = client.post("/auth/login", json={"email": email, "password": password}).json()["access_token"]
                return {"Authorization": f"Bearer {token}"}, result.json()["id"]

            rider, _ = register("rider")
            driver, _ = register("driver")
            admin, admin_id = register("admin")
            with Session(engine) as db:
                db.get(User, admin_id).role = "admin"
                db.commit()

            application = {
                "vehicle_type": "Auto", "vehicle_number": "TEST-KA01", "location": "Bengaluru",
                "experience": 4, "available": True,
            }
            test_image = BytesIO()
            Image.new("RGB", (640, 480), "blue").save(test_image, format="PNG")
            application["licence_image"] = base64.b64encode(test_image.getvalue()).decode()
            assert client.post("/auth/register", json={"email": "no@example.com", "password": "long-test-password", "full_name": "Demo account", "self_declared_woman": False}).status_code == 422
            assert client.post("/providers/register", headers=driver, json={**application, "vehicle_type": "Cab"}).status_code == 422
            assert client.post("/providers/register", headers=driver, json={**application, "licence_image": "broken"}).status_code == 422
            assert client.post("/providers/register", headers=driver, json={**application, "fare_per_km": 1}).status_code == 422
            result = client.post("/providers/register", headers=driver, json=application)
            assert result.status_code == 201, result.text
            provider = result.json()
            assert not provider["verified"] and not provider["available"]
            assert "licence_image" not in provider
            licence_url = f"/providers/admin/{provider['id']}/licence"
            assert client.get(licence_url, headers=rider).status_code == 403
            licence = client.get(licence_url, headers=admin)
            assert licence.headers["Cache-Control"] == "no-store"
            assert licence.headers["Content-Type"] == "image/jpeg"
            assert client.patch("/providers/availability", headers=driver, json={"available": True}).status_code == 403
            assert client.get("/providers/admin", headers=rider).status_code == 403
            assert client.get("/providers/admin", headers=admin).json()[0]["full_name"] == "Demo driver"
            fare_url = f"/providers/{provider['id']}/fare"
            assert client.patch(fare_url, headers=driver, json={"fare_per_km": 20}).status_code == 403
            assert client.put("/providers/me", headers=driver, json={**application, "fare_per_km": 20}).status_code == 422
            assert client.patch(fare_url, headers=admin, json={"fare_per_km": 21}).json()["fare_per_km"] == 21
            assert client.patch(f"/providers/{provider['id']}/verify", headers=admin).json()["verified"]
            assert client.patch("/providers/availability", headers=driver, json={"available": True}).json()["available"]

            future = datetime.now(BENGALURU_TIME) + timedelta(minutes=20)
            result = client.post("/bookings/", headers=rider, json={
                "provider_id": provider["id"], "pickup": "MG Road", "destination": "Cubbon Park",
                "ride_date": future.date().isoformat(), "ride_time": future.strftime("%H:%M"),
                "ride_type": "Economy", "seats": 1, "payment_method": "Cash", "booked_for": "other", "ride_language": "Kannada"
            })
            assert result.status_code == 201, result.text
            assert result.json()["booked_for"] == "other"
            assert result.json()["ride_language"] == "Kannada"
            booking_id = result.json()["id"]
            track = f"/tracking/{booking_id}"
            coordinates = {"latitude": 12.97, "longitude": 77.59}
            assert client.put(track, headers=rider, json=coordinates).status_code == 404
            assert client.put(track, headers=driver, json=coordinates).status_code == 409
            assert client.patch(f"/bookings/{booking_id}/status", headers=driver, json={"status": "accepted"}).status_code == 200
            assert client.get(track, headers=rider).json()["position"] is None
            assert client.put(track, headers=driver, json=coordinates).status_code == 200
            assert client.get(track, headers=rider).json()["position"]["latitude"] == 12.97
            assert client.get("/admin/active-rides", headers=rider).status_code == 403
            assert client.get("/admin/active-rides", headers=admin).json()[0]["position"]["longitude"] == 77.59
            assert client.delete(track, headers=driver).status_code == 200
            assert client.get(track, headers=rider).json()["position"] is None
            assert client.get("/bookings/requests", headers=driver).json()[0]["booked_for"] == "other"
            assert client.get("/bookings/my-bookings", headers=rider).json()[0]["booked_for"] == "other"

            response = client.patch("/auth/me", headers=rider, json={"full_name": "Updated Rider", "phone": "9990009990"})
            assert response.status_code == 200 and response.json()["full_name"] == "Updated Rider"
            assert client.get("/auth/me/photo").status_code == 401
            assert client.put("/auth/me/photo", headers=rider, json={"image": "not an image"}).status_code == 422
            photo = BytesIO()
            Image.new("RGB", (640, 480), "blue").save(photo, format="PNG")
            assert client.put("/auth/me/photo", headers=rider, json={"image": base64.b64encode(photo.getvalue()).decode()}).status_code == 200
            stored = client.get("/auth/me/photo", headers=rider).json()["image"]
            assert Image.open(BytesIO(base64.b64decode(stored))).size == (512, 384)
            assert client.get("/auth/me/photo", headers=driver).json()["image"] is None
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()
