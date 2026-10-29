from enum import Enum
from typing import List, Optional
from datetime import date
from pydantic import BaseModel, Field
from app.schemas.common import GeoPoint
from app.schemas.vehicle import VehicleProfile, VehicleCategory
from app.schemas.hotel import HotelStay
from app.schemas.advisory import AdvisoryItem


class TravelPace(str, Enum):
    CHILL = "chill"          # Relaxed: 4-5 hours saddle/drive time per day
    BALANCED = "balanced"    # Standard: 6-7 hours saddle/drive time per day
    HARDCORE = "hardcore"    # Iron Butt / Long Haul: 8-10 hours saddle/drive time


class StopType(str, Enum):
    FUEL = "fuel"
    FOOD_CHAI = "food_chai"
    SCENIC_VIEWPOINT = "scenic_viewpoint"
    BORDER_CHECK = "border_check"
    OVERNIGHT_HALT = "overnight_halt"


class TripPreferences(BaseModel):
    pace: TravelPace = Field(default=TravelPace.BALANCED)
    avoid_tolls: bool = Field(default=False)
    avoid_highways: bool = Field(default=False)
    prefer_scenic: bool = Field(default=True)
    allow_night_driving: bool = Field(default=False)


class TripPlanRequest(BaseModel):
    origin: GeoPoint
    destination: GeoPoint
    start_date: Optional[date] = None
    vehicle: VehicleProfile = Field(default_factory=lambda: VehicleProfile.default_for(VehicleCategory.CAR))
    preferences: TripPreferences = Field(default_factory=TripPreferences)


class WaypointStop(BaseModel):
    stop_order: int
    stop_type: StopType
    name: str
    lat: float
    lng: float
    stop_after_km: float
    recommended_duration_min: int = Field(default=20)
    note: Optional[str] = None


class ItineraryDay(BaseModel):
    day_number: int
    date: Optional[str] = None
    start_city: str
    end_city: str
    distance_km: float
    duration_hours: float
    polyline: List[List[float]] = Field(default_factory=list)
    pit_stops: List[WaypointStop] = Field(default_factory=list)
    overnight_stay: Optional[HotelStay] = None
    advisories: List[AdvisoryItem] = Field(default_factory=list)
    summary: str


class CostBreakdown(BaseModel):
    fuel_inr: float
    tolls_inr: float
    hotel_inr: float
    food_misc_inr: float
    total_inr: float
    currency: str = "INR"
    fuel_quantity: float = Field(..., description="Estimated litres (or kWh for EV)")
    disclaimer: str = "Cost estimates are indicative based on current average Indian highway rates."


class ChecklistCategory(BaseModel):
    category_name: str
    items: List[str]


class TripPlanResponse(BaseModel):
    trip_id: str
    title: str
    is_simulated_data: bool = True
    route_provider: str = "mock"
    origin: GeoPoint
    destination: GeoPoint
    total_distance_km: float
    total_duration_hours: float
    total_days: int
    vehicle_profile: VehicleProfile
    preferences: TripPreferences
    vehicle_advisories: List[AdvisoryItem] = Field(default_factory=list)
    days: List[ItineraryDay] = Field(default_factory=list)
    cost_breakdown: CostBreakdown
    packing_checklist: List[ChecklistCategory] = Field(default_factory=list)
    full_route_polyline: List[List[float]] = Field(default_factory=list)

