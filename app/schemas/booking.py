

from datetime import date
from typing import Optional
from pydantic import BaseModel, field_validator

from app.models.booking import BookingStatus
from app.schemas.vehicle import VehicleResponse
from app.schemas.user import UserResponse


class BookingCreate(BaseModel):
    
    vehicle_id: int
    pick_date: date
    return_date: date
    origin: str
    destination: str   # e.g. "MUSANZE" — must match PTS rate card destinations

    @field_validator("return_date")
    @classmethod
    def return_after_pick(cls, return_date, info):
        pick = info.data.get("pick_date")
        if pick and return_date < pick:
            raise ValueError("return_date must be on or after pick_date.")
        return return_date


class BookingResponse(BaseModel):
    id: int
    vehicle_id: int
    client_id: int
    pick_date: date
    return_date: date
    origin: str
    destination: str
    total_price: float
    status: BookingStatus
    vehicle: Optional[VehicleResponse] = None
    client: Optional[UserResponse] = None

    class Config:
        from_attributes = True


class BookingStatusUpdate(BaseModel):
    """Used by admin to approve or cancel a booking."""
    status: BookingStatus


class PriceEstimateRequest(BaseModel):
    """
    Used by POST /client/price-estimate
    Client can check the price before committing to a booking.
    """
    vehicle_type: str   # e.g. "Toyota RAV4"
    destination: str    # e.g. "MUSANZE"
    pick_date: date
    return_date: date


class PriceEstimateResponse(BaseModel):
    vehicle_type: str
    destination: str
    days: int
    price_per_trip: float
    total_price: float