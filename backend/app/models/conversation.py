import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional
from sqlalchemy import (
    Column,
    String,
    Integer,
    Boolean,
    DateTime,
    ForeignKey,
    JSON,
    Text,
)
from sqlalchemy.orm import relationship
from app.core.database import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


class AIConversation(Base):
    __tablename__ = "ai_conversations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    # Anonymous session token or client identifier
    session_id = Column(String(100), nullable=False, index=True)
    # Optional authenticated user identifier
    user_id = Column(String(100), nullable=True, index=True)
    # Optional link to an existing trip in the trip database
    trip_id = Column(String(36), ForeignKey("trips.id", ondelete="SET NULL"), nullable=True, index=True)
    
    title = Column(String(255), nullable=False, default="Road Trip Consultation")
    is_archived = Column(Boolean, nullable=False, default=False)
    
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    expires_at = Column(DateTime(timezone=True), nullable=True, index=True)

    # Relationships
    messages = relationship(
        "AIMessage",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="AIMessage.created_at",
    )
    structured_context = relationship(
        "AIStructuredContext",
        back_populates="conversation",
        uselist=False,
        cascade="all, delete-orphan",
    )
    summaries = relationship(
        "AIConversationSummary",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="AIConversationSummary.created_at",
    )
    trip = relationship("Trip", foreign_keys=[trip_id])


class AIMessage(Base):
    __tablename__ = "ai_messages"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    conversation_id = Column(
        String(36),
        ForeignKey("ai_conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role = Column(String(20), nullable=False)  # "user", "assistant", "system"
    content = Column(Text, nullable=False)
    extracted_data = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    conversation = relationship("AIConversation", back_populates="messages")


class AIStructuredContext(Base):
    """
    Stores structured trip preferences separately from conversational text.
    The actual trip database remains the source of truth; this context maintains
    the active preference extraction state across conversation turns.
    """
    __tablename__ = "ai_structured_contexts"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    conversation_id = Column(
        String(36),
        ForeignKey("ai_conversations.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    # Serialized ExtractedTripPreferences dictionary
    preferences = Column(JSON, nullable=False, default=dict)
    # Serialized TripPlanRequest dictionary if ready
    last_plan_request = Column(JSON, nullable=True)
    
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    conversation = relationship("AIConversation", back_populates="structured_context")


class AIConversationSummary(Base):
    """
    Condenses older conversation turns to avoid sending full history to LLM.
    Summaries never overwrite selected packages, hotel choices, routes, or prices.
    """
    __tablename__ = "ai_conversation_summaries"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    conversation_id = Column(
        String(36),
        ForeignKey("ai_conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    summary_text = Column(Text, nullable=False)
    cutoff_message_id = Column(String(36), nullable=True)
    messages_summarized_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    conversation = relationship("AIConversation", back_populates="summaries")
