

from typing import Optional, List
from datetime import date

from fastapi import APIRouter, Depends, UploadFile, File, Query,Form
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import require_admin
from app.models.user import User, UserRole
from app.models.booking import BookingStatus
from app.models.vehicle import VehicleStatus
from app.schemas.vehicle import VehicleCreate, VehicleUpdate, VehicleResponse
from app.schemas.booking import BookingResponse, BookingStatusUpdate
from app.schemas.user import UserResponse
from app.services import vehicle_service, booking_service

router = APIRouter(prefix="/admin", tags=["Admin Dashboard"])



@router.get("/dashboard")
def admin_dashboard(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Summary statistics for the admin's home page.
    Returns total counts for bookings, vehicles, users, and revenue.
    """
    from app.models.booking import Booking
    from app.models.vehicle import Vehicle
    from sqlalchemy import func

    total_bookings = db.query(Booking).count()
    pending_bookings = db.query(Booking).filter(Booking.status == BookingStatus.pending).count()
    approved_bookings = db.query(Booking).filter(Booking.status == BookingStatus.approved).count()
    canceled_bookings = db.query(Booking).filter(Booking.status == BookingStatus.canceled).count()

    total_vehicles = db.query(Vehicle).count()
    available_vehicles = db.query(Vehicle).filter(Vehicle.status == VehicleStatus.available).count()
    booked_vehicles = db.query(Vehicle).filter(Vehicle.status == VehicleStatus.booked).count()

    total_clients = db.query(User).filter(User.role == UserRole.client).count()
    total_drivers = db.query(User).filter(User.role == UserRole.driver).count()

    total_revenue = db.query(func.sum(Booking.total_price)).filter(
        Booking.status == BookingStatus.approved
    ).scalar() or 0

    return {
        "bookings": {
            "total": total_bookings,
            "pending": pending_bookings,
            "approved": approved_bookings,
            "canceled": canceled_bookings,
        },
        "vehicles": {
            "total": total_vehicles,
            "available": available_vehicles,
            "booked": booked_vehicles,
        },
        "users": {
            "total_clients": total_clients,
            "total_drivers": total_drivers,
        },
        "revenue": {
            "total_approved_rwf": float(total_revenue),
        },
    }




@router.post("/vehicles", response_model=VehicleResponse, status_code=201)
def create_vehicle(
    brand: str = Form(...),
    model: str = Form(...),
    type: str = Form(...),
    price: float = Form(...),
    driver_id: Optional[int] = Form(None),
    file: UploadFile = File(None),

    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    data = VehicleCreate(
        brand=brand,
        model=model,
        type=type,
        price=price,
        driver_id=driver_id,
    )

    return vehicle_service.create_vehicle(data, db, file)


@router.get("/vehicles")
def list_vehicles(
    brand: Optional[str] = Query(None, description="Filter by brand, e.g. Toyota"),
    model: Optional[str] = Query(None, description="Filter by model, e.g. Prado"),
    type: Optional[str] = Query(None, description="Filter by vehicle type"),
    status: Optional[VehicleStatus] = Query(None, description="available or booked"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(10, ge=1, le=50, description="Results per page"),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    List all vehicles with optional filters and pagination.
    Any combination of brand, model, type, and status can be used.
    """
    return vehicle_service.list_vehicles(db, brand, model, type, status, page, page_size)


@router.get("/vehicles/{vehicle_id}", response_model=VehicleResponse)
def get_vehicle(
    vehicle_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Get full details of a single vehicle."""
    return vehicle_service.get_vehicle(vehicle_id, db)


@router.put("/vehicles/{vehicle_id}", response_model=VehicleResponse)
def update_vehicle(
    vehicle_id: int,
    data: VehicleUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Update vehicle details (any field)."""
    return vehicle_service.update_vehicle(vehicle_id, data, db)


@router.delete("/vehicles/{vehicle_id}")
def delete_vehicle(
    vehicle_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Remove a vehicle from the fleet."""
    return vehicle_service.delete_vehicle(vehicle_id, db)


# @router.post("/vehicles/{vehicle_id}/image", response_model=VehicleResponse)
# def upload_vehicle_image(
#     vehicle_id: int,
#     file: UploadFile = File(..., description="JPG, PNG, or WebP image of the vehicle"),
#     admin: User = Depends(require_admin),
#     db: Session = Depends(get_db),
# ):
#     """Upload a photo for a vehicle. Accepted formats: jpg, png, webp."""
#     return vehicle_service.upload_vehicle_image(vehicle_id, file, db)


# @router.put("/vehicles/{vehicle_id}/driver", response_model=VehicleResponse)
# def assign_driver(
#     vehicle_id: int,
#     driver_id: Optional[int] = Query(None, description="Driver user ID. Pass null to unassign."),
#     admin: User = Depends(require_admin),
#     db: Session = Depends(get_db),
# ):
#     """Assign a driver to a vehicle. Set driver_id=null to remove the current driver."""
#     return vehicle_service.assign_driver(vehicle_id, driver_id, db)



@router.get("/bookings")
def list_all_bookings(
    status: Optional[BookingStatus] = Query(None, description="Filter by booking status"),
    destination: Optional[str] = Query(None, description="Filter by destination name"),
    client_id: Optional[int] = Query(None, description="Filter by client ID"),
    pick_date_from: Optional[date] = Query(None, description="Bookings starting on or after this date"),
    pick_date_to: Optional[date] = Query(None, description="Bookings starting on or before this date"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    View all bookings across all clients.
    Filterable by status, destination, client, and date range.
    """
    return booking_service.list_all_bookings(
        db, status, destination, client_id, pick_date_from, pick_date_to, page, page_size
    )


@router.put("/bookings/{booking_id}/status", response_model=BookingResponse)
def update_booking_status(
    booking_id: int,
    data: BookingStatusUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Approve or cancel a booking.
    - approved: confirms the booking
    - canceled: frees the vehicle back to available
    """
    return booking_service.update_booking_status(booking_id, data.status, db)




@router.get("/users", response_model=List[UserResponse])
def list_users(
    role: Optional[UserRole] = Query(None, description="Filter by role: client, driver, admin"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """List all registered users, optionally filtered by role."""
    query = db.query(User)
    if role:
        query = query.filter(User.role == role)

    offset = (page - 1) * page_size
    users = query.offset(offset).limit(page_size).all()
    return users


@router.get("/users/{user_id}", response_model=UserResponse)
def get_user(
    user_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Get details of a specific user."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="User not found.")
    return user