
from database import get_connection


def search_drivers(location, travel_date, required_start, required_end):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT DISTINCT
            d.driver_id,
            d.name,
            d.phone,
            d.location,
            d.rating,
            v.vehicle_type
        FROM Drivers d
        JOIN Availability a
            ON d.driver_id = a.driver_id
        LEFT JOIN Vehicles v
            ON d.driver_id = v.driver_id
        WHERE LOWER(d.location) LIKE LOWER(?)
        AND d.gender = 'Female'
        AND a.available_date = ?
        AND a.start_time <= ?
        AND a.end_time >= ?
        ORDER BY d.rating DESC
    """, (
        "%" + location + "%",
        travel_date,
        required_start,
        required_end
    ))

    results = cursor.fetchall()
    conn.close()

    return results


# Test the search function
if __name__ == "__main__":

    drivers = search_drivers(
        location="Vellore",
        travel_date="2026-11-28",
        required_start="11:00",
        required_end="13:00"
    )

    print("AVAILABLE FEMALE DRIVERS")

    if drivers:
        for driver in drivers:
            print(driver)
    else:
        print("No matching drivers found.")
