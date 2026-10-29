import pytest
from app.schemas.common import GeoPoint
from app.providers.route_mock import MockRouteProvider
from app.providers.hotel_mock import MockHotelProvider


@pytest.mark.asyncio
async def test_mock_route_matches_mumbai_goa_corridor():
    provider = MockRouteProvider()
    origin = GeoPoint(lat=18.9220, lng=72.8347, name="Mumbai")
    destination = GeoPoint(lat=15.4909, lng=73.8278, name="Goa")

    route = await provider.calculate_route(origin, destination, vehicle_type="car")

    assert route.provider == "mock"
    assert route.is_simulated is True
    assert 540.0 <= route.total_distance_km <= 620.0
    assert len(route.full_polyline) > 10
    assert "Mumbai to Goa" in (route.summary or "")


@pytest.mark.asyncio
async def test_mock_route_handles_arbitrary_indian_coordinates():
    provider = MockRouteProvider()
    # Bhopal to Nagpur
    origin = GeoPoint(lat=23.2599, lng=77.4126, name="Bhopal")
    destination = GeoPoint(lat=21.1458, lng=79.0882, name="Nagpur")

    route = await provider.calculate_route(origin, destination, vehicle_type="car")

    assert route.total_distance_km > 300.0
    assert len(route.full_polyline) >= 8
    assert route.is_simulated is True


@pytest.mark.asyncio
async def test_mock_hotel_provider_returns_demo_flagged_data():
    hotel_provider = MockHotelProvider()
    chiplun_loc = GeoPoint(lat=17.5323, lng=73.5177, name="Chiplun")

    hotels = await hotel_provider.search_transit_hotels(chiplun_loc, radius_km=50.0)

    assert len(hotels) >= 1
    for h in hotels:
        assert h.is_demo_data is True
        assert "[DEMO]" in h.name
        assert "DEMO DATA" in h.disclaimer
        assert h.has_secured_parking is True

