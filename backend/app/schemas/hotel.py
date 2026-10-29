from typing import List, Optional
from pydantic import BaseModel, Field
from app.schemas.common import GeoPoint


class HotelStay(BaseModel):
    id: str
    name: str
    city: str
    location: GeoPoint
    rating: float = Field(default=4.2, ge=1.0, le=5.0)
    star_category: int = Field(default=3, ge=1, le=5)
    estimated_price_inr: float = Field(..., description="Estimated indicative price in INR")
    price_label: str = Field(default="Demo Staging Rate / Night")
    has_secured_parking: bool = Field(default=True, description="Critical for motorcycle riders & loaded cars")
    has_ev_charging: bool = Field(default=False)
    is_bike_friendly: bool = Field(default=True, description="Covered parking bay, tool support, or wash point")
    contact_phone: Optional[str] = None
    amenities: List[str] = Field(default_factory=list)
    is_demo_data: bool = Field(default=True, description="Always true for simulated demo hotel data")
    disclaimer: str = Field(
        default="DEMO DATA: Verified highway transit stay for itinerary staging simulation. Never booked live.",
        description="Explicit user disclaimer"
    )

