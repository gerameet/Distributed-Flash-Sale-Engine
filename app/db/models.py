import enum
from sqlalchemy import Column, Integer, String, Enum, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base

class SeatStatus(str, enum.Enum):
    AVAILABLE = "AVAILABLE"
    LOCKED = "LOCKED"   # Held by Redis (Soft Lock)
    BOOKED = "BOOKED"   # Purchased (Hard Lock)

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    name = Column(String)

class Event(Base):
    __tablename__ = "events"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    total_seats = Column(Integer)

class Seat(Base):
    __tablename__ = "seats"
    
    id = Column(Integer, primary_key=True, index=True)
    row = Column(String)
    number = Column(Integer)
    event_id = Column(Integer, ForeignKey("events.id"))
    
    # --- The Concurrency Logic ---
    status = Column(Enum(SeatStatus), default=SeatStatus.AVAILABLE)
    
    # OPTIMISTIC LOCKING KEY
    # Every time we update this row, we MUST increment this version.
    # If the DB sees the version has changed since we read it, the update fails.
    version = Column(Integer, default=1, nullable=False)
    
    # Owner (Null if available)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)

class Booking(Base):
    __tablename__ = "bookings"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    seat_id = Column(Integer, ForeignKey("seats.id"))
    status = Column(String, default="CONFIRMED")