

from typing import Optional
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import require_driver
from app.models.user import User
from app.models.vehicle import Vehicle
from app.models.booking import Booking, BookingStatus
from app.schemas.booking import BookingResponse
from app.schemas.vehicle import VehicleResponse
from app.services import booking_service

router = APIRouter(prefix="/driver", tags=["Driver Dashboard"])




@router.get("/dashboard")
def driver_dashboard(
    driver: User = Depends(require_driver),
    db: Session = Depends(get_db),
):
    """
    Summary statistics for the driver's home page.
    Shows total, pending, and approved trips assigned to this driver.
    """
    from datetime import date as today_type
    today = today_type.today()

    # Find this driver's vehicles
    my_vehicle_ids = [
        v.id for v in db.query(Vehicle.id).filter(Vehicle.driver_id == driver.id).all()
    ]

    if not my_vehicle_ids:
        return {
            "message": "No vehicle assigned to you yet.",
            "trips": {"total": 0, "pending": 0, "approved": 0, "upcoming": 0},
        }

    total_trips = db.query(Booking).filter(Booking.vehicle_id.in_(my_vehicle_ids)).count()

    pending_trips = db.query(Booking).filter(
        Booking.vehicle_id.in_(my_vehicle_ids),
        Booking.status == BookingStatus.pending,
    ).count()

    approved_trips = db.query(Booking).filter(
        Booking.vehicle_id.in_(my_vehicle_ids),
        Booking.status == BookingStatus.approved,
    ).count()

    upcoming_trips = db.query(Booking).filter(
        Booking.vehicle_id.in_(my_vehicle_ids),
        Booking.status == BookingStatus.approved,
        Booking.pick_date >= today,
    ).count()

    return {
        "driver": {"id": driver.id, "name": driver.name},
        "trips": {
            "total": total_trips,
            "pending": pending_trips,
            "approved": approved_trips,
            "upcoming": upcoming_trips,
        },
    }




@router.get("/vehicle", response_model=VehicleResponse)
def get_my_vehicle(
    driver: User = Depends(require_driver),
    db: Session = Depends(get_db),
):
    """See which vehicle is currently assigned to you."""
    vehicle = db.query(Vehicle).filter(Vehicle.driver_id == driver.id).first()
    if not vehicle:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=404,
            detail="No vehicle is currently assigned to you. Contact your admin.",
        )
    return vehicle




@router.get("/trips")
def get_my_trips(
    status: Optional[BookingStatus] = Query(
        None, description="Filter by trip status: pending, approved, canceled"
    ),
    destination: Optional[str] = Query(None, description="Filter by destination name"),
    pick_date_from: Optional[date] = Query(None, description="Trips starting on or after this date"),
    pick_date_to: Optional[date] = Query(None, description="Trips starting on or before this date"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    driver: User = Depends(require_driver),
    db: Session = Depends(get_db),
):
    """
    View all trips assigned to you (via your vehicle).

    Filter options:
      - status        : pending, approved, or canceled
      - destination   : e.g. MUSANZE
      - pick_date_from: show trips starting on or after this date
      - pick_date_to  : show trips starting on or before this date
    """
    return booking_service.get_driver_trips(
        driver_id=driver.id,
        db=db,
        booking_status=status,
        destination=destination,
        pick_date_from=pick_date_from,
        pick_date_to=pick_date_to,
        page=page,
        page_size=page_size,
    )


@router.get("/trips/{booking_id}", response_model=BookingResponse)
def get_trip_details(
    booking_id: int,
    driver: User = Depends(require_driver),
    db: Session = Depends(get_db),
):
    """Get full details of a specific trip assigned to you."""
    # Get vehicles driven by this driver
    my_vehicle_ids = [
        v.id for v in db.query(Vehicle.id).filter(Vehicle.driver_id == driver.id).all()
    ]

    booking = db.query(Booking).filter(
        Booking.id == booking_id,
        Booking.vehicle_id.in_(my_vehicle_ids),
    ).first()

    if not booking:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=404,
            detail="Trip not found or not assigned to you.",
        )
    return booking