from typing import Dict, Any, Type
from pydantic import BaseModel
from app.ai.tools.schemas import (
    ToolCategory,
    GetTripDetailsArgs,
    GetPackageOptionsArgs,
    CompareHotelsArgs,
    GetCostBreakdownArgs,
    PreviewHotelChangeArgs,
    PreviewTripChangeArgs,
    SelectHotelArgs,
    ApplyTripChangeArgs,
)


class ToolDefinition(BaseModel):
    name: str
    category: ToolCategory
    description: str
    args_schema: Type[BaseModel]
    requires_confirmation: bool = False


# ── Server-Side Strict Tool Registry ─────────────────────────────────────────

TOOL_REGISTRY: Dict[str, ToolDefinition] = {
    # 1. Read-Only Tools
    "get_trip_details": ToolDefinition(
        name="get_trip_details",
        category=ToolCategory.READ_ONLY,
        description="Retrieve comprehensive details of the selected trip including corridor, daily segments, and overnight halts.",
        args_schema=GetTripDetailsArgs,
        requires_confirmation=False,
    ),
    "get_package_options": ToolDefinition(
        name="get_package_options",
        category=ToolCategory.READ_ONLY,
        description="Compare the five curated road-trip package options (Budget, Balanced, Comfort, Scenic, Flexible) for this trip.",
        args_schema=GetPackageOptionsArgs,
        requires_confirmation=False,
    ),
    "compare_hotels": ToolDefinition(
        name="compare_hotels",
        category=ToolCategory.READ_ONLY,
        description="Compare alternative staging hotels and amenities near a specific itinerary overnight stop.",
        args_schema=CompareHotelsArgs,
        requires_confirmation=False,
    ),
    "get_cost_breakdown": ToolDefinition(
        name="get_cost_breakdown",
        category=ToolCategory.READ_ONLY,
        description="Retrieve the detailed cost breakdown (fuel, tolls, hotel, food, total cost per traveler).",
        args_schema=GetCostBreakdownArgs,
        requires_confirmation=False,
    ),

    # 2. Preview Tools
    "preview_hotel_change": ToolDefinition(
        name="preview_hotel_change",
        category=ToolCategory.PREVIEW,
        description="Preview swapping a hotel at an overnight stop (e.g. for a cheaper alternative). Returns cost delta and proposal ID without mutating trip.",
        args_schema=PreviewHotelChangeArgs,
        requires_confirmation=False,
    ),
    "preview_trip_change": ToolDefinition(
        name="preview_trip_change",
        category=ToolCategory.PREVIEW,
        description="Preview changing driving pace, scenic preference, toll preference, or adding rest days. Returns delta without mutating trip.",
        args_schema=PreviewTripChangeArgs,
        requires_confirmation=False,
    ),

    # 3. Confirmation-Required Tools
    "select_hotel": ToolDefinition(
        name="select_hotel",
        category=ToolCategory.CONFIRMATION_REQUIRED,
        description="Confirm and apply a previously previewed hotel change proposal to the trip. Requires explicit user confirmation.",
        args_schema=SelectHotelArgs,
        requires_confirmation=True,
    ),
    "apply_trip_change": ToolDefinition(
        name="apply_trip_change",
        category=ToolCategory.CONFIRMATION_REQUIRED,
        description="Confirm and apply a previously previewed trip pace or rest day change proposal. Requires explicit user confirmation.",
        args_schema=ApplyTripChangeArgs,
        requires_confirmation=True,
    ),
}


def is_allowed_tool(name: str) -> bool:
    return name in TOOL_REGISTRY


def get_tool_definition(name: str) -> ToolDefinition:
    if name not in TOOL_REGISTRY:
        raise ValueError(f"Unauthorized tool execution: '{name}' is not in the allowed server-side registry.")
    return TOOL_REGISTRY[name]

