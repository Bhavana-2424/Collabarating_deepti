from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Float, LargeBinary
from sqlalchemy.orm import deferred
from database.connection import Base


class Provider(Base):
    __tablename__ = "providers"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer, ForeignKey("users.id"),
        unique=True, nullable=False
    )

    vehicle_type = Column(String(50), nullable=False)
    vehicle_number = Column(String(30), unique=True, nullable=False)

    location = Column(String(150), nullable=False)
    city = Column(String(100), default="Bengaluru")

    experience = Column(Integer, nullable=False)
    description = Column(String(500))
    languages = Column(String(200), default="Kannada,English")

    fare_per_km = Column(Float, nullable=False)
    available = Column(Boolean, default=True)
    verified = Column(Boolean, default=False)
    licence_photo = deferred(Column(LargeBinary, nullable=True))
