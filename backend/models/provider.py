
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey
from database.connection import Base


class Provider(Base):
    __tablename__ = "providers"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer, ForeignKey("users.id"),
        unique=True, nullable=False
    )

    service_type = Column(String(100), nullable=False)
    location = Column(String(150), nullable=False)
    experience = Column(Integer, nullable=False)
    description = Column(String(500))
    available = Column(Boolean, default=True)
    verified = Column(Boolean, default=False)
