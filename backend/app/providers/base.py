from abc import ABC, abstractmethod
from typing import List, Optional
from app.schemas.common import GeoPoint
from app.schemas.route import RouteResult
from app.schemas.hotel import HotelStay


class IRouteProvider(ABC):
    @abstractmethod
    async def calculate_route(
        self,
        origin: GeoPoint,
        destination: GeoPoint,
        waypoints: Optional[List[GeoPoint]] = None,
        avoid_tolls: bool = False,
        avoid_highways: bool = False,
        vehicle_type: str = "car",
    ) -> RouteResult:
        """Calculate route geometry, distance, and highway classification."""
        pass


class IHotelProvider(ABC):
    @abstractmethod
    async def search_transit_hotels(
        self,
        location: GeoPoint,
        radius_km: float = 45.0,
        vehicle_type: str = "car",
        min_budget_inr: Optional[float] = None,
        max_budget_inr: Optional[float] = None,
        travelers: int = 1,
    ) -> List[HotelStay]:
        """Search curated staging accommodation along the transit corridor with budget and passenger filtering."""
        pass

    @abstractmethod
    async def get_hotel_by_id(self, hotel_id: str) -> Optional[HotelStay]:
        """Retrieve hotel stay details by unique identifier."""
        pass

