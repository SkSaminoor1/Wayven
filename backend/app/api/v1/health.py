from fastapi import APIRouter
from app.core.config import settings

router = APIRouter()


@router.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "mode": "mock_mode" if settings.MOCK_MODE else "live_mode",
        "active_route_provider": "google_maps" if settings.USE_LIVE_PROVIDERS and settings.GOOGLE_MAPS_API_KEY else "mock",
        "active_hotel_provider": "mock",
        "api_spending": "0.00 INR (100% Zero-Spend Architecture)",
    }
