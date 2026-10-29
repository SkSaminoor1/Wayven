import uuid
import math
from typing import Optional, List
from datetime import date, timedelta
from fastapi import HTTPException, status

from app.schemas.trip import (
    TripPlanRequest,
    TripPlanResponse,
    TripPreviewRequest,
    TripPreviewResponse,
    ItineraryDay,
    TravelPace,
)
from app.schemas.vehicle import VehicleProfile, VehicleCategory, VehicleSubtype
from app.schemas.common import GeoPoint
from app.providers.base import IRouteProvider, IHotelProvider
from app.providers.route_mock import is_himalayan_region, is_western_ghats, haversine_km
from app.engine.vehicle_rules import VehicleRulesEngine
from app.engine.day_splitter import DaySplitterEngine
from app.engine.pitstop_scheduler import PitstopScheduler
from app.engine.cost_estimator import CostEstimator
from app.engine.checklist import ChecklistGenerator
from app.engine.overnight_ranker import OvernightStopRanker


class InfeasibleConstraintException(HTTPException):
    def __init__(self, detail: str, diagnostics: Optional[dict] = None):
        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                "error": "INFEASIBLE_TRIP_CONSTRAINTS",
                "message": detail,
                "diagnostics": diagnostics or {},
            },
        )


class TripPlanner:
    def __init__(
        self,
        route_provider: IRouteProvider,
        hotel_provider: IHotelProvider,
    ):
        self.route_provider = route_provider
        self.hotel_provider = hotel_provider
        self.vehicle_rules = VehicleRulesEngine()
        self.ranker = OvernightStopRanker(hotel_provider=hotel_provider)

    def validate_endpoints(self, origin: GeoPoint, destination: GeoPoint):
        """Validates that coordinates are valid and within India's territorial boundaries."""
        if not origin.is_within_india():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Origin coordinates ({origin.lat}, {origin.lng}) are outside the Indian subcontinent boundaries.",
            )
        if not destination.is_within_india():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Destination coordinates ({destination.lat}, {destination.lng}) are outside the Indian subcontinent boundaries.",
            )
        straight_dist = haversine_km(origin.lat, origin.lng, destination.lat, destination.lng)
        if straight_dist < 5.0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Origin and destination are too close ({straight_dist} km). Minimum trip distance is 5 km.",
            )

    async def preview_trip(self, request: TripPreviewRequest) -> TripPreviewResponse:
        """
        Calculates trip preview with strict feasibility checks, candidate stop ranking,
        and zero external paid API calls.
        """
        self.validate_endpoints(request.origin, request.destination)

        # Vehicle Profile
        if request.vehicle_subtype:
            vehicle = VehicleProfile.default_for(request.vehicle_type, request.vehicle_subtype)
        else:
            vehicle = VehicleProfile.default_for(request.vehicle_type)

        dep_date = request.departure_date or date.today()

        # 1. Fetch Route
        route_res = await self.route_provider.calculate_route(
            origin=request.origin,
            destination=request.destination,
            avoid_tolls=request.avoid_tolls,
            avoid_highways=request.avoid_highways,
            vehicle_type=vehicle.category.value,
        )

        total_dist_km = route_res.total_distance_km
        total_dur_hours = route_res.total_duration_hours

        # 2. Check Feasibility Constraints
        pref_daily_km = request.preferred_daily_distance
        max_drive_hours = request.max_driving_duration

        is_hilly = (
            is_himalayan_region(request.origin.lat, request.origin.lng)
            or is_himalayan_region(request.destination.lat, request.destination.lng)
            or is_western_ghats(request.origin.lat, request.origin.lng)
            or is_western_ghats(request.destination.lat, request.destination.lng)
        )

        avg_speed = 35.0 if is_hilly else (55.0 if vehicle.category == VehicleCategory.MOTORCYCLE else 65.0)

        # Rule: If max_driving_duration is too low to reach any transit town
        if max_drive_hours is not None:
            max_reachable_km_per_day = max_drive_hours * avg_speed
            if max_reachable_km_per_day < 85.0 and total_dist_km > 180.0:
                raise InfeasibleConstraintException(
                    detail=f"Maximum driving duration of {max_drive_hours}h per day is insufficient. "
                           f"At highway speeds ({avg_speed} km/h in this terrain), you can only cover ~{round(max_reachable_km_per_day)} km/day, "
                           f"which cannot connect viable highway transit hubs. Minimum feasible driving duration is 2.5 hours.",
                    diagnostics={
                        "max_driving_duration_hours": max_drive_hours,
                        "average_corridor_speed_kmph": avg_speed,
                        "max_daily_coverage_km": round(max_reachable_km_per_day, 1),
                        "total_trip_distance_km": total_dist_km,
                        "minimum_recommended_hours": 2.5,
                    }
                )

        if pref_daily_km is not None:
            if pref_daily_km < 50.0 and total_dist_km > 200.0:
                raise InfeasibleConstraintException(
                    detail=f"Preferred daily distance of {pref_daily_km} km is too low for an intercity highway trip of {total_dist_km} km. "
                           f"This would require {math.ceil(total_dist_km / pref_daily_km)} days with halts in unserviced rural bypasses. "
                           f"Minimum recommended daily distance is 80 km.",
                    diagnostics={
                        "preferred_daily_distance_km": pref_daily_km,
                        "total_trip_distance_km": total_dist_km,
                        "minimum_recommended_distance_km": 80.0,
                    }
                )

        # 3. Determine Number of Days
        if pref_daily_km is not None:
            total_days = max(1, math.ceil(total_dist_km / pref_daily_km))
        elif max_drive_hours is not None:
            max_daily_km = max_drive_hours * avg_speed
            total_days = max(1, math.ceil(total_dist_km / max_daily_km))
        else:
            total_days = DaySplitterEngine.calculate_days_needed(
                total_distance_km=total_dist_km,
                vehicle=vehicle,
                pace=TravelPace.BALANCED,
                is_hilly=is_hilly,
            )

        # 4. Check if 1-day trip (short trip)
        if total_days == 1 or total_dist_km <= 220.0:
            total_days = 1
            day1_pitstops = PitstopScheduler.schedule_day_pitstops(
                day_number=1,
                day_distance_km=total_dist_km,
                start_km=0.0,
                day_polyline=route_res.full_polyline,
                vehicle=vehicle,
            )

            day1 = ItineraryDay(
                day_number=1,
                date=dep_date.isoformat(),
                start_city=request.origin.name or "Origin",
                end_city=request.destination.name or "Destination",
                distance_km=total_dist_km,
                duration_hours=total_dur_hours,
                polyline=route_res.full_polyline,
                pit_stops=day1_pitstops,
                overnight_stay=None,
                candidate_stops_evaluated=[],
                advisories=[],
                summary=f"Single-Day Direct Transit: {request.origin.name} to {request.destination.name} ({total_dist_km} km, ~{total_dur_hours} hrs)",
            )
            daily_segments = [day1]
            staging_hotels = []
        else:
            # Multi-day trip with Candidate Staging Stop Evaluation
            daily_segments = []
            staging_hotels = []
            target_segment_dist = round(total_dist_km / total_days, 1)
            day_polylines = DaySplitterEngine.split_polyline_by_days(route_res.full_polyline, total_days)

            current_loc = request.origin
            curr_date = dep_date

            for d in range(total_days):
                day_num = d + 1
                is_last_day = (d == total_days - 1)
                day_poly = day_polylines[d] if d < len(day_polylines) else route_res.full_polyline

                if is_last_day:
                    end_city_name = request.destination.name or "Destination"
                    overnight_hotel = None
                    candidate_stops = []
                    prior_dist = sum(s.distance_km for s in daily_segments)
                    seg_dist = max(20.0, round(total_dist_km - prior_dist, 1))
                    seg_dur = round(seg_dist / avg_speed, 1)
                else:
                    # Evaluate and rank candidate overnight stops
                    candidate_stops = await self.ranker.find_and_rank_candidates(
                        current_location=current_loc,
                        destination=request.destination,
                        polyline=route_res.full_polyline,
                        target_distance_km=target_segment_dist,
                        preferred_daily_distance_km=pref_daily_km or target_segment_dist,
                        max_driving_duration_hours=max_drive_hours or 10.0,
                        hotel_budget_inr=request.hotel_budget or 3500.0,
                        vehicle=vehicle,
                        is_hilly=is_hilly,
                    )

                    chosen_stop = candidate_stops[0]
                    end_city_name = chosen_stop.name

                    # Retrieve all available hotel options across budget tiers for this stopover town
                    available_options = await self.hotel_provider.search_transit_hotels(
                        location=chosen_stop.location,
                        radius_km=45.0,
                        vehicle_type=vehicle.category.value,
                        travelers=request.travelers,
                    )
                    overnight_hotel = chosen_stop.recommended_hotel or (available_options[0] if available_options else None)
                    staging_hotels.append(overnight_hotel)
                    seg_dist = chosen_stop.distance_from_start_km
                    seg_dur = chosen_stop.driving_time_hours

                    # Update current location for next leg
                    current_loc = chosen_stop.location

                day_pitstops = PitstopScheduler.schedule_day_pitstops(
                    day_number=day_num,
                    day_distance_km=seg_dist,
                    start_km=target_segment_dist * d,
                    day_polyline=day_poly,
                    vehicle=vehicle,
                )

                daily_segments.append(
                    ItineraryDay(
                        day_number=day_num,
                        date=curr_date.isoformat(),
                        start_city=request.origin.name if d == 0 else daily_segments[d - 1].end_city,
                        end_city=end_city_name,
                        distance_km=seg_dist,
                        duration_hours=seg_dur,
                        polyline=day_poly,
                        pit_stops=day_pitstops,
                        overnight_stay=overnight_hotel,
                        available_hotel_options=available_options if not is_last_day else [],
                        candidate_stops_evaluated=candidate_stops[:4],
                        advisories=[],
                        summary=f"Day {day_num}: {request.origin.name if d == 0 else daily_segments[d - 1].end_city} to {end_city_name} ({seg_dist} km, ~{seg_dur} hrs)",
                    )
                )
                curr_date += timedelta(days=1)

        # 5. Vehicle Advisories
        vehicle_advisories = self.vehicle_rules.evaluate_vehicle_route_compatibility(
            vehicle=vehicle,
            origin=request.origin,
            destination=request.destination,
        )

        # 6. Cost Calculation
        cost_breakdown = CostEstimator.calculate_trip_cost(
            total_distance_km=total_dist_km,
            total_days=total_days,
            vehicle=vehicle,
            staging_hotels=staging_hotels,
            travelers=request.travelers,
            include_tolls=not request.avoid_tolls,
        )

        # 7. Packing Checklist
        packing_checklist = ChecklistGenerator.generate(vehicle=vehicle, is_hilly=is_hilly)

        title = f"{request.origin.name or 'Origin'} to {request.destination.name or 'Destination'} ({'Motorcycle' if vehicle.category == VehicleCategory.MOTORCYCLE else 'Car'}) Road Trip"

        return TripPreviewResponse(
            title=title,
            is_simulated_data=True,
            route_provider=route_res.provider,
            origin=request.origin,
            destination=request.destination,
            departure_date=dep_date.isoformat(),
            total_distance_km=total_dist_km,
            total_duration_hours=total_dur_hours,
            total_days=total_days,
            vehicle_profile=vehicle,
            constraints={
                "preferred_daily_distance_km": pref_daily_km,
                "max_driving_duration_hours": max_drive_hours,
                "hotel_budget_inr": request.hotel_budget,
                "travelers": request.travelers,
                "terrain": "Hilly / Ghats" if is_hilly else "Plains / NH Expressway",
            },
            vehicle_advisories=vehicle_advisories,
            daily_segments=daily_segments,
            cost_breakdown=cost_breakdown,
            packing_checklist=packing_checklist,
            full_route_polyline=route_res.full_polyline,
            diagnostics={
                "status": "FEASIBLE",
                "corridor_type": "Curated Indian Highway Preset" if hasattr(self.route_provider, "_find_matching_corridor") and self.route_provider._find_matching_corridor(request.origin, request.destination) else "Algorithmic Curvature Terrain Route",
                "days_calculated": total_days,
                "candidate_stops_ranked": sum(len(d.candidate_stops_evaluated) for d in daily_segments),
            },
        )

    async def plan_trip(self, request: TripPlanRequest) -> TripPlanResponse:
        """Original plan_trip implementation delegates to the unified engine."""
        self.validate_endpoints(request.origin, request.destination)

        preview_req = TripPreviewRequest(
            origin=request.origin,
            destination=request.destination,
            departure_date=request.start_date,
            vehicle_type=request.vehicle.category,
            vehicle_subtype=request.vehicle.subtype,
            preferred_daily_distance=request.preferences.preferred_daily_distance,
            max_driving_duration=request.preferences.max_driving_duration,
            hotel_budget=request.preferences.hotel_budget,
            travelers=request.preferences.travelers,
            avoid_tolls=request.preferences.avoid_tolls,
            avoid_highways=request.preferences.avoid_highways,
            prefer_scenic=request.preferences.prefer_scenic,
        )

        preview = await self.preview_trip(preview_req)

        return TripPlanResponse(
            trip_id=str(uuid.uuid4()),
            title=preview.title,
            is_simulated_data=preview.is_simulated_data,
            route_provider=preview.route_provider,
            origin=preview.origin,
            destination=preview.destination,
            total_distance_km=preview.total_distance_km,
            total_duration_hours=preview.total_duration_hours,
            total_days=preview.total_days,
            vehicle_profile=preview.vehicle_profile,
            preferences=request.preferences,
            vehicle_advisories=preview.vehicle_advisories,
            days=preview.daily_segments,
            cost_breakdown=preview.cost_breakdown,
            packing_checklist=preview.packing_checklist,
            full_route_polyline=preview.full_route_polyline,
        )
