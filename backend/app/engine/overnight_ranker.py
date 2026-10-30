import math
from typing import List, Tuple, Optional
from app.schemas.common import GeoPoint
from app.schemas.trip import CandidateOvernightStop
from app.schemas.hotel import HotelStay
from app.schemas.vehicle import VehicleProfile, VehicleCategory
from app.providers.hotel_mock import MockHotelProvider
from app.providers.route_mock import haversine_km

# Transit Corridor Hubs Catalog across Indian Highway Networks
MAJOR_INDIAN_TRANSIT_HUBS = [
    # West / Central Corridor (NH-48, NH-66, NH-53)
    {"name": "Chiplun", "lat": 17.5323, "lng": 73.5177, "type": "river_transit", "has_gated_stays": True, "has_fuel_hub": True},
    {"name": "Ratnagiri", "lat": 16.9902, "lng": 73.3120, "type": "coastal_transit", "has_gated_stays": True, "has_fuel_hub": True},
    {"name": "Kolhapur", "lat": 16.7050, "lng": 74.2433, "type": "nh48_major_hub", "has_gated_stays": True, "has_fuel_hub": True},
    {"name": "Belagavi", "lat": 15.8497, "lng": 74.4977, "type": "nh48_major_hub", "has_gated_stays": True, "has_fuel_hub": True},
    {"name": "Pune", "lat": 18.5204, "lng": 73.8567, "type": "metro_hub", "has_gated_stays": True, "has_fuel_hub": True},
    {"name": "Satara", "lat": 17.6805, "lng": 73.9925, "type": "nh48_transit", "has_gated_stays": True, "has_fuel_hub": True},
    {"name": "Khed", "lat": 17.7201, "lng": 73.3912, "type": "nh66_transit", "has_gated_stays": True, "has_fuel_hub": True},
    {"name": "Kankavli", "lat": 16.2680, "lng": 73.7118, "type": "nh66_transit", "has_gated_stays": True, "has_fuel_hub": True},
    
    # North / Himalayan Corridor (NH-44, NH-21, NH-5)
    {"name": "Chandigarh / Zirakpur", "lat": 30.6425, "lng": 76.8173, "type": "foothills_gateway", "has_gated_stays": True, "has_fuel_hub": True},
    {"name": "Bilaspur (HP)", "lat": 31.3414, "lng": 76.7583, "type": "hill_transit", "has_gated_stays": True, "has_fuel_hub": True},
    {"name": "Mandi", "lat": 31.7087, "lng": 76.9320, "type": "valley_transit", "has_gated_stays": True, "has_fuel_hub": True},
    {"name": "Kullu", "lat": 31.9566, "lng": 77.1095, "type": "valley_transit", "has_gated_stays": True, "has_fuel_hub": True},
    {"name": "Karnal", "lat": 29.6857, "lng": 76.9905, "type": "gt_road_hub", "has_gated_stays": True, "has_fuel_hub": True},
    {"name": "Kurukshetra", "lat": 29.9695, "lng": 76.8783, "type": "gt_road_hub", "has_gated_stays": True, "has_fuel_hub": True},
    {"name": "Ambala", "lat": 30.3782, "lng": 76.7767, "type": "rail_road_junction", "has_gated_stays": True, "has_fuel_hub": True},
    
    # South Corridor (NH-44, NH-275, NH-766, NH-181, NH-48)
    {"name": "Mysuru", "lat": 12.2958, "lng": 76.6394, "type": "royal_hub", "has_gated_stays": True, "has_fuel_hub": True},
    {"name": "Gundlupet", "lat": 11.8080, "lng": 76.6917, "type": "pre_forest_curfew_halt", "has_gated_stays": True, "has_fuel_hub": True},
    {"name": "Salem", "lat": 11.6643, "lng": 78.1460, "type": "nh44_junction", "has_gated_stays": True, "has_fuel_hub": True},
    {"name": "Tumakuru", "lat": 13.3392, "lng": 77.1017, "type": "nh48_transit", "has_gated_stays": True, "has_fuel_hub": True},
    {"name": "Chitradurga", "lat": 14.2251, "lng": 76.3980, "type": "nh48_fort_transit", "has_gated_stays": True, "has_fuel_hub": True},
    {"name": "Davanagere", "lat": 14.4644, "lng": 75.9218, "type": "nh48_transit", "has_gated_stays": True, "has_fuel_hub": True},
    {"name": "Hubballi / Dharwad", "lat": 15.3647, "lng": 75.1240, "type": "nh48_major_hub", "has_gated_stays": True, "has_fuel_hub": True},
    
    # North-West / Golden Triangle (NH-48, NH-19, NH-21)
    {"name": "Neemrana", "lat": 27.9888, "lng": 76.3883, "type": "heritage_highway_transit", "has_gated_stays": True, "has_fuel_hub": True},
    {"name": "Behror", "lat": 27.8860, "lng": 76.2820, "type": "nh48_dhaba_hub", "has_gated_stays": True, "has_fuel_hub": True},
    {"name": "Shahpura", "lat": 27.3890, "lng": 75.9610, "type": "nh48_transit", "has_gated_stays": True, "has_fuel_hub": True},
    {"name": "Agra", "lat": 27.1767, "lng": 78.0081, "type": "golden_triangle_hub", "has_gated_stays": True, "has_fuel_hub": True},
    {"name": "Mathura", "lat": 27.4924, "lng": 77.6737, "type": "yamuna_transit", "has_gated_stays": True, "has_fuel_hub": True},
]


class OvernightStopRanker:
    def __init__(self, hotel_provider: Optional[MockHotelProvider] = None):
        self.hotel_provider = hotel_provider or MockHotelProvider()

    async def find_and_rank_candidates(
        self,
        current_location: GeoPoint,
        destination: GeoPoint,
        polyline: List[List[float]],
        target_distance_km: float,
        preferred_daily_distance_km: float,
        max_driving_duration_hours: float,
        hotel_budget_inr: float,
        vehicle: VehicleProfile,
        is_hilly: bool = False,
    ) -> List[CandidateOvernightStop]:
        """
        Identifies and ranks candidate overnight transit towns along the active corridor.
        Multi-criteria scoring: Driving Feasibility (40%), Affordability (25%),
        Infrastructure/Parking (20%), and Detour (15%).
        """
        avg_speed = 38.0 if is_hilly else (58.0 if vehicle.category == VehicleCategory.MOTORCYCLE else 65.0)
        candidates: List[CandidateOvernightStop] = []

        # 1. Search Corridor Hubs
        for hub in MAJOR_INDIAN_TRANSIT_HUBS:
            hub_loc = GeoPoint(lat=hub["lat"], lng=hub["lng"], name=hub["name"])
            dist_from_curr = haversine_km(current_location.lat, current_location.lng, hub["lat"], hub["lng"])
            dist_to_dest = haversine_km(hub["lat"], hub["lng"], destination.lat, destination.lng)
            direct_dist = haversine_km(current_location.lat, current_location.lng, destination.lat, destination.lng)

            # Check if this hub is along the forward path (detour within 45 km)
            detour_km = max(0.0, round((dist_from_curr + dist_to_dest) - direct_dist, 1))

            # Must make progress towards destination and be within 45km corridor
            if detour_km <= 45.0 and dist_to_dest < direct_dist:
                # Approximate driving time
                road_dist = round(dist_from_curr * (1.40 if is_hilly else 1.22), 1)
                driving_time_hours = round(road_dist / avg_speed, 1)

                # Evaluate Scores
                # A. Feasibility Score
                dist_delta = abs(road_dist - target_distance_km)
                feasibility_score = max(0.0, 100.0 - (dist_delta / max(1.0, preferred_daily_distance_km)) * 100.0)
                if driving_time_hours > max_driving_duration_hours:
                    # Harsh penalty for exceeding max driving duration
                    over_hours = driving_time_hours - max_driving_duration_hours
                    feasibility_score = max(5.0, feasibility_score - (over_hours * 35.0))

                # B. Detour Score: distance from the overall travel polyline / corridor
                # Detour penalty is scaled so that on-corridor highway transit hubs are favored
                detour_score = max(0.0, 100.0 - (detour_km * 1.5))

                # C. Affordability Score: evaluate against the best fitting stay within or closest to budget
                stays = await self.hotel_provider.search_transit_hotels(hub_loc, radius_km=40.0, vehicle_type=vehicle.category.value)
                best_stay = None
                if stays:
                    within_budget = [s for s in stays if s.estimated_price_inr <= hotel_budget_inr]
                    if within_budget:
                        # pick best rated within budget
                        best_stay = max(within_budget, key=lambda s: s.rating)
                    else:
                        # pick the least expensive over budget
                        best_stay = min(stays, key=lambda s: s.estimated_price_inr)

                if best_stay:
                    if best_stay.estimated_price_inr <= hotel_budget_inr:
                        affordability_score = 95.0
                    else:
                        price_diff = best_stay.estimated_price_inr - hotel_budget_inr
                        affordability_score = max(10.0, 95.0 - (price_diff / hotel_budget_inr) * 100.0)
                else:
                    affordability_score = 70.0

                # D. Location & Infrastructure Score
                location_score = 80.0
                if hub.get("has_gated_stays"):
                    location_score += 10.0
                if hub.get("has_fuel_hub"):
                    location_score += 10.0
                if vehicle.category == VehicleCategory.MOTORCYCLE and best_stay and best_stay.is_bike_friendly:
                    location_score += 5.0
                location_score = min(100.0, location_score)

                # Composite Weighted Score
                composite_score = round(
                    0.40 * feasibility_score +
                    0.25 * affordability_score +
                    0.20 * location_score +
                    0.15 * detour_score,
                    1
                )

                reason = (
                    f"Optimal distance alignment ({road_dist} km, ~{driving_time_hours} hrs). "
                    f"Verified transit stays with secure parking within ₹{hotel_budget_inr:,.0f} budget."
                )
                if driving_time_hours > max_driving_duration_hours:
                    reason = f"Exceeds max daily drive limit of {max_driving_duration_hours}h by {round(driving_time_hours - max_driving_duration_hours, 1)}h."

                candidates.append(
                    CandidateOvernightStop(
                        name=hub["name"],
                        location=hub_loc,
                        distance_from_start_km=road_dist,
                        driving_time_hours=driving_time_hours,
                        detour_km=detour_km,
                        overall_score=composite_score,
                        feasibility_score=round(feasibility_score, 1),
                        detour_score=round(detour_score, 1),
                        affordability_score=round(affordability_score, 1),
                        location_score=round(location_score, 1),
                        recommended_hotel=best_stay,
                        selection_reason=reason,
                    )
                )

        # 2. If no preset hubs matched, synthesize candidate points along the polyline
        if not candidates:
            # Interpolate a stop directly on the polyline at target distance
            target_fraction = min(0.90, max(0.15, target_distance_km / max(1.0, haversine_km(current_location.lat, current_location.lng, destination.lat, destination.lng) * 1.25)))
            poly_idx = int(target_fraction * (len(polyline) - 1))
            pt = polyline[poly_idx]
            synth_loc = GeoPoint(lat=pt[0], lng=pt[1], name=f"Highway Transit Junction ({pt[0]:.2f}N, {pt[1]:.2f}E)")
            road_dist = target_distance_km
            driving_time_hours = round(road_dist / avg_speed, 1)

            synth_stay = (await self.hotel_provider.search_transit_hotels(synth_loc, radius_km=50.0, vehicle_type=vehicle.category.value))[0]

            candidates.append(
                CandidateOvernightStop(
                    name=synth_loc.name,
                    location=synth_loc,
                    distance_from_start_km=road_dist,
                    driving_time_hours=driving_time_hours,
                    detour_km=0.0,
                    overall_score=85.0,
                    feasibility_score=85.0,
                    detour_score=100.0,
                    affordability_score=85.0,
                    location_score=80.0,
                    recommended_hotel=synth_stay,
                    selection_reason="Corridor staging halt selected along direct highway line.",
                )
            )

        # 3. Sort candidates by overall score descending
        candidates.sort(key=lambda c: c.overall_score, reverse=True)
        for i, c in enumerate(candidates):
            c.overall_rank = i + 1

        return candidates

