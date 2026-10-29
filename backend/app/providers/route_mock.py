import json
import math
from pathlib import Path
from typing import List, Optional, Tuple
from app.schemas.common import GeoPoint
from app.schemas.route import RouteResult, RouteSegment
from app.providers.base import IRouteProvider


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0  # Earth radius in kilometers
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(R * c, 2)


def is_himalayan_region(lat: float, lng: float) -> bool:
    return lat >= 30.0 and lng >= 75.5


def is_western_ghats(lat: float, lng: float) -> bool:
    return 11.0 <= lat <= 20.0 and 73.0 <= lng <= 75.8


class MockRouteProvider(IRouteProvider):
    def __init__(self, data_path: Optional[str] = None):
        if not data_path:
            data_path = str(Path(__file__).parent.parent / "data" / "corridors.json")
        self.data_path = data_path
        self._corridors = self._load_corridors()

    def _load_corridors(self) -> List[dict]:
        try:
            with open(self.data_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    def get_all_corridors(self) -> List[dict]:
        return self._corridors

    def _find_matching_corridor(
        self, origin: GeoPoint, destination: GeoPoint
    ) -> Optional[dict]:
        tolerance_km = 45.0  # Proximity threshold to match endpoint to preset corridor
        for c in self._corridors:
            c_orig = c["origin"]
            c_dest = c["destination"]
            
            # Forward match
            dist_orig = haversine_km(origin.lat, origin.lng, c_orig["lat"], c_orig["lng"])
            dist_dest = haversine_km(destination.lat, destination.lng, c_dest["lat"], c_dest["lng"])
            if dist_orig <= tolerance_km and dist_dest <= tolerance_km:
                return c
                
            # Reverse match
            dist_orig_rev = haversine_km(origin.lat, origin.lng, c_dest["lat"], c_dest["lng"])
            dist_dest_rev = haversine_km(destination.lat, destination.lng, c_orig["lat"], c_orig["lng"])
            if dist_orig_rev <= tolerance_km and dist_dest_rev <= tolerance_km:
                rev_c = dict(c)
                rev_c["polyline"] = list(reversed(c["polyline"]))
                rev_c["origin"], rev_c["destination"] = c["destination"], c["origin"]
                return rev_c
        return None

    def _interpolate_polyline(
        self, origin: GeoPoint, destination: GeoPoint, num_points: int = 12
    ) -> List[List[float]]:
        coords: List[List[float]] = []
        for i in range(num_points + 1):
            fraction = i / num_points
            lat = origin.lat + (destination.lat - origin.lat) * fraction
            lng = origin.lng + (destination.lng - origin.lng) * fraction
            
            # Add subtle natural curve to straight haversine lines
            if 0 < i < num_points:
                curve_offset = math.sin(fraction * math.pi) * 0.08
                lat += curve_offset * (0.5 - (i % 2))
                lng += curve_offset * 0.5
                
            coords.append([round(lat, 6), round(lng, 6)])
        return coords

    async def calculate_route(
        self,
        origin: GeoPoint,
        destination: GeoPoint,
        waypoints: Optional[List[GeoPoint]] = None,
        avoid_tolls: bool = False,
        avoid_highways: bool = False,
        vehicle_type: str = "car",
    ) -> RouteResult:
        # 1. Check for curated preset corridor match
        corridor = self._find_matching_corridor(origin, destination)
        if corridor:
            polyline = corridor["polyline"]
            distance_km = float(corridor["distance_km"])
            duration_hours = float(corridor["duration_hours"])
            
            # Motorcycle adjustment: speed slightly slower in hills/ghats
            if vehicle_type == "motorcycle":
                duration_hours = round(duration_hours * 1.08, 1)

            # Build segments from polyline
            segments: List[RouteSegment] = []
            for i in range(len(polyline) - 1):
                p1 = polyline[i]
                p2 = polyline[i + 1]
                seg_dist = haversine_km(p1[0], p1[1], p2[0], p2[1]) * 1.15
                seg_dur = (seg_dist / 65.0) * 60.0  # Approx 65 km/h avg
                segments.append(
                    RouteSegment(
                        segment_index=i + 1,
                        origin=GeoPoint(lat=p1[0], lng=p1[1]),
                        destination=GeoPoint(lat=p2[0], lng=p2[1]),
                        distance_km=round(seg_dist, 1),
                        duration_minutes=round(seg_dur, 1),
                        highway_code="NH",
                        is_expressway=False,
                        is_ghat_section=is_western_ghats(p1[0], p1[1]) or is_himalayan_region(p1[0], p1[1]),
                        motorcycles_allowed=True,
                    )
                )

            return RouteResult(
                provider="mock",
                origin=origin,
                destination=destination,
                total_distance_km=distance_km,
                total_duration_hours=duration_hours,
                segments=segments,
                full_polyline=polyline,
                is_simulated=True,
                summary=f"{corridor['title']} (Curated Indian Highway Preset)",
            )

        # 2. Dynamic Algorithmic Routing for arbitrary coordinates
        straight_distance = haversine_km(origin.lat, origin.lng, destination.lat, destination.lng)
        
        # Terrain curvature factor
        in_hills = is_himalayan_region(origin.lat, origin.lng) or is_himalayan_region(destination.lat, destination.lng)
        in_ghats = is_western_ghats(origin.lat, origin.lng) or is_western_ghats(destination.lat, destination.lng)
        
        if in_hills:
            tortuosity = 1.60
            avg_speed_kmph = 38.0 if vehicle_type == "car" else 32.0
        elif in_ghats:
            tortuosity = 1.45
            avg_speed_kmph = 48.0 if vehicle_type == "car" else 42.0
        else:
            tortuosity = 1.25
            avg_speed_kmph = 68.0 if vehicle_type == "car" else 58.0

        road_distance_km = round(straight_distance * tortuosity, 1)
        duration_hours = round(road_distance_km / avg_speed_kmph, 1)

        num_pts = max(8, min(30, int(road_distance_km / 35)))
        polyline = self._interpolate_polyline(origin, destination, num_points=num_pts)

        segments = []
        for i in range(len(polyline) - 1):
            p1 = polyline[i]
            p2 = polyline[i + 1]
            seg_dist = haversine_km(p1[0], p1[1], p2[0], p2[1]) * tortuosity
            seg_dur = (seg_dist / avg_speed_kmph) * 60.0
            segments.append(
                RouteSegment(
                    segment_index=i + 1,
                    origin=GeoPoint(lat=p1[0], lng=p1[1]),
                    destination=GeoPoint(lat=p2[0], lng=p2[1]),
                    distance_km=round(seg_dist, 1),
                    duration_minutes=round(seg_dur, 1),
                    highway_code="NH/SH",
                    is_expressway=False,
                    is_ghat_section=in_ghats or in_hills,
                    motorcycles_allowed=True,
                )
            )

        return RouteResult(
            provider="mock",
            origin=origin,
            destination=destination,
            total_distance_km=road_distance_km,
            total_duration_hours=duration_hours,
            segments=segments,
            full_polyline=polyline,
            is_simulated=True,
            summary="Computed via Indian Highway Terrain Engine (Simulated)",
        )

