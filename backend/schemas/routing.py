from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field


class Location(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)


class RouteRequest(BaseModel):
    origin: Location
    destination: Location
    time: datetime

    preference: Literal[
        "shortest", "lower_risk", "balanced"
    ] = "balanced"


class RouteOption(BaseModel):
    route_type: Literal[
        "shortest", "lower_risk", "balanced"
    ]

    distance_km: float = Field(ge=0)
    estimated_duration_min: Optional[float] = None

    risk_score: Optional[float] = Field(
        default=None, ge=0, le=1
    )

    geometry: list[Location]


class RouteResponse(BaseModel):
    origin: Location
    destination: Location
    routes: list[RouteOption]

    model_version: Optional[str] = None
    data_timestamp: Optional[datetime] = None
    limitations: str
    is_mock: bool = True