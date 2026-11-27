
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
    tags=["Service Providers"]
)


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
            detail="Provider profile already exists"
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
            detail="Provider profile already exists"
        )

    db.refresh(new_provider)

    return new_provider


@router.get("/search", response_model=list[ProviderResponse])
def search_providers(
    service_type: str = None,
    location: str = None,
    available: bool = True,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Provider).filter(
        Provider.available == available,
        Provider.verified == True
    )

    if service_type:
        query = query.filter(
            Provider.service_type.ilike(f"%{service_type}%")
        )

    if location:
        query = query.filter(
            Provider.location.ilike(f"%{location}%")
        )

    return query.all()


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
            detail="Provider profile not found"
        )

    return provider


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
            detail="Provider profile not found"
        )

    if (
        provider.service_type != update.service_type
        or provider.location != update.location
        or provider.experience != update.experience
        or provider.description != update.description
    ):
        provider.verified = False

    for key, value in update.model_dump().items():
        setattr(provider, key, value)

    db.commit()
    db.refresh(provider)

    return provider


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
            detail="Provider profile not found"
        )

    provider.available = update.available

    db.commit()
    db.refresh(provider)

    return provider


@router.get("/unverified", response_model=list[ProviderResponse])
def get_unverified_providers(
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user)
):
    return db.query(Provider).filter(
        Provider.verified == False
    ).all()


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
            detail="Provider not found"
        )

    provider.verified = True

    db.commit()
    db.refresh(provider)

    return provider
