from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database.connection import get_db
from models.booking import Booking
from models.provider import Provider
from models.user import User
from schemas.booking import BENGALURU_TIME
from services.trip_positions import clear_position, read_positions, update_position
from utils.dependencies import get_admin_user, get_current_user

router = APIRouter(tags=["Trip monitoring"])


class TripPosition(BaseModel):
    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False)
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False)


def lookup(booking_id, db):
    return (db.query(Booking, Provider.user_id)
            .join(Provider, Booking.provider_id == Provider.id)
            .filter(Booking.id == booking_id).one_or_none())


def within_trip_window(booking):
    scheduled = datetime.fromisoformat(f"{booking.ride_date}T{booking.ride_time}")
    now = datetime.now(BENGALURU_TIME).replace(tzinfo=None)
    return (booking.status == "accepted"
            and scheduled - timedelta(hours=1) <= now <= scheduled + timedelta(hours=6))


@router.put("/tracking/{booking_id}")
def publish_position(booking_id: int, position: TripPosition, db: Session = Depends(get_db),
                     user: User = Depends(get_current_user)):
    row = lookup(booking_id, db)
    if row is None or row[1] != user.id:
        raise HTTPException(404, "Assigned booking not found")
    if not within_trip_window(row[0]):
        raise HTTPException(409, "Tracking is only available near the pickup time of an accepted ride")
    update_position(booking_id, position.latitude, position.longitude)
    return {"sharing": True}


@router.delete("/tracking/{booking_id}")
def stop_position(booking_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = lookup(booking_id, db)
    if row is None or row[1] != user.id:
        raise HTTPException(404, "Assigned booking not found")
    clear_position(booking_id)
    return {"sharing": False}


@router.get("/tracking/{booking_id}")
def get_position(booking_id: int, response: Response, db: Session = Depends(get_db),
                 user: User = Depends(get_current_user)):
    row = lookup(booking_id, db)
    if row is None or user.id not in (row[0].user_id, row[1]):
        raise HTTPException(404, "Booking not found")
    response.headers["Cache-Control"] = "no-store"
    return {"position": read_positions().get(booking_id) if within_trip_window(row[0]) else None}


@router.get("/admin/active-rides")
def admin_active_rides(response: Response, db: Session = Depends(get_db), admin: User = Depends(get_admin_user)):
    rows = (db.query(Booking).filter(Booking.status.in_(["pending", "accepted"]))
            .order_by(Booking.id.desc()).limit(100).all())
    positions = read_positions()
    response.headers["Cache-Control"] = "no-store"
    return [{"id": b.id, "status": b.status, "ride_date": b.ride_date, "ride_time": b.ride_time,
             "position": positions.get(b.id) if within_trip_window(b) else None} for b in rows]
