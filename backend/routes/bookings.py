
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import date

from database.connection import get_db
from models.booking import Booking
from models.provider import Provider
from models.user import User
from schemas.booking import (
    BookingCreate,
    BookingResponse,
    BookingStatusUpdate
)
from utils.dependencies import get_current_user

router = APIRouter(
    prefix="/bookings",
    tags=["Bookings"]
)


@router.post("/", response_model=BookingResponse, status_code=201)
def create_booking(
    booking: BookingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    provider = db.query(Provider).filter(
        Provider.id == booking.provider_id
    ).first()

    if not provider:
        raise HTTPException(
            status_code=404,
            detail="Provider not found"
        )

    if not provider.verified:
        raise HTTPException(
            status_code=403,
            detail="Provider is not verified"
        )

    if not provider.available:
        raise HTTPException(
            status_code=400,
            detail="Provider is unavailable"
        )

    if provider.user_id == current_user.id:
        raise HTTPException(
            status_code=400,
            detail="You cannot book your own service"
        )

    existing_booking = db.query(Booking).filter(
        Booking.provider_id == booking.provider_id,
        Booking.service_date == booking.service_date.isoformat(),
        Booking.status.in_(["pending", "accepted", "completed"])
    ).first()

    if existing_booking:
        raise HTTPException(
            status_code=409,
            detail="Provider is already booked for this date"
        )

    new_booking = Booking(
        user_id=current_user.id,
        provider_id=booking.provider_id,
        service_date=booking.service_date.isoformat(),
        address=booking.address,
        description=booking.description,
        status="pending"
    )

    db.add(new_booking)
    db.commit()
    db.refresh(new_booking)

    return new_booking


@router.get("/my-bookings", response_model=list[BookingResponse])
def my_bookings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(Booking).filter(
        Booking.user_id == current_user.id
    ).all()


@router.get("/requests", response_model=list[BookingResponse])
def provider_requests(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    provider = db.query(Provider).filter(
        Provider.user_id == current_user.id
    ).first()

    if not provider:
        raise HTTPException(
            status_code=403,
            detail="Provider account required"
        )

    return db.query(Booking).filter(
        Booking.provider_id == provider.id
    ).all()


@router.patch("/{booking_id}/status", response_model=BookingResponse)
def update_booking_status(
    booking_id: int,
    update: BookingStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    booking = db.query(Booking).join(
        Provider, Booking.provider_id == Provider.id
    ).filter(
        Booking.id == booking_id,
        Provider.user_id == current_user.id
    ).first()

    if not booking:
        raise HTTPException(
            status_code=404,
            detail="Booking not found"
        )

    if booking.status != "pending":
        raise HTTPException(
            status_code=409,
            detail="Booking already processed"
        )

    if update.status == "accepted":
        provider = db.get(Provider, booking.provider_id)

        if not provider.verified:
            raise HTTPException(
                status_code=403,
                detail="Provider is not verified"
            )

    booking.status = update.status

    db.commit()
    db.refresh(booking)

    return booking


@router.patch("/{booking_id}/complete", response_model=BookingResponse)
def complete_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    booking = db.query(Booking).filter(
        Booking.id == booking_id,
        Booking.user_id == current_user.id
    ).first()

    if not booking:
        raise HTTPException(
            status_code=404,
            detail="Booking not found"
        )

    if booking.status != "accepted":
        raise HTTPException(
            status_code=400,
            detail="Only accepted bookings can be completed"
        )

    if date.fromisoformat(booking.service_date) > date.today():
        raise HTTPException(
            status_code=400,
            detail="Service date has not arrived yet"
        )

    booking.status = "completed"

    db.commit()
    db.refresh(booking)

    return booking
