from typing import List, Optional
from fastapi import APIRouter, Depends, status, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.ai.base import IAIProvider
from app.ai.factory import get_ai_provider
from app.ai.trip_schemas import (
    TripParseRequest,
    TripClarifyRequest,
    TripParseResponse,
)
from app.ai.trip_parser import NaturalLanguageTripParser
from app.ai.conversation_manager import ConversationManager
from app.schemas.conversation import (
    AIConversationCreate,
    AIConversationResponse,
    AIConversationListItem,
    SendMessageRequest,
    SendMessageResponse,
    AssistantChatRequest,
    AssistantChatResponse,
    ActionConfirmRequest,
)
from app.ai.travel_assistant import TravelAssistant

router = APIRouter()


@router.post(
    "/parse-trip",
    response_model=TripParseResponse,
    status_code=status.HTTP_200_OK,
    summary="Extract Structured Road-Trip Preferences from Natural Language",
    description="""
    Parses conversational road-trip descriptions into structured Wayven parameters.
    - Resolves Indian highway origin/destination hubs.
    - Identifies vehicle category (car/motorcycle), subtype, fuel type, tank capacity, passenger count, and room budget.
    - Identifies missing mandatory parameters and returns polite clarification questions instead of guessing.
    - Validates feasibility without generating route geometries or hotel prices using LLMs.
    """,
)
async def parse_trip_from_natural_language(
    request: TripParseRequest,
    ai_provider: IAIProvider = Depends(get_ai_provider),
) -> TripParseResponse:
    parser = NaturalLanguageTripParser(ai_provider=ai_provider)
    return await parser.parse_trip(
        user_prompt=request.user_prompt,
        context_preferences=request.context_preferences,
    )


@router.post(
    "/clarify-trip",
    response_model=TripParseResponse,
    status_code=status.HTTP_200_OK,
    summary="Update and Clarify Road-Trip Preferences with User Response",
    description="""
    Incorporates user answers to previous clarification questions while preserving
    all previously extracted road-trip preferences across conversational turns.
    """,
)
async def clarify_trip_preferences(
    request: TripClarifyRequest,
    ai_provider: IAIProvider = Depends(get_ai_provider),
) -> TripParseResponse:
    parser = NaturalLanguageTripParser(ai_provider=ai_provider)
    return await parser.clarify_trip(
        user_response=request.user_response,
        previous_preferences=request.previous_preferences,
    )


# ── Persistent Conversation Management Endpoints ─────────────────────────────

@router.post(
    "/conversations",
    response_model=AIConversationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Persistent AI Road-Trip Conversation",
    description="""
    Initializes a new persistent conversation session with structured context.
    - Supports anonymous session ownership safely via session_id.
    - Can be linked to an authenticated user_id or existing trip_id.
    - Stores structured trip context separately from conversational messages.
    """,
)
async def create_conversation(
    request: AIConversationCreate,
    db: AsyncSession = Depends(get_db),
    ai_provider: IAIProvider = Depends(get_ai_provider),
) -> AIConversationResponse:
    mgr = ConversationManager(ai_provider)
    conv = await mgr.create_conversation(
        db=db,
        session_id=request.session_id,
        user_id=request.user_id,
        trip_id=request.trip_id,
        title=request.title,
        initial_message=request.initial_message,
        initial_preferences=request.initial_preferences,
    )
    result = await mgr.get_conversation(db, conv.id)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to initialize conversation",
        )
    return result


@router.get(
    "/conversations",
    response_model=List[AIConversationListItem],
    status_code=status.HTTP_200_OK,
    summary="List Conversations for Session or User",
)
async def list_conversations(
    session_id: Optional[str] = Query(None, description="Client session ID"),
    user_id: Optional[str] = Query(None, description="Authenticated user ID"),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    ai_provider: IAIProvider = Depends(get_ai_provider),
) -> List[AIConversationListItem]:
    mgr = ConversationManager(ai_provider)
    return await mgr.list_conversations(db, session_id=session_id, user_id=user_id, limit=limit)


@router.get(
    "/conversations/{conversation_id}",
    response_model=AIConversationResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Conversation by ID (Reload on Page Refresh)",
    description="""
    Retrieves full conversation state including messages, structured context, and
    active narrative summary, allowing seamless hydration after a browser refresh.
    """,
)
async def get_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db),
    ai_provider: IAIProvider = Depends(get_ai_provider),
) -> AIConversationResponse:
    mgr = ConversationManager(ai_provider)
    conv = await mgr.get_conversation(db, conversation_id)
    if not conv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found or expired",
        )
    return conv


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=SendMessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Continue Conversation with New Message",
    description="""
    Appends a new user message, updates structured preferences, maintains a sliding
    recent-message window, and triggers automated summarization when threshold is reached.
    The actual trip database remains the source of truth.
    """,
)
async def send_conversation_message(
    conversation_id: str,
    request: SendMessageRequest,
    db: AsyncSession = Depends(get_db),
    ai_provider: IAIProvider = Depends(get_ai_provider),
) -> SendMessageResponse:
    mgr = ConversationManager(ai_provider)
    try:
        return await mgr.add_message_and_respond(
            db=db,
            conversation_id=conversation_id,
            content=request.content,
            preferences_override=request.preferences_override,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.delete(
    "/conversations/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Conversation and Associated History",
)
async def delete_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db),
    ai_provider: IAIProvider = Depends(get_ai_provider),
):
    mgr = ConversationManager(ai_provider)
    deleted = await mgr.delete_conversation(db, conversation_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    return None


@router.post(
    "/conversations/cleanup",
    status_code=status.HTTP_200_OK,
    summary="Trigger Cleanup of Expired Conversations",
)
async def cleanup_expired_conversations(
    db: AsyncSession = Depends(get_db),
    ai_provider: IAIProvider = Depends(get_ai_provider),
):
    mgr = ConversationManager(ai_provider)
    cleaned = await mgr.cleanup_expired(db)
    return {"cleaned_count": cleaned}


# ── AI Travel Assistant Endpoints ────────────────────────────────────────────

@router.post(
    "/conversations/{conversation_id}/assistant",
    response_model=AssistantChatResponse,
    status_code=status.HTTP_200_OK,
    summary="Chat with Wayven AI Travel Assistant",
    description="""
    Interact with the AI Travel Assistant about the currently selected trip.
    Supports itinerary explanation, package comparison, hotel comparison,
    previewing cheaper hotels, previewing pace changes, and proposal generation.
    Never modifies the trip without explicit user confirmation.
    """,
)
async def chat_with_travel_assistant(
    conversation_id: str,
    request: AssistantChatRequest,
    db: AsyncSession = Depends(get_db),
    ai_provider: IAIProvider = Depends(get_ai_provider),
) -> AssistantChatResponse:
    assistant = TravelAssistant(ai_provider)
    try:
        res = await assistant.handle_message(
            db=db,
            conversation_id=conversation_id,
            user_message=request.message,
            session_id=request.session_id,
            user_id=request.user_id,
        )
        return AssistantChatResponse(**res)
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post(
    "/actions/{proposal_id}/confirm",
    status_code=status.HTTP_200_OK,
    summary="Confirm and Execute Trip Action Proposal",
    description="""
    Confirms an unexpired action proposal (such as swapping a hotel or altering trip pace).
    Includes idempotency protection so duplicate confirmation calls return safely.
    """,
)
async def confirm_action_proposal(
    proposal_id: str,
    request: ActionConfirmRequest,
    db: AsyncSession = Depends(get_db),
    ai_provider: IAIProvider = Depends(get_ai_provider),
):
    assistant = TravelAssistant(ai_provider)
    try:
        return await assistant.confirm_action(
            db=db,
            proposal_id=proposal_id,
            session_id=request.session_id,
            user_id=request.user_id,
        )
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post(
    "/actions/{proposal_id}/reject",
    status_code=status.HTTP_200_OK,
    summary="Reject an Action Proposal",
    description="Rejects a pending proposal so it cannot be executed.",
)
async def reject_action_proposal(
    proposal_id: str,
    request: ActionConfirmRequest,
    db: AsyncSession = Depends(get_db),
    ai_provider: IAIProvider = Depends(get_ai_provider),
):
    assistant = TravelAssistant(ai_provider)
    try:
        return await assistant.reject_action(
            db=db,
            proposal_id=proposal_id,
            session_id=request.session_id,
            user_id=request.user_id,
        )
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

