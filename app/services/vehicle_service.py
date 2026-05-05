import os
import uuid
import shutil
from typing import Optional

from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.models.vehicle import Vehicle, VehicleStatus
from app.models.user import User, UserRole
from app.schemas.vehicle import VehicleCreate, VehicleUpdate
from app.config import settings


# ---------------------------
# HELPERS
# ---------------------------
def _get_vehicle_or_404(vehicle_id: int, db: Session) -> Vehicle:
    vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found.")
    return vehicle


# ---------------------------
# CREATE VEHICLE
# ---------------------------
def create_vehicle(
    data: VehicleCreate,
    db: Session,
    file: Optional[UploadFile] = None,
) -> Vehicle:

    # validate driver
    if data.driver_id:
        driver = db.query(User).filter(
            User.id == data.driver_id,
            User.role == UserRole.driver,
        ).first()

        if not driver:
            raise HTTPException(status_code=404, detail="Driver not found.")

    image_path = None

    # handle image upload
    if file:
        allowed_types = {"image/jpeg", "image/png", "image/webp"}

        if file.content_type not in allowed_types:
            raise HTTPException(status_code=400, detail="Invalid image type")

        upload_dir = os.path.join(settings.UPLOAD_DIR, "vehicles")
        os.makedirs(upload_dir, exist_ok=True)

        ext = file.filename.split(".")[-1]
        filename = f"{uuid.uuid4()}.{ext}"
        file_path = os.path.join(upload_dir, filename)

        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        image_path = f"vehicles/{filename}"

    vehicle = Vehicle(
        brand=data.brand,
        model=data.model,
        type=data.type,
        price=data.price,
        driver_id=data.driver_id,
        status=VehicleStatus.available,
        image=image_path,
    )

    db.add(vehicle)
    db.commit()
    db.refresh(vehicle)

    return vehicle


# ---------------------------
# UPDATE VEHICLE
# ---------------------------
def update_vehicle(vehicle_id: int, data: VehicleUpdate, db: Session) -> Vehicle:
    vehicle = _get_vehicle_or_404(vehicle_id, db)

    if data.brand is not None:
        vehicle.brand = data.brand
    if data.model is not None:
        vehicle.model = data.model
    if data.type is not None:
        vehicle.type = data.type
    if data.status is not None:
        vehicle.status = data.status
    if data.price is not None:
        vehicle.price = data.price

    if data.driver_id is not None:
        driver = db.query(User).filter(
            User.id == data.driver_id,
            User.role == UserRole.driver,
        ).first()

        if not driver:
            raise HTTPException(status_code=404, detail="Driver not found.")

        vehicle.driver_id = data.driver_id

    db.commit()
    db.refresh(vehicle)
    return vehicle


# ---------------------------
# DELETE VEHICLE
# ---------------------------
def delete_vehicle(vehicle_id: int, db: Session) -> dict:
    vehicle = _get_vehicle_or_404(vehicle_id, db)
    db.delete(vehicle)
    db.commit()
    return {"message": "Vehicle deleted successfully"}


# ---------------------------
# GET ONE VEHICLE
# ---------------------------
def get_vehicle(vehicle_id: int, db: Session) -> Vehicle:
    return _get_vehicle_or_404(vehicle_id, db)


# ---------------------------
# LIST VEHICLES (FIXED - MISSING BEFORE)
# ---------------------------
def list_vehicles(
    db: Session,
    brand: Optional[str] = None,
    model: Optional[str] = None,
    vehicle_type: Optional[str] = None,   # CHANGED
    status: Optional[VehicleStatus] = None,
    page: int = 1,
    page_size: int = 10,
):
    query = db.query(Vehicle)

    if brand:
        query = query.filter(Vehicle.brand.ilike(f"%{brand}%"))
    if model:
        query = query.filter(Vehicle.model.ilike(f"%{model}%"))
    if vehicle_type:
        query = query.filter(Vehicle.type.ilike(f"%{vehicle_type}%"))
    if status:
        query = query.filter(Vehicle.status == status)

    total = query.count()
    offset = (page - 1) * page_size

    vehicles = query.offset(offset).limit(page_size).all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": vehicles,
    }


# ---------------------------
# ASSIGN DRIVER
# ---------------------------
def assign_driver(vehicle_id: int, driver_id: Optional[int], db: Session) -> Vehicle:
    vehicle = _get_vehicle_or_404(vehicle_id, db)

    if driver_id is not None:
        driver = db.query(User).filter(
            User.id == driver_id,
            User.role == UserRole.driver,
        ).first()

        if not driver:
            raise HTTPException(status_code=404, detail="Driver not found.")

    vehicle.driver_id = driver_id
    db.commit()
    db.refresh(vehicle)
    return vehicle


# ---------------------------
# UPLOAD IMAGE (OPTIONAL ENDPOINT STILL VALID)
# ---------------------------
def upload_vehicle_image(vehicle_id: int, file: UploadFile, db: Session) -> Vehicle:
    vehicle = _get_vehicle_or_404(vehicle_id, db)

    allowed_types = {"image/jpeg", "image/png", "image/webp"}
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Invalid file type.")

    upload_dir = os.path.join(settings.UPLOAD_DIR, "vehicles")
    os.makedirs(upload_dir, exist_ok=True)

    ext = file.filename.split(".")[-1]
    filename = f"{uuid.uuid4()}.{ext}"
    file_path = os.path.join(upload_dir, filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    vehicle.image = f"vehicles/{filename}"

    db.commit()
    db.refresh(vehicle)
    return vehicle