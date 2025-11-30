import asyncio
from app.core.database import engine, Base, AsyncSessionLocal
from app.db.models import Seat, Event, User, SeatStatus

async def init_db():
    async with engine.begin() as conn:
        # 1. Reset Database (Drop all tables and recreate)
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as session:
        # 2. Create a Dummy User
        user = User(email="test@example.com", name="Test User")
        session.add(user)
        
        # 3. Create a Dummy Event
        event = Event(name="Taylor Swift Concert", total_seats=100)
        session.add(event)
        await session.flush() # Flush to get the event.id
        
        # 4. Create 100 Seats (Rows A1-A100)
        seats = []
        for i in range(1, 101):
            seats.append(Seat(
                row="A", 
                number=i, 
                event_id=event.id, 
                status=SeatStatus.AVAILABLE,
                version=1
            ))
        session.add_all(seats)
        await session.commit()
        print("✅ Database initialized with 100 seats!")

if __name__ == "__main__":
    asyncio.run(init_db())