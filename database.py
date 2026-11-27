import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_NAME = os.path.join(BASE_DIR, "women_safety.db")


def get_connection():
    conn = sqlite3.connect(DATABASE_NAME)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_tables():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Users (
        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        phone TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Drivers (
        driver_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT,
        location TEXT,
        rating REAL DEFAULT 0,
        gender TEXT DEFAULT 'Female'
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Vehicles (
        vehicle_id INTEGER PRIMARY KEY AUTOINCREMENT,
        driver_id INTEGER NOT NULL,
        vehicle_type TEXT,
        registration_number TEXT,
        FOREIGN KEY (driver_id) REFERENCES Drivers(driver_id)
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Availability (
        availability_id INTEGER PRIMARY KEY AUTOINCREMENT,
        driver_id INTEGER NOT NULL,
        available_date TEXT NOT NULL,
        start_time TEXT NOT NULL,
        end_time TEXT NOT NULL,
        FOREIGN KEY (driver_id) REFERENCES Drivers(driver_id),
        CHECK (start_time < end_time)
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Bookings (
        booking_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        driver_id INTEGER NOT NULL,
        pickup TEXT NOT NULL,
        destination TEXT NOT NULL,
        ride_date TEXT NOT NULL,
        start_time TEXT NOT NULL,
        end_time TEXT NOT NULL,
        status TEXT DEFAULT 'Pending',
        FOREIGN KEY (user_id) REFERENCES Users(user_id),
        FOREIGN KEY (driver_id) REFERENCES Drivers(driver_id),
        CHECK (start_time < end_time),
        CHECK (status IN ('Pending', 'Confirmed', 'Cancelled'))
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Reviews (
        review_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        driver_id INTEGER NOT NULL,
        rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
        comment TEXT,
        review_date TEXT DEFAULT CURRENT_DATE,
        FOREIGN KEY (user_id) REFERENCES Users(user_id),
        FOREIGN KEY (driver_id) REFERENCES Drivers(driver_id)
    )
    """)

    conn.commit()
    conn.close()

    print("All six database tables are ready!")


if __name__ == "__main__":
    create_tables()
