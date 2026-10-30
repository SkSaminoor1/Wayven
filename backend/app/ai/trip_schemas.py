from enum import Enum
from typing import List, Optional, Dict, Any
from datetime import date
from pydantic import BaseModel, Field
from app.schemas.common import GeoPoint
from app.schemas.vehicle import VehicleProfile, VehicleCategory, VehicleSubtype, FuelType
from app.schemas.trip import TripPlanRequest, TripPreferences, TravelPace


class ParseStatus(str, Enum):
    COMPLETE = "complete"              # All mandatory information present, ready to plan
    NEEDS_CLARIFICATION = "needs_clarification"  # Missing mandatory fields or ambiguous
    INVALID = "invalid"                # Impossible or out-of-boundary constraints


class ClarificationQuestion(BaseModel):
    field: str = Field(..., description="Target preference field name needing clarification")
    question: str = Field(..., description="Conversational question directed to the user")
    options: Optional[List[str]] = Field(default=None, description="Suggested quick-reply choices")


class ExtractedTripPreferences(BaseModel):
    """
    Extracted preferences aligned with TripPlanRequest fields.
    Does not duplicate schemas; holds partial extracted data.
    """
    origin: Optional[GeoPoint] = None
    destination: Optional[GeoPoint] = None
    start_date: Optional[date] = None
    vehicle_category: Optional[VehicleCategory] = None
    vehicle_subtype: Optional[VehicleSubtype] = None
    fuel_type: Optional[FuelType] = None
    mileage_kmpl: Optional[float] = None
    tank_range_km: Optional[float] = None
    travelers: Optional[int] = Field(default=None, ge=1, le=12)
    rooms_count: Optional[int] = Field(default=None, ge=1, le=10)
    hotel_budget: Optional[float] = Field(default=None, ge=800.0, le=50000.0)
    pace: Optional[TravelPace] = None
    preferred_daily_distance: Optional[float] = Field(default=None, ge=40.0, le=1200.0)
    max_driving_duration: Optional[float] = Field(default=None, ge=1.5, le=16.0)
    avoid_tolls: Optional[bool] = None
    prefer_scenic: Optional[bool] = None
    raw_origin_text: Optional[str] = None
    raw_destination_text: Optional[str] = None


class TripParseRequest(BaseModel):
    user_prompt: str = Field(..., min_length=2, description="Natural language trip description")
    context_preferences: Optional[ExtractedTripPreferences] = Field(
        default=None, description="Previously extracted preferences to preserve across turns"
    )


class TripClarifyRequest(BaseModel):
    user_response: str = Field(..., min_length=1, description="User answer to clarification question")
    previous_preferences: ExtractedTripPreferences = Field(
        ..., description="Previously extracted preferences"
    )


class TripParseResponse(BaseModel):
    status: ParseStatus
    extracted_preferences: ExtractedTripPreferences
    missing_fields: List[str] = Field(default_factory=list)
    assumptions: List[str] = Field(default_factory=list)
    clarification_questions: List[ClarificationQuestion] = Field(default_factory=list)
    ready_for_generation: bool = False
    structured_plan_request: Optional[TripPlanRequest] = None

