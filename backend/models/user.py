from sqlalchemy import Column, Integer, String, DateTime, LargeBinary, Boolean
from sqlalchemy.sql import func
from database.connection import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    full_name = Column(String(100), nullable=False)

    email = Column(String(150), unique=True, index=True, nullable=False)

    hashed_password = Column(String(255), nullable=False)

    phone = Column(String(15), nullable=True)

    role = Column(String(30), default="user")

    self_declared_woman = Column(Boolean, nullable=True)
    profile_photo = Column(LargeBinary, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())