
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.sql import func
from database.connection import Base


class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)

    booking_id = Column(
        Integer, ForeignKey("bookings.id"),
        unique=True, nullable=False
    )

    user_id = Column(
        Integer, ForeignKey("users.id"), nullable=False
    )

    provider_id = Column(
        Integer, ForeignKey("providers.id"), nullable=False
    )

    rating = Column(Integer, nullable=False)
    comment = Column(String(500), nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
