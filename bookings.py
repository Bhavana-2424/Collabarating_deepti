
from database import get_connection


def book_ride(user_id, driver_id, pickup, destination,
              ride_date, start_time, end_time):

    if start_time >= end_time:
        return "Invalid time slot!"

    conn = get_connection()
    cursor = conn.cursor()

    try:
        # Check driver availability
        cursor.execute("""
            SELECT 1 FROM Availability
            WHERE driver_id = ?
            AND available_date = ?
            AND start_time <= ?
            AND end_time >= ?
        """, (driver_id, ride_date, start_time, end_time))

        if not cursor.fetchone():
            return "Driver is not available."

        # Check overlapping bookings
        cursor.execute("""
            SELECT 1 FROM Bookings
            WHERE driver_id = ?
            AND ride_date = ?
            AND status != 'Cancelled'
            AND start_time < ?
            AND end_time > ?
        """, (driver_id, ride_date, end_time, start_time))

        if cursor.fetchone():
            return "Driver already has another booking."

        # Create booking
        cursor.execute("""
            INSERT INTO Bookings
            (user_id, driver_id, pickup, destination,
             ride_date, start_time, end_time, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'Pending')
        """, (
            user_id, driver_id, pickup, destination,
            ride_date, start_time, end_time
        ))

        conn.commit()
        return "Booking created successfully!"

    except Exception as error:
        conn.rollback()
        return f"Booking failed: {error}"

    finally:
        conn.close()


def update_booking_status(booking_id, new_status):

    if new_status not in ["Pending", "Confirmed", "Cancelled"]:
        return "Invalid booking status."

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE Bookings
        SET status = ?
        WHERE booking_id = ?
    """, (new_status, booking_id))

    if cursor.rowcount == 0:
        conn.close()
        return "Booking not found."

    conn.commit()
    conn.close()

    return "Booking status updated successfully."


def view_bookings(user_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM Bookings
        WHERE user_id = ?
        ORDER BY booking_id DESC
    """, (user_id,))

    results = cursor.fetchall()
    conn.close()

    return results
