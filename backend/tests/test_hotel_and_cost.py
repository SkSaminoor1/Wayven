import pytest
from httpx import AsyncClient
from app.schemas.vehicle import VehicleProfile, VehicleCategory, FuelType
from app.schemas.hotel import HotelStay, HotelTier, QuoteType
from app.engine.cost_estimator import CostEstimator


# 1. One-Night Stay Test
def test_one_night_stay_cost_calculation():
    vehicle = VehicleProfile.default_for(VehicleCategory.CAR)
    mock_hotel = HotelStay(
        id="stay-chiplun-riverview",
        name="Riverview Highway Retreat [DEMO]",
        city="Chiplun",
        location={"lat": 17.5323, "lng": 73.5177},
        estimated_price_inr=2600.0,
        tier=HotelTier.MIDSCALE,
    )

    cost = CostEstimator.calculate_trip_cost(
        total_distance_km=580.0,
        total_days=2,
        vehicle=vehicle,
        staging_hotels=[mock_hotel],
        travelers=2,
        include_tolls=True,
        include_food=True,
    )

    # 2 travelers = 1 room
    assert cost.rooms_count == 1
    assert cost.hotel_inr == 2600.0
    assert cost.travelers_count == 2
    # Verify per-person cost
    assert cost.cost_per_person_inr == round(cost.total_inr / 2, 2)
    # Verify sum
    assert cost.total_inr == round(cost.fuel_inr + cost.tolls_inr + cost.hotel_inr + cost.food_misc_inr, 2)
    # Verify quote separation
    assert cost.is_verified_quote is False
    assert cost.quote_classification == "ESTIMATIVE_SIMULATION"


# 2. Multi-Night Stay Test with Multiple Rooms
def test_multi_night_stay_multiple_rooms():
    vehicle = VehicleProfile.default_for(VehicleCategory.CAR)
    hotel_day1 = HotelStay(
        id="stay-kolhapur-sayaji",
        name="Hotel Pearl NH-48 Gateway [DEMO]",
        city="Kolhapur",
        location={"lat": 16.7050, "lng": 74.2433},
        estimated_price_inr=3000.0,
    )
    hotel_day2 = HotelStay(
        id="stay-belagavi-transit",
        name="Belagavi Express Inn [DEMO]",
        city="Belagavi",
        location={"lat": 15.8497, "lng": 74.4977},
        estimated_price_inr=2500.0,
    )

    # 4 travelers -> 2 rooms needed
    cost = CostEstimator.calculate_trip_cost(
        total_distance_km=900.0,
        total_days=3,
        vehicle=vehicle,
        staging_hotels=[hotel_day1, hotel_day2],
        travelers=4,
    )

    assert cost.rooms_count == 2
    # Day 1: 3000 * 2 = 6000; Day 2: 2500 * 2 = 5000 -> Total hotel = 11000
    assert cost.hotel_inr == 11000.0
    assert cost.cost_per_person_inr == round(cost.total_inr / 4, 2)


# 3. Hotel Replacement & Instant Recalculation Test
@pytest.mark.asyncio
async def test_hotel_replacement_recalculates_cost(client: AsyncClient):
    payload_budget = {
        "total_distance_km": 580.0,
        "total_days": 2,
        "vehicle": {
            "category": "car",
            "subtype": "suv",
            "fuel_type": "diesel",
            "mileage_kmpl": 16.0,
            "tank_range_km": 550.0
        },
        "travelers": 2,
        "selected_hotel_ids": ["stay-chiplun-budget"],  # ₹1400 / room
        "include_tolls": True,
        "include_food": True,
    }

    res_budget = await client.post("/api/v1/trips/recalculate-cost", json=payload_budget)
    assert res_budget.status_code == 200
    cost_budget = res_budget.json()
    assert cost_budget["hotel_inr"] == 1400.0

    # Replace with premium hotel (₹4400 / room)
    payload_premium = dict(payload_budget)
    payload_premium["selected_hotel_ids"] = ["stay-chiplun-resort"]

    res_premium = await client.post("/api/v1/trips/recalculate-cost", json=payload_premium)
    assert res_premium.status_code == 200
    cost_premium = res_premium.json()
    assert cost_premium["hotel_inr"] == 4400.0

    # Exact difference in accommodation and trip totals
    diff = cost_premium["total_inr"] - cost_budget["total_inr"]
    assert diff == 3000.0  # 4400 - 1400
    assert cost_premium["cost_per_person_inr"] > cost_budget["cost_per_person_inr"]


# 4. Missing Prices & Fallback Test
def test_missing_prices_fallback_to_median():
    vehicle = VehicleProfile.default_for(VehicleCategory.CAR)
    hotel_no_price = HotelStay(
        id="stay-unknown",
        name="Unlisted Dhaba Rooms [DEMO]",
        city="Highway Junction",
        location={"lat": 16.0, "lng": 74.0},
        estimated_price_inr=0.0,  # Missing/zero price
    )

    cost = CostEstimator.calculate_trip_cost(
        total_distance_km=400.0,
        total_days=2,
        vehicle=vehicle,
        staging_hotels=[hotel_no_price],
        travelers=2,
    )

    # Should use FALLBACK_MEDIAN_ROOM_RATE_INR (₹2200)
    assert cost.hotel_inr == CostEstimator.FALLBACK_MEDIAN_ROOM_RATE_INR


# 5. Invalid Passenger Counts Test
def test_invalid_passenger_counts_rejection():
    vehicle = VehicleProfile.default_for(VehicleCategory.CAR)
    with pytest.raises(Exception) as excinfo:
        CostEstimator.calculate_trip_cost(
            total_distance_km=300.0,
            total_days=1,
            vehicle=vehicle,
            staging_hotels=[],
            travelers=0,  # Invalid
        )
    assert "Invalid travelers count" in str(excinfo.value)


@pytest.mark.asyncio
async def test_recalculate_cost_rejects_negative_travelers(client: AsyncClient):
    payload = {
        "total_distance_km": 300.0,
        "total_days": 1,
        "vehicle": {
            "category": "car",
            "subtype": "suv",
            "fuel_type": "petrol",
            "mileage_kmpl": 15.0,
            "tank_range_km": 500.0
        },
        "travelers": -1,
    }
    response = await client.post("/api/v1/trips/recalculate-cost", json=payload)
    assert response.status_code == 422


# 6. Preview Response Integration Test
@pytest.mark.asyncio
async def test_preview_response_contains_hotel_options_and_per_person_cost(client: AsyncClient):
    payload = {
        "origin": {"lat": 18.9220, "lng": 72.8347, "name": "Mumbai, Maharashtra"},
        "destination": {"lat": 15.4909, "lng": 73.8278, "name": "Panaji, Goa"},
        "departure_date": "2026-11-20",
        "vehicle_type": "car",
        "travelers": 3,
        "hotel_budget": 3500.0,
    }

    response = await client.post("/api/v1/trips/preview", json=payload)
    assert response.status_code == 200
    data = response.json()

    cost = data["cost_breakdown"]
    assert cost["travelers_count"] == 3
    assert cost["rooms_count"] == 2  # 3 travelers = 2 rooms
    assert cost["cost_per_person_inr"] == round(cost["total_inr"] / 3, 2)
    assert cost["is_verified_quote"] is False

    # Check that day 1 overnight stop has available_hotel_options
    day1 = data["daily_segments"][0]
    assert len(day1["available_hotel_options"]) >= 1
    for opt in day1["available_hotel_options"]:
        assert opt["is_demo_data"] is True
        assert opt["is_verified_quote"] is False
        assert "[DEMO]" in opt["name"]

