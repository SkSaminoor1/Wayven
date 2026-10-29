from typing import List, Optional
from fastapi import APIRouter, Query, HTTPException
from app.providers.hotel_mock import MockHotelProvider
from app.schemas.common import GeoPoint
from app.schemas.hotel import HotelStay

router = APIRouter()
hotel_provider = MockHotelProvider()


@router.get("/transit", response_model=List[HotelStay])
async def search_transit_hotels(
    lat: float = Query(..., description="Latitude of staging location"),
    lng: float = Query(..., description="Longitude of staging location"),
    radius_km: float = Query(55.0, description="Search radius in km"),
    vehicle: str = Query("car", description="'car' or 'motorcycle'"),
    min_budget: Optional[float] = Query(None, description="Minimum price per night in INR"),
    max_budget: Optional[float] = Query(None, description="Maximum price per night in INR"),
    travelers: int = Query(1, ge=1, le=20, description="Number of travelers"),
):
    """Search curated highway transit accommodation with budget filters. All inventory is marked as demo/simulation data."""
    location = GeoPoint(lat=lat, lng=lng)
    return await hotel_provider.search_transit_hotels(
        location=location,
        radius_km=radius_km,
        vehicle_type=vehicle,
        min_budget_inr=min_budget,
        max_budget_inr=max_budget,
        travelers=travelers,
    )


@router.get("/{hotel_id}", response_model=HotelStay)
async def get_hotel_details(hotel_id: str):
    """Retrieve details for a specific demo hotel stay."""
    stay = await hotel_provider.get_hotel_by_id(hotel_id)
    if not stay:
        raise HTTPException(status_code=404, detail="Hotel not found")
    return stay
