import logging
from typing import List, Optional
import httpx
from app.core.config import settings
from app.schemas.common import GeoPoint
from app.schemas.route import RouteResult, RouteSegment
from app.providers.base import IRouteProvider
from app.providers.route_mock import MockRouteProvider

logger = logging.getLogger(__name__)


class GoogleMapsRouteProvider(IRouteProvider):
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.GOOGLE_MAPS_API_KEY
        self.fallback = MockRouteProvider()

    async def calculate_route(
        self,
        origin: GeoPoint,
        destination: GeoPoint,
        waypoints: Optional[List[GeoPoint]] = None,
        avoid_tolls: bool = False,
        avoid_highways: bool = False,
        vehicle_type: str = "car",
    ) -> RouteResult:
        if not self.api_key or not settings.USE_LIVE_PROVIDERS:
            logger.info("Google Maps API key not set or live providers disabled. Using MockRouteProvider.")
            return await self.fallback.calculate_route(
                origin, destination, waypoints, avoid_tolls, avoid_highways, vehicle_type
            )

        # Call Google Directions API
        try:
            url = "https://maps.googleapis.com/maps/api/directions/json"
            mode = "driving"
            params = {
                "origin": f"{origin.lat},{origin.lng}",
                "destination": f"{destination.lat},{destination.lng}",
                "mode": mode,
                "key": self.api_key,
            }
            if avoid_tolls:
                params["avoid"] = "tolls"
            if avoid_highways:
                params["avoid"] = params.get("avoid", "") + "|highways"

            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(url, params=params)
                resp.raise_for_status()
                data = resp.json()

            if data.get("status") != "OK" or not data.get("routes"):
                logger.warning(f"Google Maps API returned non-OK status: {data.get('status')}. Falling back to mock.")
                return await self.fallback.calculate_route(
                    origin, destination, waypoints, avoid_tolls, avoid_highways, vehicle_type
                )

            route = data["routes"][0]
            leg = route["legs"][0]
            total_dist_km = round(leg["distance"]["value"] / 1000.0, 1)
            total_dur_hours = round(leg["duration"]["value"] / 3600.0, 1)

            # Extract polyline points
            overview_polyline = route.get("overview_polyline", {}).get("points", "")
            decoded_points = self._decode_polyline(overview_polyline)

            return RouteResult(
                provider="google_maps",
                origin=origin,
                destination=destination,
                total_distance_km=total_dist_km,
                total_duration_hours=total_dur_hours,
                segments=[],
                full_polyline=decoded_points,
                is_simulated=False,
                summary=route.get("summary", "Google Maps live route"),
            )
        except Exception as e:
            logger.error(f"Error querying Google Directions API: {e}. Falling back to mock.")
            return await self.fallback.calculate_route(
                origin, destination, waypoints, avoid_tolls, avoid_highways, vehicle_type
            )

    def _decode_polyline(self, polyline_str: str) -> List[List[float]]:
        """Decode a Google encoded polyline string into [[lat, lng], ...]."""
        index, lat, lng = 0, 0, 0
        coordinates = []
        length = len(polyline_str)

        while index < length:
            b, shift, result = 0, 0, 0
            while True:
                b = ord(polyline_str[index]) - 63
                index += 1
                result |= (b & 0x1F) << shift
                shift += 5
                if b < 0x20:
                    break
            dlat = ~(result >> 1) if (result & 1) else (result >> 1)
            lat += dlat

            shift, result = 0, 0
            while True:
                b = ord(polyline_str[index]) - 63
                index += 1
                result |= (b & 0x1F) << shift
                shift += 5
                if b < 0x20:
                    break
            dlng = ~(result >> 1) if (result & 1) else (result >> 1)
            lng += dlng

            coordinates.append([round(lat * 1e-5, 6), round(lng * 1e-5, 6)])

        return coordinates

