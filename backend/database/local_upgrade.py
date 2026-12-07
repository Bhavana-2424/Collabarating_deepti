"""Add the new columns to an existing local SQLite database without deleting data."""
from sqlalchemy import inspect
from sqlalchemy.engine import Engine


def upgrade_local_db(engine: Engine) -> None:
    # For deployment, use a versioned migration runner before starting workers.
    with engine.begin() as connection:
        inspector = inspect(connection)
        if "booked_for" not in {column["name"] for column in inspector.get_columns("bookings")}:
            connection.exec_driver_sql(
                "ALTER TABLE bookings ADD COLUMN booked_for VARCHAR(10) NOT NULL DEFAULT 'self'"
            )
        if "profile_photo" not in {column["name"] for column in inspector.get_columns("users")}:
            connection.exec_driver_sql("ALTER TABLE users ADD COLUMN profile_photo BLOB")
        if "self_declared_woman" not in {column["name"] for column in inspector.get_columns("users")}:
            connection.exec_driver_sql("ALTER TABLE users ADD COLUMN self_declared_woman BOOLEAN")
        if "ride_language" not in {column["name"] for column in inspector.get_columns("bookings")}:
            connection.exec_driver_sql("ALTER TABLE bookings ADD COLUMN ride_language VARCHAR(12)")
        if inspector.has_table("providers") and "licence_photo" not in {column["name"] for column in inspector.get_columns("providers")}:
            connection.exec_driver_sql("ALTER TABLE providers ADD COLUMN licence_photo BLOB")
