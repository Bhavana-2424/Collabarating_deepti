from pydantic import BaseModel, Field
from typing import Literal


class ProviderCreate(BaseModel):
    vehicle_type: Literal["Car", "Scooter", "Cab", "Auto"]

    vehicle_number: str = Field(min_length=5, max_length=30)

    location: str = Field(min_length=2, max_length=150)
    city: str = "Bengaluru"

    experience: int = Field(ge=0, le=60)
    description: str = Field(default="", max_length=500)
    languages: str = "Kannada,English"

    fare_per_km: float = Field(gt=0)
    available: bool = True


class ProviderResponse(ProviderCreate):
    id: int
    user_id: int
    verified: bool

    full_name: str | None = None
    rating: float | None = None
    review_count: int = 0
    completed_rides: int = 0

    model_config = {"from_attributes": True}


class ProviderUpdate(ProviderCreate):
    pass


class AvailabilityUpdate(BaseModel):
    available: bool