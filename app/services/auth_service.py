from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.user import User
from app.schemas.user import UserRegister, UserLogin, UserUpdate, TokenResponse, UserResponse
from app.core.security import hash_password, verify_password, create_access_token


def register_user(data: UserRegister, db: Session) -> UserResponse:

    existing = db.query(User).filter(User.email == data.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists.",
        )

    user = User(
        name=data.name,
        email=data.email,
        phone=data.phone,
        password=hash_password(data.password),
        role=data.role,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def login_user(data: UserLogin, db: Session) -> TokenResponse:

    user = db.query(User).filter(User.email == data.email).first()

    if not user or not verify_password(data.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )

    # 🔥 FIX: sub MUST be string
    token = create_access_token(
        data={
            "sub": str(user.id),   
            "role": user.role
        }
    )

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


def update_profile(user: User, data: UserUpdate, db: Session) -> UserResponse:

    if data.name:
        user.name = data.name

    if data.phone:
        user.phone = data.phone

    if data.password:
        user.password = hash_password(data.password)

    db.commit()
    db.refresh(user)

    return user