import enum
from sqlalchemy import Column, Integer, String, Enum, ForeignKey, Numeric
from sqlalchemy.orm import relationship

from app.database import Base


class VehicleType(str, enum.Enum):
    suv = "SUV"
    sedan = "Sedan"
    van = "Van"
    bus = "Bus"


class VehicleStatus(str, enum.Enum):
    available = "available"
    booked = "booked"


class Vehicle(Base):
    __tablename__ = "vehicles"

    id = Column(Integer, primary_key=True, index=True)

    image = Column(String(500), nullable=True)

    brand = Column(String(100), nullable=False)
    model = Column(String(100), nullable=False)

    # category (SUV, VAN, BUS...)
    type = Column(Enum(VehicleType), nullable=False)

    status = Column(Enum(VehicleStatus), default=VehicleStatus.available, nullable=False)

    price = Column(Numeric(12, 2), nullable=False)

    driver_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    driver = relationship("User", back_populates="vehicles", foreign_keys=[driver_id])
    bookings = relationship("Booking", back_populates="vehicle")