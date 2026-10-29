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
        radius_km: float = 35.0,
        vehicle_type: str = "car",
    ) -> List[HotelStay]:
        """Search curated staging accommodation along the transit corridor."""
        pass

