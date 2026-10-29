from typing import List, Optional
from app.schemas.vehicle import VehicleProfile, VehicleCategory
from app.schemas.trip import WaypointStop, StopType
from app.schemas.common import GeoPoint


class PitstopScheduler:
    @staticmethod
    def schedule_day_pitstops(
        day_number: int,
        day_distance_km: float,
        start_km: float,
        day_polyline: List[List[float]],
        vehicle: VehicleProfile,
        preset_pitstops: Optional[List[dict]] = None,
    ) -> List[WaypointStop]:
        stops: List[WaypointStop] = []
        
        # 1. Match any preset corridor pit-stops that fall in this day's distance window
        if preset_pitstops:
            order = 1
            for p in preset_pitstops:
                km = float(p.get("after_km", 0.0))
                if start_km <= km <= (start_km + day_distance_km):
                    stop_type = StopType(p.get("type", "food_chai"))
                    stops.append(
                        WaypointStop(
                            stop_order=order,
                            stop_type=stop_type,
                            name=p["name"],
                            lat=p.get("lat", day_polyline[0][0]),
                            lng=p.get("lng", day_polyline[0][1]),
                            stop_after_km=round(km - start_km, 1),
                            recommended_duration_min=30 if stop_type == StopType.FOOD_CHAI else 15,
                            note=p.get("note"),
                        )
                    )
                    order += 1
            if stops:
                return stops

        # 2. Dynamic Rule-Based Pitstop generation
        is_bike = vehicle.category == VehicleCategory.MOTORCYCLE
        fuel_interval = 200.0 if is_bike else 380.0
        rest_interval = 100.0 if is_bike else 180.0

        num_points = len(day_polyline)
        order = 1
        current_km = 0.0

        # Chai / Stretch stops
        current_km = rest_interval
        while current_km < day_distance_km - 40.0:
            fraction = min(1.0, current_km / day_distance_km)
            idx = int(fraction * (num_points - 1))
            pt = day_polyline[idx]
            
            stops.append(
                WaypointStop(
                    stop_order=order,
                    stop_type=StopType.FOOD_CHAI,
                    name=f"Highway Dhaba & Chai Oasis (km {int(current_km)})",
                    lat=pt[0],
                    lng=pt[1],
                    stop_after_km=round(current_km, 1),
                    recommended_duration_min=25 if is_bike else 20,
                    note="Recommended hydration & stretch break. Look for busy dhabas with filtered water."
                )
            )
            order += 1
            current_km += rest_interval

        # Fuel stops
        current_km = fuel_interval
        while current_km < day_distance_km - 50.0:
            fraction = min(1.0, current_km / day_distance_km)
            idx = int(fraction * (num_points - 1))
            pt = day_polyline[idx]
            
            stops.append(
                WaypointStop(
                    stop_order=order,
                    stop_type=StopType.FUEL,
                    name=f"COCO Company-Owned Fuel Outlet (km {int(current_km)})",
                    lat=pt[0],
                    lng=pt[1],
                    stop_after_km=round(current_km, 1),
                    recommended_duration_min=15,
                    note="Prefer Company-Owned Company-Operated (COCO) pumps for genuine fuel quality & clean washrooms."
                )
            )
            order += 1
            current_km += fuel_interval

        # Sort stops by km
        stops.sort(key=lambda s: s.stop_after_km)
        for i, s in enumerate(stops):
            s.stop_order = i + 1

        return stops

