from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field
from app.schemas.common import GeoPoint


class HotelTier(str, Enum):
    BUDGET = "budget"        # ₹1,200 - ₹2,000
    MIDSCALE = "midscale"    # ₹2,100 - ₹3,800
    PREMIUM = "premium"      # ₹3,900+


class QuoteType(str, Enum):
    ESTIMATED_DEMO = "ESTIMATED_DEMO_RATE"
    VERIFIED_PARTNER_QUOTE = "VERIFIED_PARTNER_QUOTE"


class HotelStay(BaseModel):
    id: str
    name: str
    city: str
    location: GeoPoint
    tier: HotelTier = Field(default=HotelTier.MIDSCALE)
    rating: float = Field(default=4.2, ge=1.0, le=5.0)
    star_category: int = Field(default=3, ge=1, le=5)
    estimated_price_inr: float = Field(..., description="Indicative demo price per room per night in INR")
    price_label: str = Field(default="Demo Staging Rate / Room / Night")
    quote_type: QuoteType = Field(
        default=QuoteType.ESTIMATED_DEMO,
        description="Explicit classification separating demo estimates from verified quotes"
    )
    is_verified_quote: bool = Field(
        default=False,
        description="False for simulated inventory; strictly true only with authorized live aggregator quotes"
    )
    has_secured_parking: bool = Field(default=True, description="Critical for motorcycle riders & loaded cars")
    has_ev_charging: bool = Field(default=False)
    is_bike_friendly: bool = Field(default=True, description="Covered parking bay, tool support, or wash point")
    contact_phone: Optional[str] = None
    amenities: List[str] = Field(default_factory=list)
    is_demo_data: bool = Field(default=True, description="Always true for simulated demo hotel data")
    rooms_allocated: int = Field(default=1, ge=1, description="Calculated rooms based on travelers count")
    disclaimer: str = Field(
        default="DEMO DATA • DEMO ONLY: Illustrative hotel record for itinerary planning simulation. Real-time rates & booking require live commercial partner APIs.",
        description="Explicit user disclaimer"
    )
