from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime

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

from schemas.booking import BENGALURU_TIME
from services.trip_positions import clear_position

router = APIRouter(
    prefix="/bookings",
    tags=["Ride Bookings"]
)


# Create a ride booking
@router.post("/", response_model=BookingResponse, status_code=201)
def create_booking(
    booking: BookingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    provider = db.get(Provider, booking.provider_id)

    if not provider:
        raise HTTPException(404, "Driver not found")

    if not provider.verified:
        raise HTTPException(403, "Driver is not verified")

    if not provider.available:
        raise HTTPException(400, "Driver is unavailable")

    if provider.user_id == current_user.id:
        raise HTTPException(400, "You cannot book your own ride")

    supported = {name.strip().casefold() for name in (provider.languages or "").split(",")}
    if booking.ride_language and booking.ride_language.casefold() not in supported:
        raise HTTPException(422, "This driver does not list the selected language")

    ride_date = booking.ride_date.isoformat()
    ride_time = booking.ride_time.strftime("%H:%M")

    existing_booking = db.query(Booking).filter(
        Booking.provider_id == booking.provider_id,
        Booking.ride_date == ride_date,
        Booking.ride_time == ride_time,
        Booking.status.in_(["pending", "accepted", "completed"])
    ).first()

    if existing_booking:
        raise HTTPException(
            409, "Driver is already booked for this time"
        )

    new_booking = Booking(
        user_id=current_user.id,
        provider_id=booking.provider_id,
        pickup=booking.pickup,
        destination=booking.destination,
        ride_date=ride_date,
        ride_time=ride_time,
        ride_type=booking.ride_type,
        seats=booking.seats,
        booked_for=booking.booked_for,
        ride_language=booking.ride_language,
        payment_method=booking.payment_method,
        notes=booking.notes,
        status="pending"
    )

    db.add(new_booking)
    db.commit()
    db.refresh(new_booking)

    return new_booking


# Passenger booking history
@router.get("/my-bookings", response_model=list[BookingResponse])
def my_bookings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(Booking).filter(
        Booking.user_id == current_user.id
    ).order_by(Booking.id.desc()).all()


# Driver ride requests
@router.get("/requests", response_model=list[BookingResponse])
def provider_requests(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    provider = db.query(Provider).filter(
        Provider.user_id == current_user.id
    ).first()

    if not provider:
        raise HTTPException(403, "Driver account required")

    return db.query(Booking).filter(
        Booking.provider_id == provider.id
    ).order_by(Booking.id.desc()).all()


# Driver accepts or rejects a ride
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
        raise HTTPException(404, "Booking not found")

    if booking.status != "pending":
        raise HTTPException(409, "Booking already processed")

    if update.status == "accepted":
        provider = db.get(Provider, booking.provider_id)

        if not provider.verified or not provider.available:
            raise HTTPException(
                403, "Driver is not verified or available"
            )

        scheduled_time = datetime.fromisoformat(
            f"{booking.ride_date}T{booking.ride_time}"
        )

        if scheduled_time <= datetime.now(BENGALURU_TIME).replace(tzinfo=None):
            raise HTTPException(400, "Ride time has passed")

    booking.status = update.status

    db.commit()
    db.refresh(booking)

    return booking


# Passenger cancels a ride
@router.post("/{booking_id}/cancel", response_model=BookingResponse)
def cancel_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    booking = db.query(Booking).filter(
        Booking.id == booking_id,
        Booking.user_id == current_user.id
    ).first()

    if not booking:
        raise HTTPException(404, "Booking not found")

    if booking.status not in ["pending", "accepted"]:
        raise HTTPException(400, "This ride cannot be cancelled")

    clear_position(booking.id)
    booking.status = "cancelled"

    db.commit()
    db.refresh(booking)

    return booking


# Passenger completes a ride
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
        raise HTTPException(404, "Booking not found")

    if booking.status != "accepted":
        raise HTTPException(
            400, "Only accepted rides can be completed"
        )

    scheduled_time = datetime.fromisoformat(
        f"{booking.ride_date}T{booking.ride_time}"
    )

    if scheduled_time > datetime.now(BENGALURU_TIME).replace(tzinfo=None):
        raise HTTPException(400, "Ride time has not arrived")

    clear_position(booking.id)
    booking.status = "completed"

    db.commit()
    db.refresh(booking)

    return booking