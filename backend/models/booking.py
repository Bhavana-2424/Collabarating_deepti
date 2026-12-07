from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Float
from sqlalchemy.sql import func
from database.connection import Base


class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer, ForeignKey("users.id"), nullable=False
    )

    provider_id = Column(
        Integer, ForeignKey("providers.id"), nullable=False
    )

    pickup = Column(String(300), nullable=False)
    destination = Column(String(300), nullable=False)

    ride_date = Column(String(30), nullable=False)
    ride_time = Column(String(20), nullable=False)

    ride_type = Column(String(50), nullable=False)
    booked_for = Column(String(10), nullable=False, default="self", server_default="self")
    ride_language = Column(String(12), nullable=True)
    seats = Column(Integer, default=1)
    payment_method = Column(String(50), nullable=False)

    notes = Column(String(500), default="")

    distance_km = Column(Float, nullable=True)
    total_fare = Column(Float, nullable=True)

    status = Column(String(30), default="pending")

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )