from enum import Enum
from typing import List, Optional
from datetime import date
from pydantic import BaseModel, Field, field_validator
from app.schemas.common import GeoPoint
from app.schemas.vehicle import VehicleProfile, VehicleCategory, VehicleSubtype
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


class CandidateOvernightStop(BaseModel):
    name: str
    location: GeoPoint
    distance_from_start_km: float
    driving_time_hours: float
    detour_km: float = 0.0
    overall_rank: int = 1
    overall_score: float = Field(..., ge=0.0, le=100.0, description="Composite score 0-100")
    feasibility_score: float = Field(..., ge=0.0, le=100.0, description="Pace/distance alignment")
    detour_score: float = Field(..., ge=0.0, le=100.0, description="Direct corridor alignment")
    affordability_score: float = Field(..., ge=0.0, le=100.0, description="Alignment with hotel budget")
    location_score: float = Field(..., ge=0.0, le=100.0, description="Safety, transit amenities, parking")
    recommended_hotel: Optional[HotelStay] = None
    selection_reason: str


class TripPreferences(BaseModel):
    pace: TravelPace = Field(default=TravelPace.BALANCED)
    avoid_tolls: bool = Field(default=False)
    avoid_highways: bool = Field(default=False)
    prefer_scenic: bool = Field(default=True)
    allow_night_driving: bool = Field(default=False)
    preferred_daily_distance: Optional[float] = Field(default=None, ge=40.0, le=1200.0)
    max_driving_duration: Optional[float] = Field(default=None, ge=1.5, le=16.0)
    hotel_budget: Optional[float] = Field(default=3500.0, ge=800.0, le=50000.0)
    travelers: int = Field(default=1, ge=1, le=12)


class TripPlanRequest(BaseModel):
    origin: GeoPoint
    destination: GeoPoint
    start_date: Optional[date] = None
    vehicle: VehicleProfile = Field(default_factory=lambda: VehicleProfile.default_for(VehicleCategory.CAR))
    preferences: TripPreferences = Field(default_factory=TripPreferences)

    @field_validator("destination")
    @classmethod
    def check_distinct_endpoints(cls, v: GeoPoint, info) -> GeoPoint:
        origin = info.data.get("origin")
        if origin and abs(origin.lat - v.lat) < 0.005 and abs(origin.lng - v.lng) < 0.005:
            raise ValueError("Origin and destination must be distinct geographic locations.")
        return v

    @field_validator("start_date")
    @classmethod
    def check_future_date(cls, v: Optional[date]) -> Optional[date]:
        if v and v < date.today():
            raise ValueError("Departure date cannot be in the past.")
        return v


class TripPreviewRequest(BaseModel):
    origin: GeoPoint
    destination: GeoPoint
    departure_date: Optional[date] = None
    vehicle_type: VehicleCategory = Field(default=VehicleCategory.CAR)
    vehicle_subtype: Optional[VehicleSubtype] = None
    preferred_daily_distance: Optional[float] = Field(
        default=None, ge=40.0, le=1200.0, description="Target daily driving distance in km"
    )
    max_driving_duration: Optional[float] = Field(
        default=None, ge=1.5, le=16.0, description="Max allowed driving hours per day"
    )
    travelers: int = Field(default=1, ge=1, le=12, description="Number of travelers")
    hotel_budget: Optional[float] = Field(
        default=3500.0, ge=800.0, le=50000.0, description="Maximum budget per room/night in INR"
    )
    avoid_tolls: bool = Field(default=False)
    avoid_highways: bool = Field(default=False)
    prefer_scenic: bool = Field(default=True)

    @field_validator("destination")
    @classmethod
    def check_distinct_endpoints(cls, v: GeoPoint, info) -> GeoPoint:
        origin = info.data.get("origin")
        if origin and abs(origin.lat - v.lat) < 0.005 and abs(origin.lng - v.lng) < 0.005:
            raise ValueError("Origin and destination must be distinct geographic locations.")
        return v

    @field_validator("departure_date")
    @classmethod
    def check_future_date(cls, v: Optional[date]) -> Optional[date]:
        if v and v < date.today():
            raise ValueError("Departure date cannot be in the past.")
        return v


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
    available_hotel_options: List[HotelStay] = Field(default_factory=list)
    candidate_stops_evaluated: List[CandidateOvernightStop] = Field(default_factory=list)
    advisories: List[AdvisoryItem] = Field(default_factory=list)
    summary: str


class RecalculateCostRequest(BaseModel):
    total_distance_km: float = Field(..., ge=1.0)
    total_days: int = Field(default=1, ge=1)
    vehicle: VehicleProfile
    travelers: int = Field(default=1, ge=1, le=20)
    selected_hotel_ids: List[str] = Field(default_factory=list, description="IDs of currently selected hotels per staging night")
    include_tolls: bool = True
    include_food: bool = True
    daily_food_budget_per_person_inr: float = Field(default=750.0, ge=0.0)


class CostBreakdown(BaseModel):
    fuel_inr: float
    tolls_inr: float
    hotel_inr: float
    food_misc_inr: float
    total_inr: float
    cost_per_person_inr: float
    travelers_count: int = Field(default=1, ge=1)
    rooms_count: int = Field(default=1, ge=1)
    currency: str = "INR"
    fuel_quantity: float = Field(..., description="Estimated litres (or kWh for EV)")
    fuel_unit: str = Field(default="litres", description="'litres' or 'kWh'")
    quote_classification: str = Field(
        default="ESTIMATIVE_SIMULATION",
        description="Explicit classification: ESTIMATIVE_SIMULATION vs VERIFIED_QUOTE"
    )
    is_verified_quote: bool = Field(
        default=False,
        description="Strictly False for demo estimates; never claims live inventory"
    )
    disclaimer: str = (
        "Cost breakdown represents planning estimates based on Indian highway fuel rates, "
        "FASTag toll matrices, and demo accommodation rates. Live booking rates require verified partner quotes."
    )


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


class TripPreviewResponse(BaseModel):
    title: str
    is_simulated_data: bool = True
    route_provider: str = "mock"
    origin: GeoPoint
    destination: GeoPoint
    departure_date: str
    total_distance_km: float
    total_duration_hours: float
    total_days: int
    vehicle_profile: VehicleProfile
    constraints: dict = Field(..., description="Applied constraints and limits")
    vehicle_advisories: List[AdvisoryItem] = Field(default_factory=list)
    daily_segments: List[ItineraryDay] = Field(default_factory=list)
    cost_breakdown: CostBreakdown
    packing_checklist: List[ChecklistCategory] = Field(default_factory=list)
    full_route_polyline: List[List[float]] = Field(default_factory=list)
    diagnostics: dict = Field(default_factory=dict, description="Feasibility and ranking diagnostics")


class PackageTier(str, Enum):
    BUDGET = "budget"
    BALANCED = "balanced"
    COMFORT = "comfort"
    SCENIC = "scenic"
    FLEXIBLE = "flexible"


class TripPackage(BaseModel):
    package_id: str
    package_tier: PackageTier
    title: str
    tagline: str
    description: str
    total_distance_km: float
    total_duration_hours: float
    total_days: int
    overnight_stays_count: int
    planned_stops_count: int
    cost_breakdown: CostBreakdown
    plan: TripPlanResponse
    highlights: List[str] = Field(default_factory=list)


class TripPackagesResponse(BaseModel):
    packages: List[TripPackage]
    origin: GeoPoint
    destination: GeoPoint
    departure_date: Optional[str] = None
    vehicle_category: str
    travelers_count: int
    rooms_count: int

