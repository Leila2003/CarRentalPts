

from typing import Optional
from pydantic import BaseModel, EmailStr, field_validator

from app.models.user import UserRole




class UserRegister(BaseModel):
    """
    Used by POST /auth/register
    Clients and drivers can register. Admins cannot register via the API.
    """
    name: str
    email: EmailStr
    phone: str
    password: str
    role: UserRole = UserRole.client   # default is client

    @field_validator("role")
    @classmethod
    def role_cannot_be_admin(cls, v):
        if v == UserRole.admin:
            raise ValueError("Admin accounts cannot be created via registration.")
        return v

    @field_validator("password")
    @classmethod
    def password_min_length(cls, v):
        if len(v) < 6:
            raise ValueError("Password must be at least 6 characters.")
        return v


class UserLogin(BaseModel):
    """Used by POST /auth/login"""
    email: EmailStr
    password: str


class UserUpdate(BaseModel):
    """Used by PUT /auth/me — a user updating their own profile"""
    name: Optional[str] = None
    phone: Optional[str] = None
    password: Optional[str] = None


# --------------------------------------------------------------------------- #
#  Response Schemas (outgoing data)                                            #
# --------------------------------------------------------------------------- #

class UserResponse(BaseModel):
    """Returned whenever we show user info — password is EXCLUDED."""
    id: int
    name: str
    email: str
    phone: str
    role: UserRole

    class Config:
        from_attributes = True   # allows conversion from SQLAlchemy model


class TokenResponse(BaseModel):
    """Returned after a successful login."""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse