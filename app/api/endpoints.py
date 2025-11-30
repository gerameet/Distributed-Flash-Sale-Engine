from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from app.core.database import get_db
from app.db.models import Seat, SeatStatus
from app.services.booking import BookingService, ConcurrencyError, redis_client 

router = APIRouter()

class ReserveRequest(BaseModel):
    user_id: int
    seat_id: int

@router.get("/seats")
async def get_seats(db: AsyncSession = Depends(get_db)):
    """
    Fetch seats and MERGE with Redis Lock status.
    This ensures the frontend sees 'LOCKED' seats even if they aren't in Postgres yet.
    """
    # 1. Get Source of Truth from DB
    result = await db.execute(select(Seat).order_by(Seat.id))
    seats = result.scalars().all()
    
    # 2. Convert to Pydantic/Dict so we can modify 'status' temporarily
    # (SQLAlchemy objects are sometimes immutable/bound to session)
    seats_data = []
    
    # 3. Check Redis for every available seat
    # In production, use MGET or Pipeline for performance. For 100 seats, a loop is fine.
    for seat in seats:
        seat_dict = {
            "id": seat.id,
            "row": seat.row,
            "number": seat.number,
            "status": seat.status, # Default to DB status
            "version": seat.version
        }
        
        # If DB says available, check if Redis disagrees
        if seat.status == SeatStatus.AVAILABLE:
            lock_key = f"seat_lock:{seat.id}"
            is_locked = await redis_client.exists(lock_key)
            if is_locked:
                seat_dict["status"] = "LOCKED"
        
        seats_data.append(seat_dict)

    return seats_data

@router.post("/reserve")
async def reserve_seat(req: ReserveRequest):
    success = await BookingService.reserve_seat(req.user_id, req.seat_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Seat is temporarily held by another user."
        )
    return {"status": "reserved", "message": "Seat held for 10 minutes"}

@router.post("/buy")
async def buy_seat(req: ReserveRequest, db: AsyncSession = Depends(get_db)):
    try:
        booking = await BookingService.purchase_seat(db, req.user_id, req.seat_id)
        return {"status": "confirmed", "booking_id": booking.id}
    except ConcurrencyError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))