

from typing import Optional
from pydantic import BaseModel

from app.models.vehicle import VehicleStatus
from app.schemas.user import UserResponse


class VehicleCreate(BaseModel):
    """Used by POST /admin/vehicles"""
    brand: str
    model: str
    type: str          # must match one of VALID_VEHICLE_TYPES in price_calculator.py
    price: float       # base daily rate in RWF
    driver_id: Optional[int] = None


class VehicleUpdate(BaseModel):
    """Used by PUT /admin/vehicles/{id}"""
    brand: Optional[str] = None
    model: Optional[str] = None
    type: Optional[str] = None
    status: Optional[VehicleStatus] = None
    price: Optional[float] = None
    driver_id: Optional[int] = None


class VehicleResponse(BaseModel):
    id: int
    brand: str
    model: str
    type: str
    status: VehicleStatus
    price: float
    image: Optional[str] = None
    driver_id: Optional[int] = None
    driver: Optional[UserResponse] = None   # populated driver info if assigned

    class Config:
        from_attributes = True