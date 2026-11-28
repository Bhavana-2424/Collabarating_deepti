
from database import get_connection


def add_review(user_id, driver_id, rating, comment):

    if rating < 1 or rating > 5:
        return "Rating must be between 1 and 5."

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO Reviews
            (user_id, driver_id, rating, comment)
            VALUES (?, ?, ?, ?)
        """, (user_id, driver_id, rating, comment))

        # Update driver's average rating
        cursor.execute("""
            UPDATE Drivers
            SET rating = (
                SELECT AVG(rating)
                FROM Reviews
                WHERE driver_id = ?
            )
            WHERE driver_id = ?
        """, (driver_id, driver_id))

        conn.commit()
        return "Review added successfully!"

    except Exception as error:
        conn.rollback()
        return f"Review failed: {error}"

    finally:
        conn.close()
