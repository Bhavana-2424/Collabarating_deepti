
from pydantic import BaseModel, Field


class ProviderCreate(BaseModel):
    service_type: str = Field(min_length=2, max_length=100)
    location: str = Field(min_length=2, max_length=150)
    experience: int = Field(ge=0, le=80)
    description: str = Field(default="", max_length=500)
    available: bool = True


class ProviderResponse(ProviderCreate):
    id: int
    user_id: int
    verified: bool

    model_config = {"from_attributes": True}



class ProviderUpdate(BaseModel):
    service_type: str = Field(min_length=2, max_length=100)
    location: str = Field(min_length=2, max_length=150)
    experience: int = Field(ge=0, le=80)
    description: str = Field(default="", max_length=500)
    available: bool


class AvailabilityUpdate(BaseModel):
    available: bool
