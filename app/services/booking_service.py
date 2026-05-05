

from datetime import date
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.models.booking import Booking, BookingStatus
from app.models.vehicle import Vehicle, VehicleStatus
from app.schemas.booking import BookingCreate, PriceEstimateRequest, PriceEstimateResponse
from app.utils.price_calculation import calculate_total_price, get_trip_price




def estimate_price(data: PriceEstimateRequest) -> PriceEstimateResponse:
    """
    Return a price estimate for a given vehicle type, destination, and date range.
    This does not create a booking — it's just a preview for the client.
    """
    days = (data.return_date - data.pick_date).days
    if days < 1:
        days = 1

    per_trip = get_trip_price(data.destination.upper(), data.vehicle_type)
    if per_trip is None or per_trip == 0:
        raise HTTPException(
            status_code=400,
            detail=f"No price available for '{data.vehicle_type}' going to '{data.destination}'. "
                   "Check the destination name or vehicle type.",
        )

    return PriceEstimateResponse(
        vehicle_type=data.vehicle_type,
        destination=data.destination.upper(),
        days=days,
        price_per_trip=float(per_trip),
        total_price=float(per_trip * days),
    )




def create_booking(client_id: int, data: BookingCreate, db: Session) -> Booking:
    """
    Create a new booking for a client.

    Steps:
      1. Check the vehicle exists and is available.
      2. Calculate the total price from the PTS rate card.
      3. Mark the vehicle as booked.
      4. Save the booking.
    """
    # 1. Get vehicle and ensure it's available
    vehicle = db.query(Vehicle).filter(Vehicle.id == data.vehicle_id).first()
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found.")
    if vehicle.status != VehicleStatus.available:
        raise HTTPException(
            status_code=400,
            detail="This vehicle is currently not available for booking.",
        )

    # 2. Calculate price
    total_price = calculate_total_price(
        destination=data.destination.upper(),
        vehicle_type=vehicle.type,
        pick_date=data.pick_date,
        return_date=data.return_date,
    )
    if total_price is None:
        raise HTTPException(
            status_code=400,
            detail=f"No PTS rate available for '{vehicle.type}' going to '{data.destination}'. "
                   "Please check the destination name.",
        )

    # 3. Mark vehicle as booked
    vehicle.status = VehicleStatus.booked

    # 4. Create booking
    booking = Booking(
        client_id=client_id,
        vehicle_id=data.vehicle_id,
        pick_date=data.pick_date,
        return_date=data.return_date,
        origin=data.origin,
        destination=data.destination.upper(),
        # vehicle_type=vehicle.type.value,
        total_price=total_price,
        status=BookingStatus.pending,
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return booking


def get_client_bookings(
    client_id: int,
    db: Session,
    booking_status: Optional[BookingStatus] = None,
    page: int = 1,
    page_size: int = 10,
) -> dict:
    """Return a client's bookings, optionally filtered by status, paginated."""
    query = (
        db.query(Booking)
        .options(joinedload(Booking.vehicle))
        .filter(Booking.client_id == client_id)
    )
    if booking_status:
        query = query.filter(Booking.status == booking_status)

    query = query.order_by(Booking.created_at.desc())
    total = query.count()
    offset = (page - 1) * page_size
    bookings = query.offset(offset).limit(page_size).all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
        "items": bookings,
    }


def cancel_booking(booking_id: int, client_id: int, db: Session) -> Booking:
    """
    A client can only cancel their own pending bookings.
    Canceling frees the vehicle back to available.
    """
    booking = db.query(Booking).filter(
        Booking.id == booking_id,
        Booking.client_id == client_id,
    ).first()

    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found.")
    if booking.status != BookingStatus.pending:
        raise HTTPException(
            status_code=400,
            detail="Only pending bookings can be canceled.",
        )

    booking.status = BookingStatus.canceled
    # Free the vehicle
    vehicle = db.query(Vehicle).filter(Vehicle.id == booking.vehicle_id).first()
    if vehicle:
        vehicle.status = VehicleStatus.available

    db.commit()
    db.refresh(booking)
    return booking




def list_all_bookings(
    db: Session,
    booking_status: Optional[BookingStatus] = None,
    destination: Optional[str] = None,
    client_id: Optional[int] = None,
    pick_date_from: Optional[date] = None,
    pick_date_to: Optional[date] = None,
    page: int = 1,
    page_size: int = 10,
) -> dict:
    """Admin can see all bookings with multiple filters."""
    query = (
        db.query(Booking)
        .options(joinedload(Booking.vehicle), joinedload(Booking.client))
        .order_by(Booking.created_at.desc())
    )

    if booking_status:
        query = query.filter(Booking.status == booking_status)
    if destination:
        query = query.filter(Booking.destination.ilike(f"%{destination}%"))
    if client_id:
        query = query.filter(Booking.client_id == client_id)
    if pick_date_from:
        query = query.filter(Booking.pick_date >= pick_date_from)
    if pick_date_to:
        query = query.filter(Booking.pick_date <= pick_date_to)

    total = query.count()
    offset = (page - 1) * page_size
    bookings = query.offset(offset).limit(page_size).all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
        "items": bookings,
    }


def update_booking_status(
    booking_id: int, new_status: BookingStatus, db: Session
) -> Booking:
    """
    Admin approves or cancels a booking.
    If canceled, the vehicle is freed back to available.
    """
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found.")

    old_status = booking.status
    booking.status = new_status

    # Free vehicle if the booking is being canceled
    if new_status == BookingStatus.canceled and old_status != BookingStatus.canceled:
        vehicle = db.query(Vehicle).filter(Vehicle.id == booking.vehicle_id).first()
        if vehicle:
            vehicle.status = VehicleStatus.available

    db.commit()
    db.refresh(booking)
    return booking




def get_driver_trips(
    driver_id: int,
    db: Session,
    booking_status: Optional[BookingStatus] = None,
    destination: Optional[str] = None,
    pick_date_from: Optional[date] = None,
    pick_date_to: Optional[date] = None,
    page: int = 1,
    page_size: int = 10,
) -> dict:
    """
    Return trips assigned to a driver (via the vehicle they drive).
    Filterable by status, destination, and date range.
    """
    # Find vehicles driven by this driver
    driver_vehicle_ids = (
        db.query(Vehicle.id).filter(Vehicle.driver_id == driver_id).all()
    )
    vehicle_ids = [v.id for v in driver_vehicle_ids]

    if not vehicle_ids:
        return {
            "total": 0, "page": page, "page_size": page_size,
            "total_pages": 0, "items": [],
        }

    query = (
        db.query(Booking)
        .options(joinedload(Booking.vehicle), joinedload(Booking.client))
        .filter(Booking.vehicle_id.in_(vehicle_ids))
        .order_by(Booking.pick_date.desc())
    )

    if booking_status:
        query = query.filter(Booking.status == booking_status)
    if destination:
        query = query.filter(Booking.destination.ilike(f"%{destination}%"))
    if pick_date_from:
        query = query.filter(Booking.pick_date >= pick_date_from)
    if pick_date_to:
        query = query.filter(Booking.pick_date <= pick_date_to)

    total = query.count()
    offset = (page - 1) * page_size
    bookings = query.offset(offset).limit(page_size).all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
        "items": bookings,
    }