import logging
import re
from typing import List, Optional
import httpx
from app.core.config import settings
from app.schemas.common import GeoPoint
from app.schemas.route import RouteResult, RouteSegment
from app.providers.base import IRouteProvider
from app.providers.route_mock import MockRouteProvider

logger = logging.getLogger(__name__)


class GoogleRoutesProvider(IRouteProvider):
    """
    Google Routes API (v2) Adapter.
    Disabled by default (Zero-spend mock architecture).
    Enabled strictly when USE_LIVE_PROVIDERS=true and GOOGLE_ROUTES_API_KEY (or GOOGLE_MAPS_API_KEY) is supplied.
    """
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.GOOGLE_ROUTES_API_KEY or settings.GOOGLE_MAPS_API_KEY
        self.fallback = MockRouteProvider()

    def is_live_enabled(self) -> bool:
        return bool(settings.USE_LIVE_PROVIDERS and self.api_key)

    async def calculate_route(
        self,
        origin: GeoPoint,
        destination: GeoPoint,
        waypoints: Optional[List[GeoPoint]] = None,
        avoid_tolls: bool = False,
        avoid_highways: bool = False,
        vehicle_type: str = "car",
    ) -> RouteResult:
        if not self.is_live_enabled():
            logger.info("Google Routes API is disabled (Mock mode active). Using deterministic MockRouteProvider.")
            return await self.fallback.calculate_route(
                origin, destination, waypoints, avoid_tolls, avoid_highways, vehicle_type
            )

        # Call Google Routes API v2
        try:
            url = "https://routes.googleapis.com/directions/v2:computeRoutes"
            headers = {
                "Content-Type": "application/json",
                "X-Goog-Api-Key": self.api_key,
                "X-Goog-FieldMask": "routes.duration,routes.distanceMeters,routes.polyline.encodedPolyline,routes.description",
            }
            body = {
                "origin": {
                    "location": {
                        "latLng": {"latitude": origin.lat, "longitude": origin.lng}
                    }
                },
                "destination": {
                    "location": {
                        "latLng": {"latitude": destination.lat, "longitude": destination.lng}
                    }
                },
                "travelMode": "TWO_WHEELER" if vehicle_type == "motorcycle" else "DRIVE",
                "routingPreference": "TRAFFIC_AWARE",
            }

            route_modifiers = {}
            if avoid_tolls:
                route_modifiers["avoidTolls"] = True
            if avoid_highways:
                route_modifiers["avoidHighways"] = True
            if route_modifiers:
                body["routeModifiers"] = route_modifiers

            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(url, headers=headers, json=body)
                response.raise_for_status()
                data = response.json()

            routes = data.get("routes", [])
            if not routes:
                logger.warning("Google Routes API returned empty routes. Falling back to MockRouteProvider.")
                return await self.fallback.calculate_route(
                    origin, destination, waypoints, avoid_tolls, avoid_highways, vehicle_type
                )

            primary_route = routes[0]
            distance_meters = primary_route.get("distanceMeters", 0)
            distance_km = round(distance_meters / 1000.0, 1)

            # Parse duration format (e.g., "43200s")
            duration_str = primary_route.get("duration", "0s")
            match = re.search(r"(\d+)", duration_str)
            duration_seconds = int(match.group(1)) if match else 0
            duration_hours = round(duration_seconds / 3600.0, 1)

            encoded_polyline = primary_route.get("polyline", {}).get("encodedPolyline", "")
            decoded_points = self._decode_polyline(encoded_polyline)

            return RouteResult(
                provider="google_routes",
                origin=origin,
                destination=destination,
                total_distance_km=distance_km,
                total_duration_hours=duration_hours,
                segments=[],
                full_polyline=decoded_points if decoded_points else self.fallback._interpolate_polyline(origin, destination),
                is_simulated=False,
                summary=primary_route.get("description", "Live Google Routes v2"),
            )
        except Exception as err:
            logger.error(f"Google Routes API call failed: {err}. Gracefully falling back to MockRouteProvider.")
            return await self.fallback.calculate_route(
                origin, destination, waypoints, avoid_tolls, avoid_highways, vehicle_type
            )

    def _decode_polyline(self, polyline_str: str) -> List[List[float]]:
        if not polyline_str:
            return []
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
