import math
from typing import List, Tuple, Optional
from datetime import date, timedelta
from app.schemas.vehicle import VehicleProfile, VehicleCategory
from app.schemas.trip import TravelPace
from app.schemas.common import GeoPoint
from app.providers.route_mock import haversine_km


class DaySplitterEngine:
    @staticmethod
    def get_max_daily_distance_km(
        vehicle: VehicleProfile,
        pace: TravelPace,
        is_hilly: bool = False,
    ) -> float:
        # Base distances on plains
        if vehicle.category == VehicleCategory.MOTORCYCLE:
            if pace == TravelPace.CHILL:
                base = 240.0
            elif pace == TravelPace.BALANCED:
                base = 340.0
            else:  # HARDCORE
                base = 480.0
        else:  # CAR
            if pace == TravelPace.CHILL:
                base = 380.0
            elif pace == TravelPace.BALANCED:
                base = 520.0
            else:  # HARDCORE
                base = 720.0

        # In hills or ghats, reduce daily distance by 30% due to lower speeds & twisties
        if is_hilly:
            base *= 0.70

        return round(base, 1)

    @classmethod
    def calculate_days_needed(
        cls,
        total_distance_km: float,
        vehicle: VehicleProfile,
        pace: TravelPace,
        is_hilly: bool = False,
    ) -> int:
        max_daily = cls.get_max_daily_distance_km(vehicle, pace, is_hilly)
        # If within 15% margin of 1 day, don't force a split unless chill pace
        if total_distance_km <= max_daily * 1.15 and pace != TravelPace.CHILL:
            return 1
        return max(1, math.ceil(total_distance_km / max_daily))

    @classmethod
    def split_polyline_by_days(
        cls,
        polyline: List[List[float]],
        total_days: int,
    ) -> List[List[List[float]]]:
        if total_days <= 1 or len(polyline) < total_days:
            return [polyline]

        points_per_day = len(polyline) // total_days
        day_polylines = []
        for d in range(total_days):
            start_idx = d * points_per_day
            # Overlap the last point with next day's start point for visual continuity
            end_idx = (d + 1) * points_per_day + 1 if d < total_days - 1 else len(polyline)
            day_polylines.append(polyline[start_idx:end_idx])

        return day_polylines

    @classmethod
    def determine_staging_stops(
        cls,
        polyline: List[List[float]],
        total_days: int,
        preset_staging: Optional[List[dict]] = None,
    ) -> List[GeoPoint]:
        if total_days <= 1:
            return []

        stops: List[GeoPoint] = []
        
        # If preset corridor staging stops exist, pick the best match
        if preset_staging and len(preset_staging) >= (total_days - 1):
            for i in range(total_days - 1):
                st = preset_staging[i]
                stops.append(GeoPoint(lat=st["lat"], lng=st["lng"], name=st["name"]))
            return stops

        # Otherwise interpolate staging points along polyline
        fraction_step = 1.0 / total_days
        for d in range(1, total_days):
            target_idx = int((d * fraction_step) * (len(polyline) - 1))
            pt = polyline[target_idx]
            stops.append(
                GeoPoint(
                    lat=pt[0],
                    lng=pt[1],
                    name=f"Overnight Staging Halt {d}",
                )
            )

        return stops

