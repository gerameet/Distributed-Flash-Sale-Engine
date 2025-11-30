import redis.asyncio as redis
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.exc import NoResultFound
from app.core.config import settings
from app.db.models import Seat, SeatStatus, Booking

# Connect to Redis
redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)

class ConcurrencyError(Exception):
    pass

class BookingService:
    @staticmethod
    async def reserve_seat(user_id: int, seat_id: int) -> bool:
        """
        STEP 1: The Fast Lock (Redis)
        Tries to acquire a lock in Redis. If it exists, someone else beat us.
        """
        lock_key = f"seat_lock:{seat_id}"
        
        # SET NX (Not Exists) - Only succeeds if key doesn't exist
        # EX 600 - Expire in 10 minutes
        success = await redis_client.set(lock_key, user_id, nx=True, ex=600)
        
        return bool(success)

    @staticmethod
    async def purchase_seat(db: AsyncSession, user_id: int, seat_id: int):
        """
        STEP 2: The Hard Lock (Postgres Optimistic Locking)
        This is where we prevent the 'Double Booking' issue permanently.
        """
        
        # 1. Verify Redis Lock (Optional but good practice: Do we hold the lock?)
        lock_key = f"seat_lock:{seat_id}"
        lock_owner = await redis_client.get(lock_key)
        
        # In a real app, strict checking might happen here. 
        # For simplicity, we assume if they hit this endpoint, they likely held the lock 
        # or we just rely on the DB lock below.

        # 2. Fetch current version
        result = await db.execute(select(Seat).where(Seat.id == seat_id))
        seat = result.scalar_one_or_none()
        
        if not seat:
            raise ValueError("Seat not found")
            
        if seat.status == SeatStatus.BOOKED:
            raise ConcurrencyError("Seat already sold")

        # 3. The Atomic Update (Optimistic Lock)
        # We try to update ONLY IF the version hasn't changed.
        stmt = (
            update(Seat)
            .where(Seat.id == seat_id)
            .where(Seat.version == seat.version)  # <--- CRITICAL CHECK
            .values(
                status=SeatStatus.BOOKED, 
                user_id=user_id,
                version=seat.version + 1          # Increment version
            )
        )
        
        result = await db.execute(stmt)
        
        # 4. Check if it worked
        if result.rowcount == 0:
            # Row count 0 means the WHERE clause failed (version changed!)
            raise ConcurrencyError("Optimistic lock failed: Seat was modified by someone else.")
            
        # 5. Create the Booking Record
        booking = Booking(user_id=user_id, seat_id=seat_id)
        db.add(booking)
        await db.commit()
        
        # 6. Release Redis Lock (Cleanup)
        await redis_client.delete(lock_key)
        
        return booking