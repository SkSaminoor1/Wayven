import json
from pathlib import Path
from typing import List, Optional
from app.schemas.common import GeoPoint
from app.schemas.hotel import HotelStay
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

    async def search_transit_hotels(
        self,
        location: GeoPoint,
        radius_km: float = 60.0,
        vehicle_type: str = "car",
    ) -> List[HotelStay]:
        # 1. Look for seeded hotels within radius
        matches: List[HotelStay] = []
        for h in self._hotels:
            dist = haversine_km(location.lat, location.lng, h.location.lat, h.location.lng)
            if dist <= radius_km:
                matches.append(h)

        if matches:
            return matches

        # 2. If no seeded hotel in immediate vicinity, find the closest one
        if self._hotels:
            closest = min(
                self._hotels,
                key=lambda h: haversine_km(location.lat, location.lng, h.location.lat, h.location.lng),
            )
            dist_to_closest = haversine_km(location.lat, location.lng, closest.location.lat, closest.location.lng)
            if dist_to_closest < 120.0:
                return [closest]

        # 3. Dynamic simulated staging stay for arbitrary transit town
        town_name = location.name or f"Transit Halt ({location.lat:.2f}, {location.lng:.2f})"
        synth_hotel = HotelStay(
            id=f"demo-stay-{abs(hash((location.lat, location.lng))) % 100000}",
            name=f"{town_name} Highway Residency [DEMO]",
            city=town_name,
            location=location,
            rating=4.2,
            star_category=3,
            estimated_price_inr=2400.0,
            price_label="Demo Staging Rate / Night",
            has_secured_parking=True,
            has_ev_charging=False,
            is_bike_friendly=True,
            amenities=["Gated Parking", "Rider Hot Water", "24hr Reception", "Dhaba Adjacent"],
            is_demo_data=True,
            disclaimer="DEMO DATA: Simulated transit accommodation for staging schedule. Never booked live.",
        )
        return [synth_hotel]

