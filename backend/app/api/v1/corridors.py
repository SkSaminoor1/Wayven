from typing import List
from fastapi import APIRouter, HTTPException
from app.providers.route_mock import MockRouteProvider
from app.schemas.route import CorridorSummary

router = APIRouter()
mock_provider = MockRouteProvider()


@router.get("/featured", response_model=List[dict])
async def get_featured_corridors():
    """Retrieve curated Indian iconic road-trip corridors."""
    return mock_provider.get_all_corridors()


@router.get("/{corridor_id}")
async def get_corridor_by_id(corridor_id: str):
    """Retrieve details for a specific featured corridor."""
    for c in mock_provider.get_all_corridors():
        if c.get("id") == corridor_id:
            return c
    raise HTTPException(status_code=404, detail="Corridor not found")

