

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import require_client
from app.models.user import User
from app.models.booking import BookingStatus
from app.models.vehicle import VehicleStatus
from app.schemas.booking import BookingCreate, BookingResponse, PriceEstimateRequest, PriceEstimateResponse
from app.schemas.vehicle import VehicleResponse
from app.services import vehicle_service, booking_service
from app.utils.price_calculation import VALID_DESTINATIONS, VALID_VEHICLE_TYPES

router = APIRouter(prefix="/client", tags=["Client Dashboard"])


# ===========================================================================
# VEHICLE BROWSING
# ===========================================================================

@router.get("/vehicles")
def browse_vehicles(
    brand: Optional[str] = Query(None, description="Filter by brand, e.g. Toyota"),
    model: Optional[str] = Query(None, description="Filter by model, e.g. RAV4"),
    type: Optional[str] = Query(None, description="Filter by type, e.g. SUV"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    client: User = Depends(require_client),
    db: Session = Depends(get_db),
):
    """
    Browse available vehicles.
    Filter by brand, model, or vehicle type.
    Only available vehicles are shown (not already booked ones).
    """
    # Clients always see only available vehicles
    return vehicle_service.list_vehicles(
        db,
        brand=brand,
        model=model,
        vehicle_type=type,
        status=VehicleStatus.available,   # hardcoded for clients
        page=page,
        page_size=page_size,
    )


@router.get("/vehicles/{vehicle_id}", response_model=VehicleResponse)
def get_vehicle_details(
    vehicle_id: int,
    client: User = Depends(require_client),
    db: Session = Depends(get_db),
):
    """View the full details of a single vehicle."""
    return vehicle_service.get_vehicle(vehicle_id, db)


# ===========================================================================
# PRICE ESTIMATION
# ===========================================================================

# @router.post("/price-estimate", response_model=PriceEstimateResponse)
# def estimate_price(
#     data: PriceEstimateRequest,
#     client: User = Depends(require_client),
# ):
    
#     return booking_service.estimate_price(data)


# ===========================================================================
# BOOKINGS
# ===========================================================================

@router.post("/bookings", response_model=BookingResponse, status_code=201)
def make_booking(
    data: BookingCreate,
    client: User = Depends(require_client),
    db: Session = Depends(get_db),
):
    """
    Make a new booking.

    The total price is calculated automatically from the PTS rate card
    based on the vehicle type and destination. You don't need to provide a price.

    The booking starts with status=pending until an admin approves it.
    """
    return booking_service.create_booking(client.id, data, db)


@router.get("/bookings")
def my_bookings(
    status: Optional[BookingStatus] = Query(None, description="Filter by status: pending, approved, canceled"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    client: User = Depends(require_client),
    db: Session = Depends(get_db),
):
    """View all your bookings. Filter by status if needed."""
    return booking_service.get_client_bookings(client.id, db, status, page, page_size)


@router.get("/bookings/{booking_id}", response_model=BookingResponse)
def get_my_booking(
    booking_id: int,
    client: User = Depends(require_client),
    db: Session = Depends(get_db),
):
    """Get the details of one of your bookings."""
    from app.models.booking import Booking
    booking = db.query(Booking).filter(
        Booking.id == booking_id,
        Booking.client_id == client.id,
    ).first()
    if not booking:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Booking not found.")
    return booking


@router.post("/bookings/{booking_id}/cancel", response_model=BookingResponse)
def cancel_my_booking(
    booking_id: int,
    client: User = Depends(require_client),
    db: Session = Depends(get_db),
):
    """
    Cancel one of your bookings.
    Only pending bookings can be canceled.
    """
    return booking_service.cancel_booking(booking_id, client.id, db)




@router.get("/destinations")
def get_destinations(client: User = Depends(require_client)):
    """
    Return a list of all valid PTS destinations.
    Use these exact names when making a booking.
    """
    return {"destinations": VALID_DESTINATIONS}


@router.get("/vehicle-types")
def get_vehicle_types(client: User = Depends(require_client)):
    """
    Return a list of all vehicle types available in the PTS rate card.
    Use these exact names in the price-estimate endpoint.
    """
    return {"vehicle_types": VALID_VEHICLE_TYPES}