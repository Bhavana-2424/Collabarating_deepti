
from datetime import date
from pydantic import BaseModel, Field, FutureDate
from typing import Literal


class BookingCreate(BaseModel):
    provider_id: int = Field(gt=0)
    service_date: FutureDate
    address: str = Field(min_length=5, max_length=300)
    description: str = Field(default="", max_length=500)


class BookingResponse(BaseModel):
    id: int
    user_id: int
    provider_id: int
    service_date: date
    address: str
    description: str
    status: str

    model_config = {"from_attributes": True}


class BookingStatusUpdate(BaseModel):
    status: Literal["accepted", "rejected"]
