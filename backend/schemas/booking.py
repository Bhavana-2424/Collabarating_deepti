from datetime import date, time, datetime, timezone, timedelta

BENGALURU_TIME = timezone(timedelta(hours=5, minutes=30))
from pydantic import BaseModel, Field, model_validator
from typing import Literal


class BookingBase(BaseModel):
    provider_id: int = Field(gt=0)

    pickup: str = Field(min_length=3, max_length=300)
    destination: str = Field(min_length=3, max_length=300)

    ride_date: date
    ride_time: time

    ride_type: str = Field(min_length=2, max_length=50)
    booked_for: Literal["self", "other"] = "self"
    ride_language: Literal["Kannada", "English"] | None = None
    seats: int = Field(default=1, ge=1, le=6)

    payment_method: str = Field(min_length=2, max_length=50)
    notes: str = Field(default="", max_length=500)


class BookingCreate(BookingBase):

    @model_validator(mode="after")
    def validate_ride(self):
        if self.ride_time.tzinfo is not None:
            raise ValueError("Use local ride time")

        if datetime.combine(self.ride_date, self.ride_time) <= datetime.now(BENGALURU_TIME).replace(tzinfo=None):
            raise ValueError("Ride must be scheduled in the future")

        if self.pickup.strip().lower() == self.destination.strip().lower():
            raise ValueError("Pickup and destination must be different")

        return self


class BookingResponse(BookingBase):
    id: int
    user_id: int
    distance_km: float | None = None
    total_fare: float | None = None
    status: str

    model_config = {"from_attributes": True}


class BookingStatusUpdate(BaseModel):
    status: Literal["accepted", "rejected"]