

import enum
from sqlalchemy import Column, Integer, String, Enum
from sqlalchemy.orm import relationship

from app.database import Base


class UserRole(str, enum.Enum):
    admin = "admin"
    client = "client"
    driver = "driver"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    phone = Column(String(20), nullable=False)
    password = Column(String(255), nullable=False)  # hashed
    role = Column(Enum(UserRole), nullable=False, default=UserRole.client)

    # Relationships (used by SQLAlchemy for joins, not stored as columns)
    vehicles = relationship("Vehicle", back_populates="driver", foreign_keys="Vehicle.driver_id")
    bookings = relationship("Booking", back_populates="client", foreign_keys="Booking.client_id")