
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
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

    service_date = Column(String(30), nullable=False)
    address = Column(String(300), nullable=False)
    description = Column(String(500))

    status = Column(String(30), default="pending")

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
