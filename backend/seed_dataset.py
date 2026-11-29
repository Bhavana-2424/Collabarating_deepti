
import csv
import secrets
from pathlib import Path

from database.connection import SessionLocal
from models.user import User
from models.provider import Provider
from utils.security import hash_password

DATASET_DIR = Path(__file__).resolve().parent.parent / "dataset"

db = SessionLocal()


def read_csv(filename):
    with open(
        DATASET_DIR / filename,
        encoding="utf-8-sig",
        newline=""
    ) as file:
        return list(csv.DictReader(file))


def seed_data():
    users_added = 0
    drivers_added = 0

    vehicle_mapping = {
        "Hatchback": "Car",
        "Sedan": "Car",
        "SUV": "Car",
        "Car": "Car",
        "Scooter": "Scooter"
    }

    vehicles = {
        row["driver_id"]: row
        for row in read_csv("vehicles.csv")
    }

    # Import synthetic passengers
    for row in read_csv("users.csv"):
        email = f"demo.passenger.{row['user_id']}@example.com"

        existing = db.query(User).filter(
            User.email == email
        ).first()

        if existing:
            continue

        user = User(
            full_name=row["name"],
            email=email,
            hashed_password=hash_password(
                secrets.token_urlsafe(24)
            ),
            role="user"
        )

        db.add(user)
        users_added += 1

    db.flush()

    # Import synthetic drivers
    for row in read_csv("drivers.csv"):
        driver_id = row["driver_id"]

        if row["gender"].strip().lower() != "female":
            continue

        vehicle = vehicles.get(driver_id)

        if not vehicle:
            continue

        email = f"demo.driver.{driver_id}@example.com"

        existing = db.query(User).filter(
            User.email == email
        ).first()

        if existing:
            continue

        driver = User(
            full_name=row["name"],
            email=email,
            hashed_password=hash_password(
                secrets.token_urlsafe(24)
            ),
            role="user"
        )

        db.add(driver)
        db.flush()

        provider = Provider(
            user_id=driver.id,
            vehicle_type=vehicle_mapping[
                vehicle["vehicle_type"]
            ],
            vehicle_number=f"DEMO-{driver_id}",
            location=row["location"],
            city=row["location"],
            experience=0,
            description="Synthetic driver for demo testing",
            languages="",
            fare_per_km=15.0,
            available=False,
            verified=False
        )

        db.add(provider)
        drivers_added += 1

    db.commit()

    print("Dataset imported successfully!")
    print(f"Passengers added: {users_added}")
    print(f"Drivers added: {drivers_added}")


try:
    seed_data()

except Exception as error:
    db.rollback()
    print("Import failed:", error)

finally:
    db.close()
