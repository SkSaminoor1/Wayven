import pytest
from datetime import datetime, timezone, timedelta
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.ai.mock_provider import MockAIProvider
from app.ai.conversation_manager import ConversationManager
from app.models.conversation import (
    AIConversation,
    AIMessage,
    AIStructuredContext,
    AIConversationSummary,
)
from app.models.trip import Trip
from app.ai.trip_schemas import ExtractedTripPreferences, GeoPoint, VehicleCategory


@pytest.fixture
def mock_provider():
    return MockAIProvider()


@pytest.fixture
def conv_manager(mock_provider):
    return ConversationManager(mock_provider)


@pytest.mark.asyncio
async def test_create_conversation_anonymous_session(conv_manager, db_session: AsyncSession):
    """Anonymous session ownership is supported safely with unique UUID."""
    conv = await conv_manager.create_conversation(
        db=db_session,
        session_id="anon-browser-session-12345",
        title="Bangalore Trip",
        initial_message="Motorcycle trip from Bangalore to Goa",
    )
    assert conv.id is not None
    assert conv.session_id == "anon-browser-session-12345"
    assert conv.user_id is None
    assert conv.expires_at is not None

    # Reload conversation
    loaded = await conv_manager.get_conversation(db_session, conv.id)
    assert loaded is not None
    assert loaded.id == conv.id
    assert len(loaded.messages) == 2  # user + assistant
    assert loaded.messages[0].role == "user"
    assert loaded.messages[1].role == "assistant"
    # Structured context is stored separately from text
    assert loaded.structured_context is not None
    assert loaded.structured_context.vehicle_category == VehicleCategory.MOTORCYCLE


@pytest.mark.asyncio
async def test_create_conversation_with_user_and_trip_link(conv_manager, db_session: AsyncSession):
    """Can link conversation to an authenticated user and an existing Trip record."""
    # Create a real Trip in db
    trip = Trip(
        id="trip-test-existing-123",
        title="Mumbai to Goa ADV",
        origin_name="Mumbai, Maharashtra",
        origin_lat=18.922,
        origin_lng=72.8347,
        destination_name="Panaji, Goa",
        destination_lat=15.4909,
        destination_lng=73.8278,
        vehicle_category="motorcycle",
        vehicle_subtype="adventure",
        fuel_type="petrol",
        travel_pace="chill",
        total_days=2,
        total_distance_km=585.0,
        total_duration_hours=12.5,
        route_provider="mock",
        is_simulated=True,
    )
    db_session.add(trip)
    await db_session.commit()

    # Create conversation linked to this trip and user
    conv = await conv_manager.create_conversation(
        db=db_session,
        session_id="session-user-999",
        user_id="user-auth-456",
        trip_id="trip-test-existing-123",
        title="Discussion on Mumbai-Goa hotels",
    )

    assert conv.user_id == "user-auth-456"
    assert conv.trip_id == "trip-test-existing-123"

    # Verify conversation response
    loaded = await conv_manager.get_conversation(db_session, conv.id)
    assert loaded.trip_id == "trip-test-existing-123"
    assert loaded.user_id == "user-auth-456"


@pytest.mark.asyncio
async def test_structured_trip_context_stored_separately(conv_manager, db_session: AsyncSession):
    """Verifies that structured preferences are persisted in AIStructuredContext table separately."""
    prefs = ExtractedTripPreferences(
        origin=GeoPoint(lat=12.9716, lng=77.5946, name="Bengaluru, Karnataka"),
        destination=GeoPoint(lat=15.4909, lng=73.8278, name="Panaji, Goa"),
        vehicle_category=VehicleCategory.MOTORCYCLE,
        hotel_budget=2500.0,
        travelers=2,
        avoid_tolls=True,
    )

    conv = await conv_manager.create_conversation(
        db=db_session,
        session_id="session-ctx-test",
        initial_preferences=prefs,
    )

    stmt = select(AIStructuredContext).where(AIStructuredContext.conversation_id == conv.id)
    res = await db_session.execute(stmt)
    ctx = res.scalar_one_or_none()

    assert ctx is not None
    assert ctx.preferences["hotel_budget"] == 2500.0
    assert ctx.preferences["travelers"] == 2
    assert ctx.preferences["avoid_tolls"] is True


@pytest.mark.asyncio
async def test_continue_conversation_updates_preferences(conv_manager, db_session: AsyncSession):
    """Adding a new message updates preferences preserving prior facts."""
    conv = await conv_manager.create_conversation(
        db=db_session,
        session_id="session-continue-test",
        initial_message="Motorcycle trip from Bangalore to Goa",
    )

    # Send follow-up: change hotel budget and specify scenic
    resp = await conv_manager.add_message_and_respond(
        db=db_session,
        conversation_id=conv.id,
        content="Prefer scenic route and hotel budget 4500",
    )

    assert resp.updated_preferences.hotel_budget == 4500.0
    assert resp.updated_preferences.prefer_scenic is True
    # Origin and destination were preserved from turn 1!
    assert resp.updated_preferences.origin is not None
    assert resp.updated_preferences.destination is not None

    # Verify database message count
    loaded = await conv_manager.get_conversation(db_session, conv.id)
    assert len(loaded.messages) == 4  # (User, Asst) + (User, Asst)


@pytest.mark.asyncio
async def test_sliding_recent_window_and_summarization(conv_manager, db_session: AsyncSession):
    """
    Simulates multi-turn dialogue exceeding threshold.
    Confirms that older messages get summarized and recent window is maintained.
    """
    conv = await conv_manager.create_conversation(
        db=db_session,
        session_id="session-window-test",
        initial_message="Start trip planning",
    )

    # Add multiple turns to exceed summary threshold (threshold = 10)
    prompts = [
        "We are two travelers",
        "Driving an SUV",
        "Leaving next Friday",
        "Origin is Mumbai",
        "Destination is Goa",
        "Avoid toll roads",
        "Need affordable hotel options",
        "Prefer 5 hours max daily driving",
    ]

    summary_triggered = False
    for p in prompts:
        res = await conv_manager.add_message_and_respond(db_session, conv.id, p)
        if res.summary_created:
            summary_triggered = True

    assert summary_triggered is True

    # Check that summaries exist in database
    stmt = select(AIConversationSummary).where(AIConversationSummary.conversation_id == conv.id)
    res = await db_session.execute(stmt)
    summaries = res.scalars().all()
    assert len(summaries) >= 1
    assert "Traveler discussed" in summaries[0].summary_text

    # Test sliding window LLM history construction
    loaded = await conv_manager.get_conversation(db_session, conv.id)
    stmt_msgs = select(AIMessage).where(AIMessage.conversation_id == conv.id).order_by(AIMessage.created_at.asc())
    all_msgs = (await db_session.execute(stmt_msgs)).scalars().all()

    llm_payload = conv_manager.get_llm_prompt_history(all_msgs, active_summary=loaded.active_summary)
    # Should contain 1 system summary + at most recent_window messages
    assert llm_payload[0]["role"] == "system"
    # Non-system messages must not exceed recent_window
    non_system = [m for m in llm_payload if m["role"] != "system"]
    assert len(non_system) <= settings.AI_RECENT_MESSAGES_WINDOW


@pytest.mark.asyncio
async def test_trip_database_remains_source_of_truth(conv_manager, db_session: AsyncSession):
    """
    Critical guarantee: AI conversation summaries and chat history NEVER
    overwrite actual Trip database models, prices, or verified routes.
    """
    real_trip = Trip(
        id="trip-immutable-truth-1",
        title="Immutable Real Trip",
        origin_name="Bengaluru, Karnataka",
        origin_lat=12.9716,
        origin_lng=77.5946,
        destination_name="Ooty, Tamil Nadu",
        destination_lat=11.4102,
        destination_lng=76.695,
        vehicle_category="car",
        vehicle_subtype="suv",
        fuel_type="diesel",
        travel_pace="balanced",
        total_days=2,
        total_distance_km=280.0,
        total_duration_hours=6.5,
        route_provider="mock",
        is_simulated=True,
    )
    db_session.add(real_trip)
    await db_session.commit()

    # Link conversation to this real trip
    conv = await conv_manager.create_conversation(
        db=db_session,
        session_id="session-truth-check",
        trip_id=real_trip.id,
        initial_message="Can we make this 10 days and stay in 5 star luxury hotels?",
    )

    # Simulate conversation with wild changes
    await conv_manager.add_message_and_respond(
        db_session, conv.id, "Let's change destination to Ladakh and drive a Ferrari!"
    )

    # Verify real Trip table values are 100% UNTOUCHED
    trip_stmt = select(Trip).where(Trip.id == real_trip.id)
    verified_trip = (await db_session.execute(trip_stmt)).scalar_one()

    assert verified_trip.destination_name == "Ooty, Tamil Nadu"
    assert verified_trip.vehicle_subtype == "suv"
    assert verified_trip.total_distance_km == 280.0


@pytest.mark.asyncio
async def test_expiration_and_deletion_support(conv_manager, db_session: AsyncSession):
    """Validates conversation expiration handling, manual deletion, and cleanup."""
    # Create an expired conversation
    conv = await conv_manager.create_conversation(
        db=db_session,
        session_id="session-expiring",
        title="Old trip",
    )
    # Manually backdate expiration to 2 days ago
    conv.expires_at = datetime.now(timezone.utc) - timedelta(days=2)
    await db_session.commit()

    # Loading expired conversation returns None
    loaded = await conv_manager.get_conversation(db_session, conv.id)
    assert loaded is None

    # Cleanup expired removes it
    cleaned_count = await conv_manager.cleanup_expired(db_session)
    assert cleaned_count >= 1

    # Manual deletion of active conversation
    conv2 = await conv_manager.create_conversation(
        db=db_session,
        session_id="session-delete-me",
        title="To be deleted",
        initial_message="Hello",
    )
    deleted = await conv_manager.delete_conversation(db_session, conv2.id)
    assert deleted is True

    # Verify cascade removed messages as well
    stmt = select(AIMessage).where(AIMessage.conversation_id == conv2.id)
    msgs = (await db_session.execute(stmt)).scalars().all()
    assert len(msgs) == 0


@pytest.mark.asyncio
async def test_api_conversation_endpoints(client: AsyncClient):
    """ASGI integration test for /api/v1/ai/conversations endpoints."""
    # 1. Create conversation
    create_payload = {
        "session_id": "test-client-session-777",
        "title": "API Test Road Trip",
        "initial_message": "Motorcycle trip from Bangalore to Goa for 2 travelers",
    }
    res = await client.post("/api/v1/ai/conversations", json=create_payload)
    assert res.status_code == 201
    data = res.json()
    conv_id = data["id"]
    assert data["session_id"] == "test-client-session-777"
    assert len(data["messages"]) == 2

    # 2. Retrieve conversation (reload after refresh)
    get_res = await client.get(f"/api/v1/ai/conversations/{conv_id}")
    assert get_res.status_code == 200
    get_data = get_res.json()
    assert get_data["id"] == conv_id
    assert get_data["structured_context"]["travelers"] == 2

    # 3. List conversations
    list_res = await client.get("/api/v1/ai/conversations?session_id=test-client-session-777")
    assert list_res.status_code == 200
    items = list_res.json()
    assert len(items) >= 1
    assert any(i["id"] == conv_id for i in items)

    # 4. Send follow-up message
    msg_payload = {
        "content": "Add scenic route and avoid all tolls",
    }
    msg_res = await client.post(f"/api/v1/ai/conversations/{conv_id}/messages", json=msg_payload)
    assert msg_res.status_code == 200
    msg_data = msg_res.json()
    assert msg_data["updated_preferences"]["avoid_tolls"] is True
    assert msg_data["updated_preferences"]["prefer_scenic"] is True

    # 5. Delete conversation
    del_res = await client.delete(f"/api/v1/ai/conversations/{conv_id}")
    assert del_res.status_code == 204

    # 6. Verify 404 on deleted
    not_found_res = await client.get(f"/api/v1/ai/conversations/{conv_id}")
    assert not_found_res.status_code == 404
