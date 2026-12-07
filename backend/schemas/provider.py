from pydantic import BaseModel, ConfigDict, Field, field_validator
from typing import Literal


class ProviderDetails(BaseModel):
    model_config = ConfigDict(extra="forbid")
    vehicle_type: Literal["Car", "Scooter", "Cab", "Auto"]

    vehicle_number: str = Field(min_length=5, max_length=30)

    location: str = Field(min_length=2, max_length=150)
    city: str = "Bengaluru"

    experience: int = Field(ge=0, le=60)
    description: str = Field(default="", max_length=500)
    languages: str = "Kannada,English"

    available: bool = True


class ProviderCreate(ProviderDetails):
    vehicle_type: Literal["Car", "Scooter", "Auto"]
    licence_image: str = Field(min_length=1, max_length=2_666_668, repr=False)

    @field_validator("languages")
    @classmethod
    def allowed_languages(cls, value: str) -> str:
        chosen = {item.strip() for item in value.split(",")}
        if not chosen or not chosen <= {"Kannada", "English"}:
            raise ValueError("Choose Kannada, English, or both")
        return ",".join(name for name in ("Kannada", "English") if name in chosen)


class ProviderResponse(ProviderDetails):
    id: int
    user_id: int
    verified: bool
    fare_per_km: float = Field(gt=0)

    full_name: str | None = None
    rating: float | None = None
    review_count: int = 0
    completed_rides: int = 0

    model_config = {"from_attributes": True}


class ProviderUpdate(ProviderDetails):
    pass


class AvailabilityUpdate(BaseModel):
    available: bool

class AdminFareUpdate(BaseModel):
    fare_per_km: float = Field(gt=0, le=500, allow_inf_nan=False)

class DriverLicenceUpload(BaseModel):
    image: str = Field(min_length=1, max_length=2_666_668, repr=False)


class AdminProviderResponse(ProviderResponse):
    licence_on_file: bool
    self_declared_woman: bool | None
