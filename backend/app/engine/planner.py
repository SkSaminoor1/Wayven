import uuid
from typing import Optional
from datetime import date, timedelta

from app.schemas.trip import (
    TripPlanRequest,
    TripPlanResponse,
    ItineraryDay,
    TravelPace,
)
from app.schemas.vehicle import VehicleCategory
from app.providers.base import IRouteProvider, IHotelProvider
from app.providers.route_mock import is_himalayan_region, is_western_ghats
from app.engine.vehicle_rules import VehicleRulesEngine
from app.engine.day_splitter import DaySplitterEngine
from app.engine.pitstop_scheduler import PitstopScheduler
from app.engine.cost_estimator import CostEstimator
from app.engine.checklist import ChecklistGenerator


class TripPlanner:
    def __init__(
        self,
        route_provider: IRouteProvider,
        hotel_provider: IHotelProvider,
    ):
        self.route_provider = route_provider
        self.hotel_provider = hotel_provider
        self.vehicle_rules = VehicleRulesEngine()

    async def plan_trip(self, request: TripPlanRequest) -> TripPlanResponse:
        origin = request.origin
        destination = request.destination
        vehicle = request.vehicle
        prefs = request.preferences
        start_date = request.start_date or date.today()

        # 1. Fetch Route
        route_res = await self.route_provider.calculate_route(
            origin=origin,
            destination=destination,
            avoid_tolls=prefs.avoid_tolls,
            avoid_highways=prefs.avoid_highways,
            vehicle_type=vehicle.category.value,
        )

        # 2. Evaluate Terrain
        is_hilly = (
            is_himalayan_region(origin.lat, origin.lng)
            or is_himalayan_region(destination.lat, destination.lng)
            or is_western_ghats(origin.lat, origin.lng)
            or is_western_ghats(destination.lat, destination.lng)
        )

        # 3. Vehicle & Expressway Rules Advisories
        vehicle_advisories = self.vehicle_rules.evaluate_vehicle_route_compatibility(
            vehicle=vehicle,
            origin=origin,
            destination=destination,
        )

        # 4. Check for preset corridor metadata if available
        preset_corridor = None
        if hasattr(self.route_provider, "_find_matching_corridor"):
            preset_corridor = self.route_provider._find_matching_corridor(origin, destination)

        # 5. Determine Number of Days
        if preset_corridor:
            if vehicle.category == VehicleCategory.MOTORCYCLE:
                default_days = preset_corridor.get("recommended_days_bike", 2)
            else:
                default_days = preset_corridor.get("recommended_days_car", 1)

            # If user selected CHILL pace, ensure at least bike recommendation
            if prefs.pace == TravelPace.CHILL and default_days == 1 and route_res.total_distance_km > 250:
                total_days = 2
            elif prefs.pace == TravelPace.HARDCORE and default_days > 1 and route_res.total_distance_km < 600:
                total_days = 1
            else:
                total_days = default_days
        else:
            total_days = DaySplitterEngine.calculate_days_needed(
                total_distance_km=route_res.total_distance_km,
                vehicle=vehicle,
                pace=prefs.pace,
                is_hilly=is_hilly,
            )

        # 6. Split Polyline and Determine Staging Stops
        day_polylines = DaySplitterEngine.split_polyline_by_days(
            polyline=route_res.full_polyline,
            total_days=total_days,
        )

        preset_staging = preset_corridor.get("staging_stops") if preset_corridor else None
        staging_points = DaySplitterEngine.determine_staging_stops(
            polyline=route_res.full_polyline,
            total_days=total_days,
            preset_staging=preset_staging,
        )

        # 7. Build Itinerary Days
        itinerary_days: list[ItineraryDay] = []
        staging_hotels = []
        accumulated_km = 0.0
        dist_per_day = round(route_res.total_distance_km / total_days, 1)
        dur_per_day = round(route_res.total_duration_hours / total_days, 1)

        for d in range(total_days):
            day_num = d + 1
            curr_date = start_date + timedelta(days=d)
            start_name = origin.name or "Origin" if d == 0 else staging_points[d - 1].name
            end_name = destination.name or "Destination" if d == total_days - 1 else staging_points[d].name

            day_poly = day_polylines[d] if d < len(day_polylines) else route_res.full_polyline

            # Pit-stops for this day
            preset_pitstops = preset_corridor.get("pit_stops") if preset_corridor else None
            pit_stops = PitstopScheduler.schedule_day_pitstops(
                day_number=day_num,
                day_distance_km=dist_per_day,
                start_km=accumulated_km,
                day_polyline=day_poly,
                vehicle=vehicle,
                preset_pitstops=preset_pitstops,
            )

            # Staging Stay (if not last day)
            overnight_hotel = None
            if d < total_days - 1:
                staging_loc = staging_points[d]
                hotels = await self.hotel_provider.search_transit_hotels(
                    location=staging_loc,
                    vehicle_type=vehicle.category.value,
                )
                overnight_hotel = hotels[0] if hotels else None
                staging_hotels.append(overnight_hotel)

            itinerary_days.append(
                ItineraryDay(
                    day_number=day_num,
                    date=curr_date.isoformat(),
                    start_city=start_name,
                    end_city=end_name,
                    distance_km=dist_per_day,
                    duration_hours=dur_per_day,
                    polyline=day_poly,
                    pit_stops=pit_stops,
                    overnight_stay=overnight_hotel,
                    advisories=[],
                    summary=f"Day {day_num}: {start_name} to {end_name} ({dist_per_day} km, ~{dur_per_day} hrs)",
                )
            )
            accumulated_km += dist_per_day

        # 8. Calculate Cost Breakdown
        cost_breakdown = CostEstimator.calculate_trip_cost(
            total_distance_km=route_res.total_distance_km,
            total_days=total_days,
            vehicle=vehicle,
            staging_hotels=staging_hotels,
            avoid_tolls=prefs.avoid_tolls,
        )

        # 9. Generate Packing & Safety Checklist
        packing_checklist = ChecklistGenerator.generate(
            vehicle=vehicle,
            is_hilly=is_hilly,
        )

        # 10. Title
        orig_title = (origin.name or "Origin").split(",")[0].strip()
        dest_title = (destination.name or "Destination").split(",")[0].strip()
        veh_label = "Motorcycle" if vehicle.category == VehicleCategory.MOTORCYCLE else "Car"
        trip_title = f"{orig_title} to {dest_title} {veh_label} Road Trip"

        return TripPlanResponse(
            trip_id=str(uuid.uuid4()),
            title=trip_title,
            is_simulated_data=True,
            route_provider=route_res.provider,
            origin=origin,
            destination=destination,
            total_distance_km=route_res.total_distance_km,
            total_duration_hours=route_res.total_duration_hours,
            total_days=total_days,
            vehicle_profile=vehicle,
            preferences=prefs,
            vehicle_advisories=vehicle_advisories,
            days=itinerary_days,
            cost_breakdown=cost_breakdown,
            packing_checklist=packing_checklist,
            full_route_polyline=route_res.full_polyline,
        )

