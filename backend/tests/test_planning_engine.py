import pytest
from httpx import AsyncClient
from app.schemas.common import GeoPoint
from app.schemas.vehicle import VehicleCategory, VehicleSubtype
from app.schemas.trip import TripPreviewRequest
from app.engine.planner import TripPlanner
from app.providers.route_mock import MockRouteProvider
from app.providers.route_google import GoogleRoutesProvider
from app.providers.hotel_mock import MockHotelProvider


@pytest.fixture
def planner():
    return TripPlanner(
        route_provider=MockRouteProvider(),
        hotel_provider=MockHotelProvider(),
    )


# 1. Short Trips Test (< 220 km)
@pytest.mark.asyncio
async def test_short_trip_single_day(client: AsyncClient):
    payload = {
        "origin": {"lat": 18.5204, "lng": 73.8567, "name": "Pune, Maharashtra"},
        "destination": {"lat": 18.9220, "lng": 72.8347, "name": "Mumbai, Maharashtra"},
        "departure_date": "2026-11-20",
        "vehicle_type": "car",
        "travelers": 2,
    }

    response = await client.post("/api/v1/trips/preview", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["total_days"] == 1
    assert len(data["daily_segments"]) == 1
    day1 = data["daily_segments"][0]
    assert day1["start_city"] == "Pune, Maharashtra"
    assert day1["end_city"] == "Mumbai, Maharashtra"
    assert day1["overnight_stay"] is None  # Direct arrival, no overnight stay required
    assert len(day1["candidate_stops_evaluated"]) == 0
    assert data["total_distance_km"] < 220.0


# 2. Long Trips & Candidate Staging Ranking Test (> 500 km)
@pytest.mark.asyncio
async def test_long_trip_multi_day_candidate_ranking(client: AsyncClient):
    payload = {
        "origin": {"lat": 18.9220, "lng": 72.8347, "name": "Mumbai, Maharashtra"},
        "destination": {"lat": 15.4909, "lng": 73.8278, "name": "Panaji, Goa"},
        "departure_date": "2026-11-20",
        "vehicle_type": "motorcycle",
        "vehicle_subtype": "adventure",
        "preferred_daily_distance": 260.0,
        "max_driving_duration": 6.5,
        "hotel_budget": 3000.0,
        "travelers": 1,
    }

    response = await client.post("/api/v1/trips/preview", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["total_days"] >= 2
    assert len(data["daily_segments"]) == data["total_days"]

    # Verify Day 1 evaluated candidate stops and ranked them
    day1 = data["daily_segments"][0]
    assert len(day1["candidate_stops_evaluated"]) >= 1
    top_candidate = day1["candidate_stops_evaluated"][0]
    assert top_candidate["overall_rank"] == 1
    assert top_candidate["overall_score"] > 50.0
    assert day1["end_city"] == top_candidate["name"]

    # Verify overnight stay is attached and labeled demo
    assert day1["overnight_stay"] is not None
    assert day1["overnight_stay"]["is_demo_data"] is True
    assert "[DEMO]" in day1["overnight_stay"]["name"]

    # Verify continuity between segments
    day2 = data["daily_segments"][1]
    assert day2["start_city"] == day1["end_city"]
    # Final segment ends at destination
    final_day = data["daily_segments"][-1]
    assert final_day["end_city"] == "Panaji, Goa"


# 3. Uneven Highway Segments Test
@pytest.mark.asyncio
async def test_uneven_segments_distance_and_arrival(client: AsyncClient):
    payload = {
        "origin": {"lat": 28.6139, "lng": 77.2090, "name": "New Delhi"},
        "destination": {"lat": 32.2396, "lng": 77.1887, "name": "Manali, Himachal Pradesh"},
        "departure_date": "2026-11-25",
        "vehicle_type": "car",
        "preferred_daily_distance": 280.0,
        "max_driving_duration": 7.0,
    }

    response = await client.post("/api/v1/trips/preview", json=payload)
    assert response.status_code == 200
    data = response.json()

    segments = data["daily_segments"]
    assert len(segments) >= 2

    # Segments may be uneven due to mountain corridor transit towns (e.g. Chandigarh vs Mandi)
    # Check that each day's distance is positive
    for s in segments:
        assert s["distance_km"] > 50.0
        assert s["duration_hours"] > 1.0

    # Verify that total segment distances reasonably match total trip distance
    summed_dist = sum(s["distance_km"] for s in segments)
    assert abs(summed_dist - data["total_distance_km"]) < 50.0


# 4. Invalid Locations Test (Outside India or Identical Coordinates)
@pytest.mark.asyncio
async def test_rejects_locations_outside_india(client: AsyncClient):
    payload = {
        "origin": {"lat": 51.5074, "lng": -0.1278, "name": "London, UK"},  # Outside India
        "destination": {"lat": 18.9220, "lng": 72.8347, "name": "Mumbai, Maharashtra"},
        "vehicle_type": "car",
    }

    response = await client.post("/api/v1/trips/preview", json=payload)
    assert response.status_code == 422
    err = response.json()
    assert "outside the Indian subcontinent" in str(err)


@pytest.mark.asyncio
async def test_rejects_identical_origin_and_destination(client: AsyncClient):
    payload = {
        "origin": {"lat": 18.9220, "lng": 72.8347, "name": "Mumbai Point A"},
        "destination": {"lat": 18.9220, "lng": 72.8347, "name": "Mumbai Point A"},
        "vehicle_type": "car",
    }

    response = await client.post("/api/v1/trips/preview", json=payload)
    assert response.status_code == 422


# 5. Impossible Limits & Infeasible Constraints Test
@pytest.mark.asyncio
async def test_infeasible_driving_duration_constraint(client: AsyncClient):
    # 535 km mountain corridor trip with an impossible 1.8 hour max driving duration (~35 km/h -> ~63 km/day)
    payload = {
        "origin": {"lat": 28.6139, "lng": 77.2090, "name": "New Delhi"},
        "destination": {"lat": 32.2396, "lng": 77.1887, "name": "Manali, Himachal Pradesh"},
        "vehicle_type": "car",
        "max_driving_duration": 1.8,
    }

    response = await client.post("/api/v1/trips/preview", json=payload)
    assert response.status_code == 422
    err_body = response.json()
    assert "INFEASIBLE_TRIP_CONSTRAINTS" in str(err_body) or "insufficient" in str(err_body)


@pytest.mark.asyncio
async def test_infeasible_daily_distance_constraint(client: AsyncClient):
    # 575 km trip with an absurd 25 km preferred daily distance
    payload = {
        "origin": {"lat": 18.9220, "lng": 72.8347, "name": "Mumbai, Maharashtra"},
        "destination": {"lat": 15.4909, "lng": 73.8278, "name": "Panaji, Goa"},
        "vehicle_type": "car",
        "preferred_daily_distance": 25.0,  # Below minimum 40km threshold
    }

    response = await client.post("/api/v1/trips/preview", json=payload)
    assert response.status_code == 422


# 6. Provider Failures & Mock Fallback Test
@pytest.mark.asyncio
async def test_google_provider_gracefully_falls_back_when_disabled():
    google_provider = GoogleRoutesProvider(api_key=None)
    assert google_provider.is_live_enabled() is False

    origin = GeoPoint(lat=18.9220, lng=72.8347, name="Mumbai")
    destination = GeoPoint(lat=15.4909, lng=73.8278, name="Goa")

    # Should execute deterministically using fallback MockRouteProvider
    res = await google_provider.calculate_route(origin, destination, vehicle_type="car")
    assert res.provider == "mock"
    assert res.is_simulated is True
    assert res.total_distance_km > 500.0


# 7. Date Handling & Past Date Rejection Tests
@pytest.mark.asyncio
async def test_rejects_past_departure_date_preview(client: AsyncClient):
    payload = {
        "origin": {"lat": 18.9220, "lng": 72.8347, "name": "Mumbai"},
        "destination": {"lat": 15.4909, "lng": 73.8278, "name": "Goa"},
        "departure_date": "2020-01-01",
        "vehicle_type": "car",
    }
    response = await client.post("/api/v1/trips/preview", json=payload)
    assert response.status_code == 422
    err_body = response.json()
    assert "Departure date cannot be in the past" in str(err_body)


@pytest.mark.asyncio
async def test_rejects_past_start_date_plan(client: AsyncClient):
    payload = {
        "origin": {"lat": 18.9220, "lng": 72.8347, "name": "Mumbai"},
        "destination": {"lat": 15.4909, "lng": 73.8278, "name": "Goa"},
        "start_date": "2020-01-01",
        "vehicle": {
            "category": "car",
            "subtype": "suv",
            "fuel_type": "diesel",
            "mileage_kmpl": 16.0,
            "tank_range_km": 550.0,
        },
        "preferences": {
            "pace": "balanced",
            "avoid_tolls": False,
            "avoid_highways": False,
            "prefer_scenic": True,
            "allow_night_driving": False,
        },
    }
    response = await client.post("/api/v1/trips/plan", json=payload)
    assert response.status_code == 422
    err_body = response.json()
    assert "Departure date cannot be in the past" in str(err_body)


@pytest.mark.asyncio
async def test_rejects_malformed_date(client: AsyncClient):
    payload = {
        "origin": {"lat": 18.9220, "lng": 72.8347, "name": "Mumbai"},
        "destination": {"lat": 15.4909, "lng": 73.8278, "name": "Goa"},
        "departure_date": "not-a-valid-date",
        "vehicle_type": "car",
    }
    response = await client.post("/api/v1/trips/preview", json=payload)
    assert response.status_code == 422

