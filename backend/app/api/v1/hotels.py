from typing import List
from fastapi import APIRouter, Query
from app.providers.hotel_mock import MockHotelProvider
from app.schemas.common import GeoPoint
from app.schemas.hotel import HotelStay

router = APIRouter()
hotel_provider = MockHotelProvider()


@router.get("/transit", response_model=List[HotelStay])
async def search_transit_hotels(
    lat: float = Query(..., description="Latitude of staging location"),
    lng: float = Query(..., description="Longitude of staging location"),
    radius_km: float = Query(60.0, description="Search radius in km"),
    vehicle: str = Query("car", description="'car' or 'motorcycle'"),
):
    """Search curated highway transit accommodation. All inventory is marked as demo/simulation data."""
    location = GeoPoint(lat=lat, lng=lng)
    return await hotel_provider.search_transit_hotels(
        location=location,
        radius_km=radius_km,
        vehicle_type=vehicle,
    )

