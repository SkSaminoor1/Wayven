import pytest
from datetime import date, timedelta
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.ai.mock_provider import MockAIProvider
from app.ai.trip_schemas import (
    ParseStatus,
    ExtractedTripPreferences,
    TripParseRequest,
    TripClarifyRequest,
    TripParseResponse,
)
from app.ai.trip_parser import NaturalLanguageTripParser
from app.schemas.vehicle import VehicleCategory, VehicleSubtype, FuelType
from app.schemas.trip import TravelPace, TripPlanRequest


@pytest.fixture
def parser():
    return NaturalLanguageTripParser(ai_provider=MockAIProvider())


# ==============================================================================
# 1. Natural Language Examples from User Prompt
# ==============================================================================

@pytest.mark.asyncio
async def test_parse_motorcycle_trip_bangalore_to_goa(parser):
    """Example: 'Plan a 5-day motorcycle trip from Bangalore to Goa.'"""
    prompt = "Plan a 5-day motorcycle trip from Bangalore to Goa."
    res = await parser.parse_trip(prompt)

    assert isinstance(res, TripParseResponse)
    assert res.status == ParseStatus.COMPLETE
    assert res.ready_for_generation is True
    assert res.extracted_preferences.origin is not None
    assert "Bengaluru" in res.extracted_preferences.origin.name
    assert res.extracted_preferences.destination is not None
    assert "Goa" in res.extracted_preferences.destination.name
    assert res.extracted_preferences.vehicle_category == VehicleCategory.MOTORCYCLE

    # Structured request is ready and reuses TripPlanRequest
    assert isinstance(res.structured_plan_request, TripPlanRequest)
    assert res.structured_plan_request.vehicle.category == VehicleCategory.MOTORCYCLE


@pytest.mark.asyncio
async def test_parse_two_travelers_scenic_avoid_tolls(parser):
    """Example: 'Two travellers, scenic roads, avoid tolls.' (Missing origin & destination)"""
    prompt = "Two travellers, scenic roads, avoid tolls."
    res = await parser.parse_trip(prompt)

    assert res.status == ParseStatus.NEEDS_CLARIFICATION
    assert res.ready_for_generation is False
    assert "origin" in res.missing_fields
    assert "destination" in res.missing_fields
    assert res.extracted_preferences.travelers == 2
    assert res.extracted_preferences.prefer_scenic is True
    assert res.extracted_preferences.avoid_tolls is True

    # Has clarification questions for missing fields
    question_fields = [q.field for q in res.clarification_questions]
    assert "origin" in question_fields
    assert "destination" in question_fields


@pytest.mark.asyncio
async def test_parse_budget_hotels_daily_distance(parser):
    """Example: 'Affordable hotels with maximum 300 km daily driving.'"""
    prompt = "Affordable hotels with maximum 300 km daily driving."
    res = await parser.parse_trip(prompt)

    assert res.extracted_preferences.preferred_daily_distance == 300.0
    assert res.extracted_preferences.hotel_budget <= 2500.0
    assert res.ready_for_generation is False
    assert "origin" in res.missing_fields


@pytest.mark.asyncio
async def test_parse_adventure_motorcycle_with_fuel_tank(parser):
    """Example: 'I have an adventure motorcycle with a 20-litre fuel tank.'"""
    prompt = "I have an adventure motorcycle with a 20-litre fuel tank."
    res = await parser.parse_trip(prompt)

    assert res.extracted_preferences.vehicle_category == VehicleCategory.MOTORCYCLE
    assert res.extracted_preferences.vehicle_subtype == VehicleSubtype.ADVENTURE
    assert res.extracted_preferences.tank_range_km is not None
    # 20 litres * ~30 kmpl = ~600 km
    assert res.extracted_preferences.tank_range_km >= 400.0


# ==============================================================================
# 2. Multi-turn Clarification & Preference Preservation
# ==============================================================================

@pytest.mark.asyncio
async def test_clarify_preserves_previous_preferences(parser):
    """First turn provides travel details; second turn clarifies missing locations."""
    # Turn 1
    t1_prompt = "Two travelers on an SUV, prefer scenic route without tolls, hotel budget 4500"
    t1_res = await parser.parse_trip(t1_prompt)

    assert t1_res.status == ParseStatus.NEEDS_CLARIFICATION
    assert t1_res.extracted_preferences.travelers == 2
    assert t1_res.extracted_preferences.vehicle_category == VehicleCategory.CAR
    assert t1_res.extracted_preferences.vehicle_subtype == VehicleSubtype.SUV
    assert t1_res.extracted_preferences.prefer_scenic is True
    assert t1_res.extracted_preferences.avoid_tolls is True
    assert t1_res.extracted_preferences.hotel_budget == 4500.0

    # Turn 2: User answers with origin and destination
    t2_answer = "We are starting from Mumbai heading to Goa"
    t2_res = await parser.clarify_trip(
        user_response=t2_answer,
        previous_preferences=t1_res.extracted_preferences,
    )

    # All Turn 1 preferences must be preserved!
    assert t2_res.status == ParseStatus.COMPLETE
    assert t2_res.ready_for_generation is True
    assert t2_res.extracted_preferences.travelers == 2
    assert t2_res.extracted_preferences.vehicle_category == VehicleCategory.CAR
    assert t2_res.extracted_preferences.vehicle_subtype == VehicleSubtype.SUV
    assert t2_res.extracted_preferences.avoid_tolls is True
    assert t2_res.extracted_preferences.hotel_budget == 4500.0
    assert "Mumbai" in t2_res.extracted_preferences.origin.name
    assert "Goa" in t2_res.extracted_preferences.destination.name
    assert len(t2_res.missing_fields) == 0
    assert t2_res.structured_plan_request is not None


# ==============================================================================
# 3. Conflict & Validation Edge Cases
# ==============================================================================

@pytest.mark.asyncio
async def test_rejects_identical_origin_and_destination(parser):
    """User provides same city for start and end."""
    prompt = "Plan a motorcycle trip from Mumbai to Mumbai"
    res = await parser.parse_trip(prompt)

    assert res.status == ParseStatus.INVALID
    assert res.ready_for_generation is False
    assert any("same" in q.question.lower() for q in res.clarification_questions)


@pytest.mark.asyncio
async def test_rejects_past_date(parser):
    """User specifies a past date."""
    prev_prefs = ExtractedTripPreferences(
        origin=parser._resolve_hub("mumbai"),
        destination=parser._resolve_hub("goa"),
        vehicle_category=VehicleCategory.CAR,
        start_date=date(2020, 1, 1),
    )

    res = await parser.parse_trip("leaving tomorrow", context_preferences=prev_prefs)
    assert res.status == ParseStatus.INVALID
    assert res.ready_for_generation is False
    assert any("past" in q.question.lower() for q in res.clarification_questions)


@pytest.mark.asyncio
async def test_vehicle_ambiguity_triggers_clarification(parser):
    """User specifies locations but omits vehicle type."""
    prompt = "Trip from Delhi to Manali"
    res = await parser.parse_trip(prompt)

    assert res.status == ParseStatus.NEEDS_CLARIFICATION
    assert "vehicle_category" in res.missing_fields
    v_questions = [q for q in res.clarification_questions if q.field == "vehicle_category"]
    assert len(v_questions) == 1
    assert "motorcycle" in v_questions[0].question.lower()


# ==============================================================================
# 4. REST API Endpoint Tests (/api/v1/ai/parse-trip & /clarify-trip)
# ==============================================================================

@pytest.mark.asyncio
async def test_api_parse_trip_endpoint():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        payload = {
            "user_prompt": "Drive from Bangalore to Goa with 2 travelers in an SUV"
        }
        res = await client.post("/api/v1/ai/parse-trip", json=payload)
        assert res.status_code == 200
        data = res.json()

        assert data["status"] == "complete"
        assert data["ready_for_generation"] is True
        assert data["extracted_preferences"]["vehicle_category"] == "car"
        assert data["extracted_preferences"]["travelers"] == 2
        assert "Bengaluru" in data["extracted_preferences"]["origin"]["name"]


@pytest.mark.asyncio
async def test_api_clarify_trip_endpoint():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Initial incomplete parse
        t1_res = await client.post(
            "/api/v1/ai/parse-trip",
            json={"user_prompt": "Solo rider on an adventure bike"},
        )
        assert t1_res.status_code == 200
        t1_data = t1_res.json()
        assert t1_data["status"] == "needs_clarification"

        # Clarify with origin and destination
        clarify_payload = {
            "user_response": "I want to ride from Mumbai to Goa",
            "previous_preferences": t1_data["extracted_preferences"],
        }
        t2_res = await client.post("/api/v1/ai/clarify-trip", json=clarify_payload)
        assert t2_res.status_code == 200
        t2_data = t2_res.json()

        assert t2_data["status"] == "complete"
        assert t2_data["ready_for_generation"] is True
        assert t2_data["extracted_preferences"]["vehicle_category"] == "motorcycle"
        assert t2_data["extracted_preferences"]["vehicle_subtype"] == "adventure"
        assert t2_data["extracted_preferences"]["travelers"] == 1
        assert "Mumbai" in t2_data["extracted_preferences"]["origin"]["name"]
        assert "Goa" in t2_data["extracted_preferences"]["destination"]["name"]

