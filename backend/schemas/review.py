
from pydantic import BaseModel, Field


class ReviewCreate(BaseModel):
    booking_id: int = Field(gt=0)
    rating: int = Field(ge=1, le=5)
    comment: str = Field(min_length=2, max_length=500)


class ReviewResponse(ReviewCreate):
    id: int
    user_id: int
    provider_id: int

    model_config = {"from_attributes": True}
