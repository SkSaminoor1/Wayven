from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.config import settings
from app.core.database import get_db

router = APIRouter()


@router.get("/health")
async def health_check(db: AsyncSession = Depends(get_db)):
    """Health check endpoint validating API and database connectivity."""
    db_status = "connected"
    try:
        await db.execute(text("SELECT 1"))
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"

    return {
        "status": "healthy" if db_status == "connected" else "degraded",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "mode": "mock_mode" if settings.MOCK_MODE else "live_mode",
        "database": db_status,
        "active_route_provider": "google_maps" if settings.USE_LIVE_PROVIDERS and settings.GOOGLE_MAPS_API_KEY else "mock",
        "active_hotel_provider": "mock",
        "api_spending": "0.00 INR (100% Zero-Spend Architecture)",
    }
