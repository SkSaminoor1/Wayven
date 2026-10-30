import uuid
import copy
from typing import List
from app.schemas.trip import (
    TripPlanRequest,
    TripPlanResponse,
    TripPackage,
    TripPackagesResponse,
    PackageTier,
    TravelPace,
    ItineraryDay,
)
from app.schemas.hotel import HotelTier
from app.engine.planner import TripPlanner
from app.engine.cost_estimator import CostEstimator


class PackageGenerator:
    """
    Generates up to five differentiated, realistic road-trip packages
    respecting actual submitted trip constraints and genuine alternatives.
    """

    def __init__(self, planner: TripPlanner):
        self.planner = planner

    async def generate_packages(self, base_request: TripPlanRequest) -> TripPackagesResponse:
        packages: List[TripPackage] = []
        user_budget = base_request.preferences.hotel_budget or 3500.0
        user_travelers = base_request.preferences.travelers or 1
        rooms_needed = CostEstimator.calculate_trip_cost(
            total_distance_km=100.0,
            total_days=1,
            vehicle=base_request.vehicle,
            staging_hotels=[],
            travelers=user_travelers,
        ).rooms_count

        # 1. Base Plan (Balanced or submitted pace)
        try:
            base_plan = await self.planner.plan_trip(base_request)
        except Exception as e:
            raise e

        # --- Package 1: Budget Trip ---
        budget_plan = await self._build_budget_alternative(base_plan, base_request, user_budget)
        packages.append(
            TripPackage(
                package_id=f"pkg-budget-{uuid.uuid4().hex[:8]}",
                package_tier=PackageTier.BUDGET,
                title="Budget Road Trip",
                tagline="Value-focused highway transit halts & essential comfort",
                description="Optimized for sensible spending with certified secure courtyard transit stays and cost-efficient driving stages.",
                total_distance_km=budget_plan.total_distance_km,
                total_duration_hours=budget_plan.total_duration_hours,
                total_days=budget_plan.total_days,
                overnight_stays_count=len([d for d in budget_plan.days if d.overnight_stay]),
                planned_stops_count=sum(len(d.pit_stops) for d in budget_plan.days),
                cost_breakdown=budget_plan.cost_breakdown,
                plan=budget_plan,
                highlights=[
                    "Economical verified staging inns",
                    "Gated parking for peace of mind",
                    "Lowest total cost per traveler",
                ],
            )
        )

        # --- Package 2: Balanced Trip ---
        packages.append(
            TripPackage(
                package_id=f"pkg-balanced-{uuid.uuid4().hex[:8]}",
                package_tier=PackageTier.BALANCED,
                title="Balanced Road Trip",
                tagline="Harmonious blend of driving distance and quality rest",
                description="The recommended standard itinerary balancing highway cruising stamina, COCO fuel halts, and reputable midscale staging hotels.",
                total_distance_km=base_plan.total_distance_km,
                total_duration_hours=base_plan.total_duration_hours,
                total_days=base_plan.total_days,
                overnight_stays_count=len([d for d in base_plan.days if d.overnight_stay]),
                planned_stops_count=sum(len(d.pit_stops) for d in base_plan.days),
                cost_breakdown=base_plan.cost_breakdown,
                plan=base_plan,
                highlights=[
                    "Optimal daylight driving balance",
                    "Well-reviewed midscale transit hotels",
                    "Scheduled COCO highway pit-stops",
                ],
            )
        )

        # --- Package 3: Comfort Trip ---
        comfort_plan = await self._build_comfort_alternative(base_plan, base_request, user_budget)
        if comfort_plan:
            packages.append(
                TripPackage(
                    package_id=f"pkg-comfort-{uuid.uuid4().hex[:8]}",
                    package_tier=PackageTier.COMFORT,
                    title="Comfort & Resort Trip",
                    tagline="Premium resort staging with EV charging and wellness",
                    description="Elevated hospitality with premium heritage or resort properties, top-tier secured amenities, and spacious recovery.",
                    total_distance_km=comfort_plan.total_distance_km,
                    total_duration_hours=comfort_plan.total_duration_hours,
                    total_days=comfort_plan.total_days,
                    overnight_stays_count=len([d for d in comfort_plan.days if d.overnight_stay]),
                    planned_stops_count=sum(len(d.pit_stops) for d in comfort_plan.days),
                    cost_breakdown=comfort_plan.cost_breakdown,
                    plan=comfort_plan,
                    highlights=[
                        "Premium & luxury staging stays",
                        "EV charging & executive parking",
                        "Multi-cuisine on-site dining",
                    ],
                )
            )

        # --- Package 4: Scenic Trip ---
        scenic_plan = await self._build_scenic_alternative(base_request)
        if scenic_plan:
            packages.append(
                TripPackage(
                    package_id=f"pkg-scenic-{uuid.uuid4().hex[:8]}",
                    package_tier=PackageTier.SCENIC,
                    title="Scenic Byways Trip",
                    tagline="Prioritizes coastlines, ghat panoramas & nature trails",
                    description="Route tailored to prioritize scenic state highways, coastal routes, and mountain passes over sterile concrete freeways.",
                    total_distance_km=scenic_plan.total_distance_km,
                    total_duration_hours=scenic_plan.total_duration_hours,
                    total_days=scenic_plan.total_days,
                    overnight_stays_count=len([d for d in scenic_plan.days if d.overnight_stay]),
                    planned_stops_count=sum(len(d.pit_stops) for d in scenic_plan.days),
                    cost_breakdown=scenic_plan.cost_breakdown,
                    plan=scenic_plan,
                    highlights=[
                        "NH/SH scenic scenic routes & viewpoints",
                        "Scenic viewpoint coffee pit-stops",
                        "Reduced FASTag toll dependency",
                    ],
                )
            )

        # --- Package 5: Flexible / Relaxed Trip ---
        flexible_plan = await self._build_flexible_alternative(base_request)
        if flexible_plan:
            packages.append(
                TripPackage(
                    package_id=f"pkg-flexible-{uuid.uuid4().hex[:8]}",
                    package_tier=PackageTier.FLEXIBLE,
                    title="Relaxed & Flexible Trip",
                    tagline="Gentle daily driving limits with extra leisure time",
                    description="Designed with shorter daily stages (4–5 hours max), allowing time for sightseeing, photography, and zero fatigue.",
                    total_distance_km=flexible_plan.total_distance_km,
                    total_duration_hours=flexible_plan.total_duration_hours,
                    total_days=flexible_plan.total_days,
                    overnight_stays_count=len([d for d in flexible_plan.days if d.overnight_stay]),
                    planned_stops_count=sum(len(d.pit_stops) for d in flexible_plan.days),
                    cost_breakdown=flexible_plan.cost_breakdown,
                    plan=flexible_plan,
                    highlights=[
                        "Zero-fatigue short driving stages",
                        "Ample afternoon relaxation time",
                        "Leisurely local dining stops",
                    ],
                )
            )

        # Ensure unique packages (at least 2, at most 5)
        # Deduplicate or retain genuinely different packages
        unique_packages = []
        seen_signatures = set()
        for p in packages:
            sig = (p.total_days, round(p.cost_breakdown.total_inr, -2), p.title)
            if sig not in seen_signatures:
                seen_signatures.add(sig)
                unique_packages.append(p)

        # Ensure we always return at least the budget and balanced packages
        if len(unique_packages) < 2:
            unique_packages = packages[:2]

        return TripPackagesResponse(
            packages=unique_packages[:5],
            origin=base_request.origin,
            destination=base_request.destination,
            departure_date=base_request.start_date.isoformat() if base_request.start_date else None,
            vehicle_category=base_request.vehicle.category.value,
            travelers_count=user_travelers,
            rooms_count=rooms_needed,
        )

    async def _build_budget_alternative(
        self, base_plan: TripPlanResponse, base_request: TripPlanRequest, user_budget: float
    ) -> TripPlanResponse:
        """Swap each overnight stay with the lowest-priced available hotel."""
        plan_copy = copy.deepcopy(base_plan)
        staging_hotels = []

        for day in plan_copy.days:
            if day.overnight_stay and day.available_hotel_options:
                # pick lowest price option
                cheapest = min(
                    day.available_hotel_options,
                    key=lambda h: h.estimated_price_inr if h.estimated_price_inr > 0 else 99999,
                )
                day.overnight_stay = cheapest
                staging_hotels.append(cheapest)
            elif day.overnight_stay:
                staging_hotels.append(day.overnight_stay)

        recalc_cost = CostEstimator.calculate_trip_cost(
            total_distance_km=plan_copy.total_distance_km,
            total_days=plan_copy.total_days,
            vehicle=plan_copy.vehicle_profile,
            staging_hotels=staging_hotels,
            travelers=base_request.preferences.travelers,
            include_tolls=not base_request.preferences.avoid_tolls,
        )
        plan_copy.cost_breakdown = recalc_cost
        plan_copy.title = f"{base_plan.title} (Budget Edition)"
        return plan_copy

    async def _build_comfort_alternative(
        self, base_plan: TripPlanResponse, base_request: TripPlanRequest, user_budget: float
    ) -> TripPlanResponse:
        """Swap each overnight stay with the highest-rated / premium hotel option."""
        plan_copy = copy.deepcopy(base_plan)
        staging_hotels = []
        has_different_hotel = False

        for day in plan_copy.days:
            if day.overnight_stay and day.available_hotel_options:
                # pick premium / highest price or highest rating
                premium = max(
                    day.available_hotel_options,
                    key=lambda h: (h.rating * 1000) + h.estimated_price_inr,
                )
                if premium.id != day.overnight_stay.id:
                    has_different_hotel = True
                day.overnight_stay = premium
                staging_hotels.append(premium)
            elif day.overnight_stay:
                staging_hotels.append(day.overnight_stay)

        recalc_cost = CostEstimator.calculate_trip_cost(
            total_distance_km=plan_copy.total_distance_km,
            total_days=plan_copy.total_days,
            vehicle=plan_copy.vehicle_profile,
            staging_hotels=staging_hotels,
            travelers=base_request.preferences.travelers,
            include_tolls=not base_request.preferences.avoid_tolls,
        )
        plan_copy.cost_breakdown = recalc_cost
        plan_copy.title = f"{base_plan.title} (Comfort & Luxury Edition)"
        return plan_copy

    async def _build_scenic_alternative(self, base_request: TripPlanRequest) -> TripPlanResponse:
        """Create a scenic variant preferring scenic roads, avoiding tolls, and relaxed pit-stops."""
        req = copy.deepcopy(base_request)
        req.preferences.prefer_scenic = True
        req.preferences.avoid_tolls = True
        try:
            plan = await self.planner.plan_trip(req)
            plan.title = f"{plan.title} (Scenic Trail Edition)"
            return plan
        except Exception:
            return None

    async def _build_flexible_alternative(self, base_request: TripPlanRequest) -> TripPlanResponse:
        """Create a flexible variant with chill pace (shorter driving days)."""
        req = copy.deepcopy(base_request)
        req.preferences.pace = TravelPace.CHILL
        if req.preferences.preferred_daily_distance:
            req.preferences.preferred_daily_distance = max(150.0, req.preferences.preferred_daily_distance * 0.75)
        if req.preferences.max_driving_duration:
            req.preferences.max_driving_duration = max(4.0, req.preferences.max_driving_duration * 0.75)
        try:
            plan = await self.planner.plan_trip(req)
            plan.title = f"{plan.title} (Leisure & Flexible Edition)"
            return plan
        except Exception:
            return None

