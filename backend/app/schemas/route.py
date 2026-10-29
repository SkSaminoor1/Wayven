from typing import List, Optional
from pydantic import BaseModel, Field
from app.schemas.common import GeoPoint


class RouteSegment(BaseModel):
    segment_index: int
    origin: GeoPoint
    destination: GeoPoint
    distance_km: float
    duration_minutes: float
    highway_code: Optional[str] = None
    is_expressway: bool = False
    is_ghat_section: bool = False
    motorcycles_allowed: bool = True
    elevation_gain_m: Optional[float] = None


class RouteResult(BaseModel):
    provider: str = Field(default="mock", description="'mock' or 'google_maps'")
    origin: GeoPoint
    destination: GeoPoint
    total_distance_km: float
    total_duration_hours: float
    segments: List[RouteSegment] = Field(default_factory=list)
    full_polyline: List[List[float]] = Field(default_factory=list, description="Array of [lat, lng] pairs")
    is_simulated: bool = Field(default=True)
    summary: Optional[str] = None


class CorridorSummary(BaseModel):
    id: str
    title: str
    description: str
    origin: GeoPoint
    destination: GeoPoint
    distance_km: float
    duration_hours: float
    recommended_days_car: int
    recommended_days_bike: int
    staging_stops: List[dict] = Field(default_factory=list)
    pit_stops: List[dict] = Field(default_factory=list)
    advisories: List[dict] = Field(default_factory=list)
    polyline: List[List[float]] = Field(default_factory=list)

