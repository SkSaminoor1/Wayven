from datetime import datetime, date
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict
from app.ai.trip_schemas import ExtractedTripPreferences, ClarificationQuestion, ParseStatus


class MessageRole(str):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class AIMessageBase(BaseModel):
    role: str = Field(..., description="Role: 'user', 'assistant', or 'system'")
    content: str = Field(..., min_length=1, description="Message text content")
    extracted_data: Optional[Dict[str, Any]] = Field(default=None, description="Optional structured extracted preferences")


class AIMessageCreate(AIMessageBase):
    pass


class AIMessageResponse(AIMessageBase):
    id: str
    conversation_id: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class AIConversationCreate(BaseModel):
    session_id: Optional[str] = Field(default=None, description="Anonymous session UUID or client token")
    user_id: Optional[str] = Field(default=None, description="Optional authenticated user ID")
    trip_id: Optional[str] = Field(default=None, description="Optional foreign key to Trip table")
    title: Optional[str] = Field(default="Road Trip Consultation")
    initial_message: Optional[str] = Field(default=None, description="Optional first user message")
    initial_preferences: Optional[ExtractedTripPreferences] = None


class AIConversationListItem(BaseModel):
    id: str
    session_id: str
    user_id: Optional[str] = None
    trip_id: Optional[str] = None
    title: str
    message_count: int = 0
    has_trip: bool = False
    created_at: datetime
    updated_at: datetime
    expires_at: Optional[datetime] = None
    is_archived: bool = False
    model_config = ConfigDict(from_attributes=True)


class AIConversationResponse(BaseModel):
    id: str
    session_id: str
    user_id: Optional[str] = None
    trip_id: Optional[str] = None
    title: str
    is_archived: bool = False
    created_at: datetime
    updated_at: datetime
    expires_at: Optional[datetime] = None
    messages: List[AIMessageResponse] = Field(default_factory=list)
    structured_context: Optional[ExtractedTripPreferences] = None
    active_summary: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)



class SendMessageRequest(BaseModel):
    content: str = Field(..., min_length=1, description="User message text")
    preferences_override: Optional[Dict[str, Any]] = Field(
        default=None, description="Optional user edits to extracted preferences"
    )


class SendMessageResponse(BaseModel):
    user_message: AIMessageResponse
    assistant_message: AIMessageResponse
    updated_preferences: ExtractedTripPreferences
    status: ParseStatus
    missing_fields: List[str] = Field(default_factory=list)
    assumptions: List[str] = Field(default_factory=list)
    clarification_questions: List[ClarificationQuestion] = Field(default_factory=list)
    ready_for_generation: bool = False
    summary_created: bool = False


class AssistantChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="Message directed to the AI Travel Assistant")
    session_id: Optional[str] = Field(default=None, description="Optional client session ID")
    user_id: Optional[str] = Field(default=None, description="Optional authenticated user ID")


class AssistantChatResponse(BaseModel):
    conversation_id: str
    trip_id: str
    assistant_reply: str
    tool_result: Optional[Dict[str, Any]] = None
    proposal_id: Optional[str] = None


class ActionConfirmRequest(BaseModel):
    session_id: Optional[str] = Field(default=None, description="Optional client session ID")
    user_id: Optional[str] = Field(default=None, description="Optional authenticated user ID")

