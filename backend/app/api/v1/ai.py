from fastapi import APIRouter, Depends, status
from app.ai.base import IAIProvider
from app.ai.factory import get_ai_provider
from app.ai.trip_schemas import (
    TripParseRequest,
    TripClarifyRequest,
    TripParseResponse,
)
from app.ai.trip_parser import NaturalLanguageTripParser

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

