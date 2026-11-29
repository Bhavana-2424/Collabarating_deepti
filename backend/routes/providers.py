
from sqlalchemy import func
from models.review import Review
from models.booking import Booking

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database.connection import get_db
from models.provider import Provider
from models.user import User
from schemas.provider import (
    ProviderCreate,
    ProviderResponse,
    ProviderUpdate,
    AvailabilityUpdate
)
from utils.dependencies import get_current_user, get_admin_user

router = APIRouter(
    prefix="/providers",
    tags=["Women Drivers"]
)


# Register a driver
@router.post("/register", response_model=ProviderResponse, status_code=201)
def register_provider(
    provider: ProviderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    existing = db.query(Provider).filter(
        Provider.user_id == current_user.id
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Driver profile already exists"
        )

    new_provider = Provider(
        user_id=current_user.id,
        **provider.model_dump(),
        verified=False
    )

    db.add(new_provider)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Driver profile or vehicle number already exists"
        )

    db.refresh(new_provider)

    return new_provider


# Search verified drivers
@router.get("/search", response_model=list[ProviderResponse])
def search_providers(
    vehicle_type: str | None = None,
    location: str | None = None,
    available: bool | None = True,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Provider).filter(
        Provider.verified == True,
        Provider.user_id != current_user.id
    )

    if available is not None:
        query = query.filter(
            Provider.available == available
        )

    if vehicle_type:
        query = query.filter(
            Provider.vehicle_type.ilike(f"%{vehicle_type}%")
        )

    if location:
        query = query.filter(
            Provider.location.ilike(f"%{location}%")
        )

    results = []

    for provider in query.all():
        user = db.get(User, provider.user_id)

        rating, review_count = db.query(
            func.avg(Review.rating),
            func.count(Review.id)
        ).filter(
            Review.provider_id == provider.id
        ).one()

        completed_rides = db.query(Booking).filter(
            Booking.provider_id == provider.id,
            Booking.status == "completed"
        ).count()

        data = ProviderResponse.model_validate(
            provider
        ).model_dump()

        data.update({
            "full_name": user.full_name,
            "rating": round(float(rating), 1) if rating is not None else None,
            "review_count": review_count,
            "completed_rides": completed_rides
        })

        results.append(data)

    return results


# Get driver profile
@router.get("/me", response_model=ProviderResponse)
def get_my_provider_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    provider = db.query(Provider).filter(
        Provider.user_id == current_user.id
    ).first()

    if not provider:
        raise HTTPException(
            status_code=404,
            detail="Driver profile not found"
        )

    return provider


# Update driver profile
@router.put("/me", response_model=ProviderResponse)
def update_provider_profile(
    update: ProviderUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    provider = db.query(Provider).filter(
        Provider.user_id == current_user.id
    ).first()

    if not provider:
        raise HTTPException(
            status_code=404,
            detail="Driver profile not found"
        )

    if (
        provider.vehicle_type != update.vehicle_type
        or provider.vehicle_number != update.vehicle_number
        or provider.location != update.location
        or provider.city != update.city
        or provider.experience != update.experience
        or provider.description != update.description
    ):
        provider.verified = False

    for key, value in update.model_dump().items():
        setattr(provider, key, value)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Vehicle number already registered"
        )

    db.refresh(provider)

    return provider


# Update driver availability
@router.patch("/availability", response_model=ProviderResponse)
def update_availability(
    update: AvailabilityUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    provider = db.query(Provider).filter(
        Provider.user_id == current_user.id
    ).first()

    if not provider:
        raise HTTPException(
            status_code=404,
            detail="Driver profile not found"
        )

    provider.available = update.available

    db.commit()
    db.refresh(provider)

    return provider


# Admin: View unverified drivers
@router.get("/unverified", response_model=list[ProviderResponse])
def get_unverified_providers(
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user)
):
    return db.query(Provider).filter(
        Provider.verified == False
    ).all()


# Admin: Verify driver
@router.patch("/{provider_id}/verify", response_model=ProviderResponse)
def verify_provider(
    provider_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user)
):
    provider = db.query(Provider).filter(
        Provider.id == provider_id
    ).first()

    if not provider:
        raise HTTPException(
            status_code=404,
            detail="Driver not found"
        )

    provider.verified = True

    db.commit()
    db.refresh(provider)

    return provider
