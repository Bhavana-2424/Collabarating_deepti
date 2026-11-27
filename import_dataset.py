import csv
import sqlite3
from pathlib import Path

# Run this script from your project folder. It imports the CSV files
# in module-a/dataset into the existing women_safety.db database.
DB_PATH = Path.cwd() / "women_safety.db"
DATA_DIR = Path(__file__).resolve().parent / "dataset"

def read_rows(filename):
    with open(DATA_DIR / filename, newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))

def import_table(cursor, table, filename, columns):
    rows = read_rows(filename)
    placeholders = ", ".join(["?"] * len(columns))
    column_sql = ", ".join(columns)
    sql = f"INSERT OR IGNORE INTO {table} ({column_sql}) VALUES ({placeholders})"
    values = [tuple(row[col] for col in columns) for row in rows]
    cursor.executemany(sql, values)
    print(f"{table}: processed {len(rows)} rows")

def main():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at {DB_PATH}. Run your database setup first "
            "and make sure women_safety.db is in the current project folder."
        )

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    cursor = conn.cursor()

    # Import parent tables before child tables to satisfy foreign keys.
    import_table(cursor, "Users", "users.csv",
                 ["user_id", "name", "email", "password_hash", "phone"])
    import_table(cursor, "Drivers", "drivers.csv",
                 ["driver_id", "name", "phone", "location", "rating", "gender"])
    import_table(cursor, "Vehicles", "vehicles.csv",
                 ["vehicle_id", "driver_id", "vehicle_type", "registration_number"])
    import_table(cursor, "Availability", "availability.csv",
                 ["availability_id", "driver_id", "available_date", "start_time", "end_time"])
    import_table(cursor, "Bookings", "bookings.csv",
                 ["booking_id", "user_id", "driver_id", "pickup", "destination",
                  "ride_date", "start_time", "end_time", "status"])
    import_table(cursor, "Reviews", "reviews.csv",
                 ["review_id", "user_id", "driver_id", "rating", "comment", "review_date"])

    conn.commit()

    print("\\nImport completed.")
    for table in ["Users", "Drivers", "Vehicles", "Availability", "Bookings", "Reviews"]:
        count = cursor.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"{table}: {count} total records in database")

    conn.close()

if __name__ == "__main__":
    main()
