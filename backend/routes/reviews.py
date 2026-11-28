
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database.connection import get_db
from models.review import Review
from models.booking import Booking
from models.user import User
from schemas.review import ReviewCreate, ReviewResponse
from utils.dependencies import get_current_user

router = APIRouter(
    prefix="/reviews",
    tags=["Reviews"]
)


@router.post("/", response_model=ReviewResponse, status_code=201)
def create_review(
    review: ReviewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    booking = db.query(Booking).filter(
        Booking.id == review.booking_id,
        Booking.user_id == current_user.id
    ).first()

    if not booking:
        raise HTTPException(
            status_code=404,
            detail="Booking not found"
        )

    if booking.status != "completed":
        raise HTTPException(
            status_code=400,
            detail="Booking must be completed first"
        )

    existing = db.query(Review).filter(
        Review.booking_id == review.booking_id
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Review already submitted"
        )

    new_review = Review(
        booking_id=booking.id,
        user_id=current_user.id,
        provider_id=booking.provider_id,
        rating=review.rating,
        comment=review.comment
    )

    db.add(new_review)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Review already submitted"
        )

    db.refresh(new_review)

    return new_review


@router.get("/provider/{provider_id}",
            response_model=list[ReviewResponse])
def get_provider_reviews(
    provider_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(Review).filter(
        Review.provider_id == provider_id
    ).all()
