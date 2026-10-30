from fastapi import APIRouter
from app.api.v1 import health, corridors, hotels, trips, ai

api_router = APIRouter()
api_router.include_router(health.router, tags=["Health"])
api_router.include_router(corridors.router, prefix="/corridors", tags=["Corridors"])
api_router.include_router(hotels.router, prefix="/hotels", tags=["Hotels"])
api_router.include_router(trips.router, prefix="/trips", tags=["Trips"])
api_router.include_router(ai.router, prefix="/ai", tags=["AI"])

