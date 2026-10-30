from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.config import settings
from app.core.database import get_db
from app.ai import AIProviderFactory, AIConfigurationError

router = APIRouter()


@router.get("/health")
async def health_check(db: AsyncSession = Depends(get_db)):
    """Health check endpoint validating API, database connectivity, and AI provider readiness."""
    db_status = "connected"
    try:
        await db.execute(text("SELECT 1"))
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"

    # Check AI Provider Health
    try:
        ai_provider = AIProviderFactory.get_provider()
        ai_health_data = await ai_provider.check_health()
        ai_status = {
            "enabled": settings.AI_ENABLED,
            "provider": ai_health_data.provider,
            "healthy": ai_health_data.is_healthy,
            "model": ai_health_data.model,
            "simulated": ai_health_data.is_simulated,
            "error": ai_health_data.error,
        }
    except AIConfigurationError as e:
        ai_status = {
            "enabled": settings.AI_ENABLED,
            "provider": settings.AI_PROVIDER,
            "healthy": False,
            "model": settings.AI_MODEL or "unknown",
            "simulated": False,
            "error": str(e),
        }
    except Exception as e:
        ai_status = {
            "enabled": settings.AI_ENABLED,
            "provider": settings.AI_PROVIDER,
            "healthy": False,
            "model": settings.AI_MODEL or "unknown",
            "simulated": False,
            "error": f"AI health probe failed: {str(e)}",
        }

    return {
        "status": "healthy" if db_status == "connected" else "degraded",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "mode": "mock_mode" if settings.MOCK_MODE else "live_mode",
        "database": db_status,
        "active_route_provider": "google_maps" if settings.USE_LIVE_PROVIDERS and settings.GOOGLE_MAPS_API_KEY else "mock",
        "active_hotel_provider": "mock",
        "ai": ai_status,
        "api_spending": "0.00 INR (100% Zero-Spend Architecture)",
    }
