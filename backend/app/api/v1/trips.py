from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.config import settings
from app.schemas.trip import (
    TripPlanRequest,
    TripPlanResponse,
    TripPreviewRequest,
    TripPreviewResponse,
    TripPackagesResponse,
    RecalculateCostRequest,
    CostBreakdown,
)
from app.providers.route_mock import MockRouteProvider
from app.providers.route_google import GoogleRoutesProvider
from app.providers.hotel_mock import MockHotelProvider
from app.engine.planner import TripPlanner
from app.engine.package_generator import PackageGenerator
from app.engine.cost_estimator import CostEstimator
from app.models.trip import Trip, ItineraryDayModel, WaypointStopModel, StagingHotelModel, TripCostModel

router = APIRouter()


def get_route_provider():
    """
    Selects route provider.
    Defaults to MockRouteProvider (100% zero-spend mock mode).
    Selects GoogleRoutesProvider only if USE_LIVE_PROVIDERS=true and an API key is configured.
    """
    if settings.USE_LIVE_PROVIDERS and (settings.GOOGLE_ROUTES_API_KEY or settings.GOOGLE_MAPS_API_KEY):
        return GoogleRoutesProvider()
    return MockRouteProvider()


def get_hotel_provider():
    return MockHotelProvider()


@router.post(
    "/packages",
    response_model=TripPackagesResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate Up to Five Meaningful Differentiated Trip Packages",
    description="""
    Produces up to five customized road-trip packages (Budget, Balanced, Comfort, Scenic, Flexible)
    using submitted preferences, real route constraints, and curated staging stays without live booking claims.
    """,
)
async def generate_trip_packages(request: TripPlanRequest):
    route_prov = get_route_provider()
    hotel_prov = get_hotel_provider()
    planner = TripPlanner(route_provider=route_prov, hotel_provider=hotel_prov)
    generator = PackageGenerator(planner=planner)
    return await generator.generate_packages(request)


@router.post(
    "/recalculate-cost",
    response_model=CostBreakdown,
    status_code=status.HTTP_200_OK,
    summary="Recalculate Trip Budget & Per-Person Cost Upon Selection Changes",
    description="""
    Instantly recalculates the cost breakdown when travelers, vehicle efficiency, fuel rates,
    optional tolls, optional food budget, or hotel selections change per stopover night.
    Separates estimated simulations from verified quotes.
    """,
)
async def recalculate_trip_cost(request: RecalculateCostRequest):
    hotel_prov = get_hotel_provider()

    # Resolve selected hotels by ID
    selected_hotels = []
    for hid in request.selected_hotel_ids:
        stay = await hotel_prov.get_hotel_by_id(hid)
        selected_hotels.append(stay)

    return CostEstimator.calculate_trip_cost(
        total_distance_km=request.total_distance_km,
        total_days=request.total_days,
        vehicle=request.vehicle,
        staging_hotels=selected_hotels,
        travelers=request.travelers,
        include_tolls=request.include_tolls,
        include_food=request.include_food,
        daily_food_rate_per_person=request.daily_food_budget_per_person_inr,
    )


@router.post(
    "/preview",
    response_model=TripPreviewResponse,
    status_code=status.HTTP_200_OK,
    summary="Preview Road-Trip Itinerary with Candidate Staging Ranking",
    description="""
    Calculate an India-first road trip preview without persisting to the database.
    
    ### Key Features:
    - **Feasibility Validation**: Validates origin/destination within India ($6.0^\\circ\\text{N}-37.5^\\circ\\text{N}$, $68.0^\\circ\\text{E}-97.5^\\circ\\text{E}$) and validates that driving limits are realistically achievable.
    - **Candidate Staging Towns**: Identifies and ranks transit towns along the corridor based on driving feasibility, detour distance, hotel budget affordability, and vehicle infrastructure (gated parking, EV chargers, bike facilities).
    - **India-First Highway Rules**: Enforces motorcycle bans on designated access-controlled expressways (NE-4, Samruddhi, Bengaluru-Mysuru) and alerts for Ghat descents and Bandipur night wildlife curfews.
    - **Zero API Spend**: Operates deterministically without external credentials in mock mode.
    - **Strict Demo Stay Disclosure**: All hotel records are explicitly labeled with simulated demo tags.
    """,
    responses={
        200: {
            "description": "Feasible road trip itinerary generated with daily segments and candidate stop rankings."
        },
        422: {
            "description": "Infeasible constraints or invalid geographic coordinates (outside India or impossible driving limits)."
        },
    },
)
async def preview_road_trip(request: TripPreviewRequest):
    route_prov = get_route_provider()
    hotel_prov = get_hotel_provider()
    planner = TripPlanner(route_provider=route_prov, hotel_provider=hotel_prov)
    return await planner.preview_trip(request)


@router.post("/plan", response_model=TripPlanResponse, status_code=status.HTTP_201_CREATED)
async def plan_road_trip(
    request: TripPlanRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Plan and persist an India-first road trip for cars or motorcycles.
    - Rule-based route analysis and vehicle restriction checks (e.g. expressway bans for bikes).
    - Multi-day fatigue & daylight splitting with staging stops.
    - Fuel pit-stops & hydration dhaba recommendations.
    - Curated demo hotel recommendations with bike & car parking flags.
    - Complete budget estimation in INR.
    """
    route_prov = get_route_provider()
    hotel_prov = get_hotel_provider()
    planner = TripPlanner(route_provider=route_prov, hotel_provider=hotel_prov)

    plan_response = await planner.plan_trip(request)

    # Persist trip to database for sharing and retrieval
    try:
        db_trip = Trip(
            id=plan_response.trip_id,
            title=plan_response.title,
            origin_name=plan_response.origin.name or "Origin",
            origin_lat=plan_response.origin.lat,
            origin_lng=plan_response.origin.lng,
            destination_name=plan_response.destination.name or "Destination",
            destination_lat=plan_response.destination.lat,
            destination_lng=plan_response.destination.lng,
            vehicle_category=plan_response.vehicle_profile.category.value,
            vehicle_subtype=plan_response.vehicle_profile.subtype.value,
            fuel_type=plan_response.vehicle_profile.fuel_type.value,
            travel_pace=plan_response.preferences.pace.value,
            total_days=plan_response.total_days,
            total_distance_km=plan_response.total_distance_km,
            total_duration_hours=plan_response.total_duration_hours,
            route_provider=plan_response.route_provider,
            is_simulated=plan_response.is_simulated_data,
            full_polyline=plan_response.full_route_polyline,
            advisories=[a.model_dump() for a in plan_response.vehicle_advisories],
            packing_checklist=[c.model_dump() for c in plan_response.packing_checklist],
        )
        db.add(db_trip)
        await db.flush()

        # Add days
        for day in plan_response.days:
            db_day = ItineraryDayModel(
                trip_id=db_trip.id,
                day_number=day.day_number,
                date_str=day.date,
                start_city=day.start_city,
                end_city=day.end_city,
                distance_km=day.distance_km,
                duration_hours=day.duration_hours,
                summary=day.summary,
                polyline=day.polyline,
            )
            db.add(db_day)
            await db.flush()

            # Add pit-stops
            for stop in day.pit_stops:
                db_stop = WaypointStopModel(
                    itinerary_day_id=db_day.id,
                    stop_order=stop.stop_order,
                    stop_type=stop.stop_type.value,
                    name=stop.name,
                    lat=stop.lat,
                    lng=stop.lng,
                    stop_after_km=stop.stop_after_km,
                    recommended_duration_min=stop.recommended_duration_min,
                    note=stop.note,
                )
                db.add(db_stop)

            # Add staging hotel if present
            if day.overnight_stay:
                h = day.overnight_stay
                db_hotel = StagingHotelModel(
                    itinerary_day_id=db_day.id,
                    hotel_id=h.id,
                    name=h.name,
                    city=h.city,
                    lat=h.location.lat,
                    lng=h.location.lng,
                    estimated_price_inr=h.estimated_price_inr,
                    rating=h.rating,
                    has_secured_parking=h.has_secured_parking,
                    has_ev_charging=h.has_ev_charging,
                    is_bike_friendly=h.is_bike_friendly,
                    amenities=h.amenities,
                    is_demo_data=True,
                )
                db.add(db_hotel)

        # Add cost
        db_cost = TripCostModel(
            trip_id=db_trip.id,
            fuel_inr=plan_response.cost_breakdown.fuel_inr,
            tolls_inr=plan_response.cost_breakdown.tolls_inr,
            hotel_inr=plan_response.cost_breakdown.hotel_inr,
            food_misc_inr=plan_response.cost_breakdown.food_misc_inr,
            total_inr=plan_response.cost_breakdown.total_inr,
            fuel_quantity=plan_response.cost_breakdown.fuel_quantity,
        )
        db.add(db_cost)
        await db.commit()
    except Exception:
        await db.rollback()

    return plan_response


@router.get("/{trip_id}")
async def get_saved_trip(
    trip_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve an existing planned trip by its UUID."""
    stmt = select(Trip).where(Trip.id == trip_id)
    result = await db.execute(stmt)
    trip = result.scalar_one_or_none()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")

    return {
        "trip_id": trip.id,
        "title": trip.title,
        "origin_name": trip.origin_name,
        "destination_name": trip.destination_name,
        "vehicle_category": trip.vehicle_category,
        "total_days": trip.total_days,
        "total_distance_km": trip.total_distance_km,
        "total_duration_hours": trip.total_duration_hours,
        "route_provider": trip.route_provider,
        "is_simulated": trip.is_simulated,
    }
