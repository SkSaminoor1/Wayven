import pytest
from app.providers.route_mock import MockRouteProvider
from app.providers.hotel_mock import MockHotelProvider
from app.engine.planner import TripPlanner
from app.engine.package_generator import PackageGenerator
from app.schemas.trip import TripPlanRequest, TripPreferences, TravelPace, PackageTier
from app.schemas.common import GeoPoint
from app.schemas.vehicle import VehicleProfile, VehicleCategory, VehicleSubtype


@pytest.mark.asyncio
async def test_package_generator_returns_meaningful_alternatives():
    route_provider = MockRouteProvider()
    hotel_provider = MockHotelProvider()
    planner = TripPlanner(route_provider=route_provider, hotel_provider=hotel_provider)
    generator = PackageGenerator(planner=planner)

    req = TripPlanRequest(
        origin=GeoPoint(lat=18.922, lng=72.8347, name="Mumbai, Maharashtra"),
        destination=GeoPoint(lat=15.4909, lng=73.8278, name="Panaji, Goa"),
        vehicle=VehicleProfile(
            category=VehicleCategory.MOTORCYCLE,
            subtype=VehicleSubtype.ADVENTURE,
            fuel_type="petrol",
            mileage_kmpl=32.0,
            tank_range_km=340.0,
            ground_clearance_mm=210,
        ),
        preferences=TripPreferences(
            pace=TravelPace.BALANCED,
            travelers=2,
            hotel_budget=3500.0,
        ),
    )

    res = await generator.generate_packages(req)
    assert len(res.packages) >= 2
    assert len(res.packages) <= 5

    # Check tiers and properties
    tiers = [p.package_tier for p in res.packages]
    assert PackageTier.BUDGET in tiers
    assert PackageTier.BALANCED in tiers

    budget_pkg = next(p for p in res.packages if p.package_tier == PackageTier.BUDGET)
    balanced_pkg = next(p for p in res.packages if p.package_tier == PackageTier.BALANCED)

    # Budget package total cost must be less than or equal to balanced package
    assert budget_pkg.cost_breakdown.total_inr <= balanced_pkg.cost_breakdown.total_inr
    assert budget_pkg.total_days >= 1
    assert budget_pkg.plan is not None

    for pkg in res.packages:
        assert pkg.package_id.startswith("pkg-")
        assert len(pkg.highlights) > 0
        assert pkg.cost_breakdown.travelers_count == 2
        assert pkg.cost_breakdown.rooms_count == 1

