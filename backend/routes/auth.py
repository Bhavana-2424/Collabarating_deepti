import base64
from utils.images import decode_jpeg
from utils.dependencies import get_current_user

from schemas.user import UserLogin, Token, ProfileUpdate, ProfilePhotoUpload
from utils.security import verify_password, create_access_token

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database.connection import get_db
from models.user import User
from schemas.user import UserCreate, UserResponse
from utils.security import hash_password

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=201)
def register(user: UserCreate, db: Session = Depends(get_db)):

    email = user.email.lower()

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    new_user = User(
    full_name=user.full_name,
    email=email,
    hashed_password=hash_password(user.password),
    phone=user.phone,
    self_declared_woman=user.self_declared_woman,
    role="user"
)

    db.add(new_user)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    db.refresh(new_user)

    return new_user



@router.post("/login", response_model=Token)
def login(user: UserLogin, db: Session = Depends(get_db)):

    existing_user = db.query(User).filter(
        User.email == user.email.lower()
    ).first()

    if not existing_user or not verify_password(
        user.password, existing_user.hashed_password
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    access_token = create_access_token(
        data={"sub": str(existing_user.id)}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


@router.get("/me", response_model=UserResponse)
def get_profile(current_user: User = Depends(get_current_user)):
    return current_user

@router.patch("/me", response_model=UserResponse)
def update_profile(
    update: ProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    name = update.full_name.strip()
    if len(name) < 2:
        raise HTTPException(422, "Enter a name with at least two characters")
    current_user.full_name = name
    current_user.phone = update.phone
    db.commit()
    db.refresh(current_user)
    return current_user


@router.get("/me/photo")
def get_profile_photo(response: Response, current_user: User = Depends(get_current_user)):
    response.headers["Cache-Control"] = "no-store"
    photo = current_user.profile_photo
    return {"image": base64.b64encode(photo).decode("ascii") if photo else None}


@router.put("/me/photo")
def put_profile_photo(
    upload: ProfilePhotoUpload,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    current_user.profile_photo = decode_jpeg(upload.image, max_bytes=1_000_000, max_side=512)
    db.commit()
    return {"saved": True}
