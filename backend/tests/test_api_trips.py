import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_endpoint(client: AsyncClient):
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["mode"] == "mock_mode"
    assert "0.00 INR" in data["api_spending"]


@pytest.mark.asyncio
async def test_featured_corridors_endpoint(client: AsyncClient):
    response = await client.get("/api/v1/corridors/featured")
    assert response.status_code == 200
    corridors = response.json()
    assert len(corridors) >= 3
    ids = [c["id"] for c in corridors]
    assert "mumbai-goa-nh66" in ids
    assert "delhi-manali-himalayan" in ids


@pytest.mark.asyncio
async def test_plan_trip_mumbai_goa_motorcycle(client: AsyncClient):
    payload = {
        "origin": { "lat": 18.9220, "lng": 72.8347, "name": "Mumbai, Maharashtra" },
        "destination": { "lat": 15.4909, "lng": 73.8278, "name": "Panaji, Goa" },
        "start_date": "2026-11-20",
        "vehicle": {
            "category": "motorcycle",
            "subtype": "adventure",
            "fuel_type": "petrol",
            "mileage_kmpl": 32.0,
            "tank_range_km": 340.0
        },
        "preferences": {
            "pace": "chill",
            "avoid_tolls": False,
            "avoid_highways": False,
            "prefer_scenic": True
        }
    }

    response = await client.post("/api/v1/trips/plan", json=payload)
    assert response.status_code == 201
    trip = response.json()

    assert trip["is_simulated_data"] is True
    assert trip["route_provider"] == "mock"
    assert trip["total_days"] >= 2  # Bike chill pace for ~575km is 2 days
    assert len(trip["days"]) == trip["total_days"]
    assert trip["cost_breakdown"]["total_inr"] > 0
    assert len(trip["packing_checklist"]) >= 3

    # Check vehicle advisories
    adv_titles = [a["title"] for a in trip["vehicle_advisories"]]
    assert any("Mumbai-Pune Expressway" in t for t in adv_titles)

    # Check pit-stops exist in day 1
    day1 = trip["days"][0]
    assert len(day1["pit_stops"]) >= 1

