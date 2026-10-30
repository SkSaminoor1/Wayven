import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Any, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, func, desc

from app.core.config import settings
from app.models.conversation import (
    AIConversation,
    AIMessage,
    AIStructuredContext,
    AIConversationSummary,
)
from app.models.trip import Trip
from app.ai.base import IAIProvider
from app.ai.schemas import AICompletionRequest
from app.ai.trip_parser import NaturalLanguageTripParser
from app.ai.trip_schemas import (
    ExtractedTripPreferences,
    TripParseResponse,
    ParseStatus,
)
from app.schemas.conversation import (
    AIConversationResponse,
    AIConversationListItem,
    AIMessageResponse,
    SendMessageResponse,
)


def ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    """Ensure datetimes loaded from SQLite or Postgres are timezone-aware UTC."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


class ConversationManager:
    """
    Manages persistent AI conversations, structured context preservation,
    sliding recent-message windows, and automatic background summarization.
    
    The actual trip database remains the source of truth. Summaries strictly
    summarize conversational history and never overwrite selected packages,
    hotel choices, routes, or prices.
    """

    def __init__(self, ai_provider: IAIProvider):
        self.ai_provider = ai_provider
        self.trip_parser = NaturalLanguageTripParser(ai_provider)
        self.recent_window = settings.AI_RECENT_MESSAGES_WINDOW
        self.summary_threshold = settings.AI_SUMMARY_TRIGGER_THRESHOLD
        self.ttl_days = settings.AI_CONVERSATION_TTL_DAYS

    async def create_conversation(
        self,
        db: AsyncSession,
        session_id: Optional[str] = None,
        user_id: Optional[str] = None,
        trip_id: Optional[str] = None,
        title: Optional[str] = "Road Trip Consultation",
        initial_message: Optional[str] = None,
        initial_preferences: Optional[ExtractedTripPreferences] = None,
    ) -> AIConversation:
        """Create a new AI conversation record with structured context."""
        now = datetime.now(timezone.utc)
        expires = now + timedelta(days=self.ttl_days)
        actual_session_id = session_id or str(uuid.uuid4())

        # Verify trip_id exists if provided
        if trip_id:
            trip_stmt = select(Trip).where(Trip.id == trip_id)
            trip_res = await db.execute(trip_stmt)
            if not trip_res.scalar_one_or_none():
                trip_id = None

        conv = AIConversation(
            id=str(uuid.uuid4()),
            session_id=actual_session_id,
            user_id=user_id,
            trip_id=trip_id,
            title=title or "Road Trip Consultation",
            created_at=now,
            updated_at=now,
            expires_at=expires,
        )
        db.add(conv)
        await db.flush()

        # Initialize structured context
        init_pref_dict = initial_preferences.model_dump() if initial_preferences else {}
        if init_pref_dict.get("start_date") and hasattr(init_pref_dict["start_date"], "isoformat"):
            init_pref_dict["start_date"] = init_pref_dict["start_date"].isoformat()

        ctx = AIStructuredContext(
            id=str(uuid.uuid4()),
            conversation_id=conv.id,
            preferences=init_pref_dict,
            created_at=now,
            updated_at=now,
        )
        db.add(ctx)
        await db.flush()

        # Handle optional initial message
        if initial_message and initial_message.strip():
            user_msg = AIMessage(
                id=str(uuid.uuid4()),
                conversation_id=conv.id,
                role="user",
                content=initial_message.strip(),
                created_at=now,
            )
            db.add(user_msg)

            parse_res = await self.trip_parser.parse_trip(
                user_prompt=initial_message.strip(),
                context_preferences=initial_preferences,
            )

            new_pref_dict = parse_res.extracted_preferences.model_dump()
            if new_pref_dict.get("start_date") and hasattr(new_pref_dict["start_date"], "isoformat"):
                new_pref_dict["start_date"] = new_pref_dict["start_date"].isoformat()
            ctx.preferences = new_pref_dict
            if parse_res.structured_plan_request:
                ctx.last_plan_request = parse_res.structured_plan_request.model_dump()

            bot_reply = self._generate_assistant_reply(parse_res)
            assistant_msg = AIMessage(
                id=str(uuid.uuid4()),
                conversation_id=conv.id,
                role="assistant",
                content=bot_reply,
                extracted_data=new_pref_dict,
                created_at=now + timedelta(milliseconds=100),
            )
            db.add(assistant_msg)

        await db.commit()
        return conv

    async def get_conversation(
        self,
        db: AsyncSession,
        conversation_id: str,
    ) -> Optional[AIConversationResponse]:
        """Reload conversation after page refresh with messages, structured context, and active summary."""
        stmt = select(AIConversation).where(AIConversation.id == conversation_id)
        res = await db.execute(stmt)
        conv = res.scalar_one_or_none()
        if not conv:
            return None

        # Check expiration safely
        now = datetime.now(timezone.utc)
        if conv.expires_at and ensure_utc(conv.expires_at) < now:
            return None

        # Fetch messages directly from DB
        msgs_stmt = (
            select(AIMessage)
            .where(AIMessage.conversation_id == conv.id)
            .order_by(AIMessage.created_at.asc())
        )
        msgs_res = await db.execute(msgs_stmt)
        all_messages = msgs_res.scalars().all()

        msg_responses = [
            AIMessageResponse(
                id=m.id,
                conversation_id=m.conversation_id,
                role=m.role,
                content=m.content,
                extracted_data=m.extracted_data,
                created_at=ensure_utc(m.created_at),
            )
            for m in all_messages
        ]

        # Fetch structured context
        ctx_stmt = select(AIStructuredContext).where(AIStructuredContext.conversation_id == conv.id)
        ctx_res = await db.execute(ctx_stmt)
        ctx = ctx_res.scalar_one_or_none()

        prefs = None
        if ctx and ctx.preferences:
            try:
                prefs = ExtractedTripPreferences(**ctx.preferences)
            except Exception:
                pass

        # Fetch latest summary
        summ_stmt = (
            select(AIConversationSummary)
            .where(AIConversationSummary.conversation_id == conv.id)
            .order_by(AIConversationSummary.created_at.desc())
        )
        summ_res = await db.execute(summ_stmt)
        latest_summary = summ_res.scalars().first()
        active_summary = latest_summary.summary_text if latest_summary else None

        return AIConversationResponse(
            id=conv.id,
            session_id=conv.session_id,
            user_id=conv.user_id,
            trip_id=conv.trip_id,
            title=conv.title,
            is_archived=conv.is_archived,
            created_at=ensure_utc(conv.created_at),
            updated_at=ensure_utc(conv.updated_at),
            expires_at=ensure_utc(conv.expires_at),
            messages=msg_responses,
            structured_context=prefs,
            active_summary=active_summary,
        )

    async def list_conversations(
        self,
        db: AsyncSession,
        session_id: Optional[str] = None,
        user_id: Optional[str] = None,
        limit: int = 20,
    ) -> List[AIConversationListItem]:
        """List active conversations for a session or user."""
        stmt = select(AIConversation).where(AIConversation.is_archived.is_(False))

        if user_id:
            stmt = stmt.where(AIConversation.user_id == user_id)
        elif session_id:
            stmt = stmt.where(AIConversation.session_id == session_id)
        else:
            return []

        # Filter out expired
        now = datetime.now(timezone.utc)
        stmt = stmt.where(
            (AIConversation.expires_at.is_(None)) | (AIConversation.expires_at > now)
        )
        stmt = stmt.order_by(desc(AIConversation.updated_at)).limit(limit)

        res = await db.execute(stmt)
        convs = res.scalars().all()

        items = []
        for c in convs:
            cnt_stmt = select(func.count(AIMessage.id)).where(AIMessage.conversation_id == c.id)
            cnt = (await db.execute(cnt_stmt)).scalar() or 0

            items.append(
                AIConversationListItem(
                    id=c.id,
                    session_id=c.session_id,
                    user_id=c.user_id,
                    trip_id=c.trip_id,
                    title=c.title,
                    message_count=cnt,
                    has_trip=c.trip_id is not None,
                    created_at=ensure_utc(c.created_at),
                    updated_at=ensure_utc(c.updated_at),
                    expires_at=ensure_utc(c.expires_at),
                    is_archived=c.is_archived,
                )
            )
        return items

    async def add_message_and_respond(
        self,
        db: AsyncSession,
        conversation_id: str,
        content: str,
        preferences_override: Optional[Dict[str, Any]] = None,
    ) -> SendMessageResponse:
        """
        Process a user message:
        1. Maintain sliding message window (never send entire unbounded history to LLM).
        2. Merge preferences without overwriting verified actual trip database fields.
        3. Trigger summarization for older messages if threshold is reached.
        """
        stmt = select(AIConversation).where(AIConversation.id == conversation_id)
        res = await db.execute(stmt)
        conv = res.scalar_one_or_none()
        if not conv:
            raise ValueError(f"Conversation {conversation_id} not found.")

        now = datetime.now(timezone.utc)
        # Check expiration safely
        if conv.expires_at and ensure_utc(conv.expires_at) < now:
            raise ValueError(f"Conversation {conversation_id} has expired.")

        # Refresh expiration TTL on activity
        conv.updated_at = now
        conv.expires_at = now + timedelta(days=self.ttl_days)

        # 1. Add user message
        user_msg = AIMessage(
            id=str(uuid.uuid4()),
            conversation_id=conv.id,
            role="user",
            content=content.strip(),
            created_at=now,
        )
        db.add(user_msg)
        await db.flush()

        # 2. Get current structured context preferences
        ctx_stmt = select(AIStructuredContext).where(AIStructuredContext.conversation_id == conv.id)
        ctx_res = await db.execute(ctx_stmt)
        ctx = ctx_res.scalar_one_or_none()

        current_prefs: Optional[ExtractedTripPreferences] = None
        if ctx and ctx.preferences:
            try:
                current_prefs = ExtractedTripPreferences(**ctx.preferences)
            except Exception:
                current_prefs = None

        # Apply any manual overrides if submitted by user
        if preferences_override and current_prefs:
            cur_dict = current_prefs.model_dump()
            cur_dict.update({k: v for k, v in preferences_override.items() if v is not None})
            current_prefs = ExtractedTripPreferences(**cur_dict)

        # 3. Parse user message preserving structured preferences
        parse_res = await self.trip_parser.parse_trip(
            user_prompt=content.strip(),
            context_preferences=current_prefs,
        )

        # 4. Save updated structured context
        new_pref_dict = parse_res.extracted_preferences.model_dump()
        if new_pref_dict.get("start_date") and hasattr(new_pref_dict["start_date"], "isoformat"):
            new_pref_dict["start_date"] = new_pref_dict["start_date"].isoformat()

        if ctx:
            ctx.preferences = new_pref_dict
            ctx.updated_at = now
            if parse_res.structured_plan_request:
                ctx.last_plan_request = parse_res.structured_plan_request.model_dump()
        else:
            ctx = AIStructuredContext(
                id=str(uuid.uuid4()),
                conversation_id=conv.id,
                preferences=new_pref_dict,
                created_at=now,
                updated_at=now,
            )
            db.add(ctx)

        # 5. Formulate assistant response
        bot_reply = self._generate_assistant_reply(parse_res)
        assistant_msg = AIMessage(
            id=str(uuid.uuid4()),
            conversation_id=conv.id,
            role="assistant",
            content=bot_reply,
            extracted_data=new_pref_dict,
            created_at=now + timedelta(milliseconds=100),
        )
        db.add(assistant_msg)
        await db.flush()

        # 6. Check if summarization is needed (messages count >= threshold)
        cnt_stmt = select(func.count(AIMessage.id)).where(AIMessage.conversation_id == conv.id)
        all_messages_count = (await db.execute(cnt_stmt)).scalar() or 0
        summary_created = False
        if all_messages_count >= self.summary_threshold:
            summary_created = await self._summarize_older_messages_if_needed(db, conv)

        await db.commit()

        return SendMessageResponse(
            user_message=AIMessageResponse(
                id=user_msg.id,
                conversation_id=user_msg.conversation_id,
                role=user_msg.role,
                content=user_msg.content,
                extracted_data=user_msg.extracted_data,
                created_at=ensure_utc(user_msg.created_at),
            ),
            assistant_message=AIMessageResponse(
                id=assistant_msg.id,
                conversation_id=assistant_msg.conversation_id,
                role=assistant_msg.role,
                content=assistant_msg.content,
                extracted_data=assistant_msg.extracted_data,
                created_at=ensure_utc(assistant_msg.created_at),
            ),
            updated_preferences=parse_res.extracted_preferences,
            status=parse_res.status,
            missing_fields=parse_res.missing_fields,
            assumptions=parse_res.assumptions,
            clarification_questions=parse_res.clarification_questions,
            ready_for_generation=parse_res.ready_for_generation,
            summary_created=summary_created,
        )

    async def _summarize_older_messages_if_needed(
        self,
        db: AsyncSession,
        conv: AIConversation,
    ) -> bool:
        """
        Summarizes older messages that fall outside the recent-message window.
        Avoids sending entire unbounded conversation histories to the LLM.
        """
        stmt = (
            select(AIMessage)
            .where(AIMessage.conversation_id == conv.id)
            .order_by(AIMessage.created_at.asc())
        )
        res = await db.execute(stmt)
        messages = res.scalars().all()

        if len(messages) <= self.recent_window:
            return False

        # Older messages outside recent window
        older_msgs = messages[: len(messages) - self.recent_window]
        if not older_msgs:
            return False

        last_cutoff = older_msgs[-1].id

        convo_text = "\n".join([f"{m.role.upper()}: {m.content}" for m in older_msgs])

        if self.ai_provider.provider_name == "mock":
            summary_text = (
                f"Traveler discussed trip preferences across {len(older_msgs)} previous messages, "
                f"focusing on road corridors, vehicle suitability, and staging stops."
            )
        else:
            try:
                req = AICompletionRequest(
                    system_instruction=(
                        "Summarize the key traveler preferences and constraints discussed in these "
                        "road trip consultation messages in 2-3 concise sentences. Focus on locations, "
                        "vehicle, passenger count, pace, and dates. Do not invent route geometry or hotel bookings."
                    ),
                    prompt=f"Conversation turns to summarize:\n{convo_text}",
                    temperature=0.2,
                )
                ai_res = await self.ai_provider.generate_completion(req)
                summary_text = ai_res.text.strip()
            except Exception:
                summary_text = f"Consultation history covering {len(older_msgs)} messages."

        summary_rec = AIConversationSummary(
            id=str(uuid.uuid4()),
            conversation_id=conv.id,
            summary_text=summary_text,
            cutoff_message_id=last_cutoff,
            messages_summarized_count=len(older_msgs),
            created_at=datetime.now(timezone.utc),
        )
        db.add(summary_rec)
        await db.flush()
        return True

    def get_llm_prompt_history(
        self,
        messages: List[AIMessage],
        active_summary: Optional[str] = None,
    ) -> List[Dict[str, str]]:
        """
        Constructs the sliding-window message payload for LLM completion.
        Includes active summary of older context plus recent window messages only.
        """
        payload: List[Dict[str, str]] = []
        if active_summary:
            payload.append({
                "role": "system",
                "content": f"Prior conversation summary: {active_summary}",
            })

        recent = messages[-self.recent_window :] if len(messages) > self.recent_window else messages
        for m in recent:
            payload.append({
                "role": m.role,
                "content": m.content,
            })
        return payload

    async def delete_conversation(self, db: AsyncSession, conversation_id: str) -> bool:
        """Delete an AI conversation and its cascade children."""
        stmt = select(AIConversation).where(AIConversation.id == conversation_id)
        res = await db.execute(stmt)
        conv = res.scalar_one_or_none()
        if not conv:
            return False

        await db.delete(conv)
        await db.commit()
        return True

    async def cleanup_expired(self, db: AsyncSession) -> int:
        """Removes expired conversations."""
        now = datetime.now(timezone.utc)
        stmt = delete(AIConversation).where(
            AIConversation.expires_at.is_not(None),
            AIConversation.expires_at < now,
        )
        res = await db.execute(stmt)
        await db.commit()
        return res.rowcount or 0

    def _generate_assistant_reply(self, parse_res: TripParseResponse) -> str:
        """Construct a polite assistant reply based on parsing status."""
        prefs = parse_res.extracted_preferences

        if parse_res.status == ParseStatus.COMPLETE:
            orig = prefs.origin.name if prefs.origin else "Origin"
            dest = prefs.destination.name if prefs.destination else "Destination"
            cat = prefs.vehicle_category or "vehicle"
            return (
                f"I've got your road trip planned from {orig} to {dest} by {cat}! "
                f"All details are extracted. Review the parameters below and confirm whenever you're ready."
            )

        if parse_res.status == ParseStatus.NEEDS_CLARIFICATION:
            if parse_res.clarification_questions:
                q = parse_res.clarification_questions[0]
                return f"I'm shaping your road trip! {q.question}"
            return "I need a couple more details to plan the exact highway corridor. Could you clarify your destination or vehicle?"

        return "I noticed an issue with the route coordinates or dates. Please check the values below."
