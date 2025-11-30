from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.endpoints import router as booking_router

app = FastAPI(title="Flash Sale Engine")

# --- ENABLE CORS ---
# This allows your HTML file to talk to the backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Flash Sale Engine is Running!"}

app.include_router(booking_router, prefix="/api/v1")