import json
import math
from pathlib import Path
from typing import List, Optional
from app.schemas.common import GeoPoint
from app.schemas.hotel import HotelStay, HotelTier, QuoteType
from app.providers.base import IHotelProvider
from app.providers.route_mock import haversine_km


class MockHotelProvider(IHotelProvider):
    def __init__(self, data_path: Optional[str] = None):
        if not data_path:
            data_path = str(Path(__file__).parent.parent / "data" / "demo_hotels.json")
        self.data_path = data_path
        self._hotels = self._load_hotels()

    def _load_hotels(self) -> List[HotelStay]:
        try:
            with open(self.data_path, "r", encoding="utf-8") as f:
                raw_data = json.load(f)
                return [HotelStay(**item) for item in raw_data]
        except Exception:
            return []

    async def get_hotel_by_id(self, hotel_id: str) -> Optional[HotelStay]:
        for h in self._hotels:
            if h.id == hotel_id:
                return h
        return None

    async def search_transit_hotels(
        self,
        location: GeoPoint,
        radius_km: float = 55.0,
        vehicle_type: str = "car",
        min_budget_inr: Optional[float] = None,
        max_budget_inr: Optional[float] = None,
        travelers: int = 1,
    ) -> List[HotelStay]:
        """
        Search curated demo transit hotels with optional budget filtering and room allocation.
        """
        # Calculate rooms needed: 2 adults per room standard
        rooms_needed = max(1, math.ceil(max(1, travelers) / 2))

        # 1. Match hotels within proximity
        nearby: List[HotelStay] = []
        for h in self._hotels:
            dist = haversine_km(location.lat, location.lng, h.location.lat, h.location.lng)
            if dist <= radius_km:
                hotel_copy = h.model_copy()
                hotel_copy.rooms_allocated = rooms_needed
                nearby.append(hotel_copy)

        # 2. If none in radius, grab closest hubs
        if not nearby and self._hotels:
            sorted_by_dist = sorted(
                self._hotels,
                key=lambda h: haversine_km(location.lat, location.lng, h.location.lat, h.location.lng),
            )
            for h in sorted_by_dist[:3]:
                if haversine_km(location.lat, location.lng, h.location.lat, h.location.lng) < 130.0:
                    hotel_copy = h.model_copy()
                    hotel_copy.rooms_allocated = rooms_needed
                    nearby.append(hotel_copy)

        # 3. Dynamic simulated staging stay for arbitrary transit coordinate
        if not nearby:
            town_name = location.name or f"Transit Halt ({location.lat:.2f}N, {location.lng:.2f}E)"
            synth_hotel = HotelStay(
                id=f"demo-stay-{abs(hash((location.lat, location.lng))) % 100000}",
                name=f"{town_name} Highway Residency [DEMO]",
                city=town_name,
                location=location,
                tier=HotelTier.MIDSCALE,
                rating=4.2,
                star_category=3,
                estimated_price_inr=2400.0,
                price_label="Demo Staging Rate / Room / Night",
                quote_type=QuoteType.ESTIMATED_DEMO,
                is_verified_quote=False,
                has_secured_parking=True,
                has_ev_charging=False,
                is_bike_friendly=True,
                rooms_allocated=rooms_needed,
                amenities=["Gated Parking", "Rider Hot Water", "24hr Reception", "Dhaba Adjacent"],
                is_demo_data=True,
                disclaimer="DEMO DATA • DEMO ONLY: Illustrative hotel record for staging simulation. Never a live booking.",
            )
            nearby.append(synth_hotel)

        # 4. Apply budget filters if provided
        filtered = nearby
        if min_budget_inr is not None:
            filtered = [h for h in filtered if h.estimated_price_inr >= min_budget_inr]
        if max_budget_inr is not None:
            filtered = [h for h in filtered if h.estimated_price_inr <= max_budget_inr]

        # If budget filters were too strict and returned 0, return all nearby sorted by price so user can see closest alternatives
        if not filtered and nearby:
            nearby.sort(key=lambda h: h.estimated_price_inr)
            return nearby

        # Sort by distance & rating
        filtered.sort(
            key=lambda h: (
                haversine_km(location.lat, location.lng, h.location.lat, h.location.lng),
                -h.rating,
            )
        )
        return filtered
