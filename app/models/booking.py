
import enum
from datetime import datetime

from sqlalchemy import Column, Integer, String, Enum, ForeignKey, Numeric, DateTime, Date
from sqlalchemy.orm import relationship

from app.database import Base


class BookingStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    canceled = "canceled"


class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)

    client_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False)

    pick_date = Column(Date, nullable=False)
    return_date = Column(Date, nullable=False)
    origin = Column(String(100), nullable=False)
    destination = Column(String(100), nullable=False)   # matched against PTS rate card
    total_price = Column(Numeric(14, 2), nullable=False)

    status = Column(Enum(BookingStatus), default=BookingStatus.pending, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    client = relationship("User", back_populates="bookings", foreign_keys=[client_id])
    vehicle = relationship("Vehicle", back_populates="bookings")