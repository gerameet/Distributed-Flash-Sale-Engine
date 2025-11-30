import asyncio
from app.core.database import AsyncSessionLocal
from app.services.booking import BookingService
from app.db.models import User
from sqlalchemy import select

async def test_logic():
    print("🧪 STARTING PHASE 3 LOGIC TEST...")
    
    # 0. SETUP: Create the User first!
    print("   Step 0: Creating User 99...", end=" ")
    async with AsyncSessionLocal() as db:
        # Check if user exists first to avoid unique constraint error on re-runs
        result = await db.execute(select(User).where(User.id == 99))
        user = result.scalar_one_or_none()
        
        if not user:
            user = User(id=99, email="tester99@example.com", name="Tester 99")
            db.add(user)
            await db.commit()
            print("✅ Created!")
        else:
            print("✅ Already exists!")

    # 1. Test Redis Lock (The "Reserve" Step)
    print("   Step 1: Testing Redis Lock...", end=" ")
    success = await BookingService.reserve_seat(user_id=99, seat_id=1)
    if success:
        print("✅ Success! (Lock acquired)")
    else:
        # It might fail if you ran the test previously and the lock is still there (TTL 10 mins)
        print("⚠️  Lock already held (Wait 10 mins or flush Redis)")
        # We continue anyway to test the DB part

    # 2. Test Postgres Commit (The "Buy" Step)
    print("   Step 2: Testing Postgres Purchase...", end=" ")
    async with AsyncSessionLocal() as db:
        try:
            booking = await BookingService.purchase_seat(db, user_id=99, seat_id=1)
            print(f"✅ Success! (Booking ID: {booking.id} created)")
        except Exception as e:
            # If seat 1 is already booked from a previous run, this will correctly fail
            print(f"ℹ️  Note: {e}")

if __name__ == "__main__":
    asyncio.run(test_logic())

