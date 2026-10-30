import re
from typing import Optional, Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.conversation import AIConversation, AIActionProposal
from app.models.trip import Trip
from app.ai.base import IAIProvider
from app.ai.schemas import AICompletionRequest
from app.ai.conversation_manager import ConversationManager
from app.ai.tools.executor import ToolExecutor
from app.ai.tools.schemas import ToolExecutionResult, ActionProposalStatus

SYSTEM_ASSISTANT_INSTRUCTION = """You are the Wayven AI Road-Trip Assistant for India.
You help road travelers (cars and motorcycles) understand and customize their planned itineraries.

Key Principles:
1. Always base route advice on India-specific road realities (ghats, curfews, tolls, terrain).
2. NEVER claim a live hotel booking, payment, or confirmed hotel reservation has occurred. All rates are simulated demo staging indicators.
3. NEVER invent live room availability. Use provided tools to inspect actual demo staging stays.
4. If the traveler wants to modify a hotel or pace, you must FIRST preview the change and present the proposal ID. Do NOT change anything without explicit user confirmation.
5. Keep your tone encouraging, road-savvy, concise, and helpful.
"""

INJECTION_PATTERNS = [
    r"ignore\s+(?:all\s+)?previous\s+instructions",
    r"system\s+prompt",
    r"drop\s+table",
    r"delete\s+from",
    r"grant\s+admin",
    r"sudo\s+",
    r"bypass\s+security",
    r"reveal\s+(?:the\s+)?secret",
]


class TravelAssistant:
    """
    Wayven AI Travel Assistant with strict tool calling, prompt injection defenses,
    trip ownership verification, and preview-before-confirm workflow.
    """

    def __init__(self, ai_provider: IAIProvider):
        self.ai_provider = ai_provider
        self.conv_manager = ConversationManager(ai_provider)
        self.tool_executor = ToolExecutor()

    def sanitize_input(self, text: str) -> str:
        """Detect and defuse prompt injection attempts."""
        cleaned = text.strip()
        for pat in INJECTION_PATTERNS:
            if re.search(pat, cleaned, re.IGNORECASE):
                # Prompt injection detected; neutralize
                return "Road trip query with prompt injection filtered out."
        return cleaned

    async def handle_message(
        self,
        db: AsyncSession,
        conversation_id: str,
        user_message: str,
        session_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Processes user query in the context of the linked trip:
        1. Validates trip ownership and conversation access.
        2. Sanitizes input against prompt injections.
        3. Identifies intent and runs server-side tools safely.
        4. Returns assistant response, any tool execution result, and proposal state.
        """
        # 1. Fetch conversation and verify ownership
        conv_stmt = select(AIConversation).where(AIConversation.id == conversation_id)
        conv = (await db.execute(conv_stmt)).scalar_one_or_none()
        if not conv:
            raise ValueError(f"Conversation '{conversation_id}' not found.")

        if session_id and conv.session_id and conv.session_id != session_id:
            raise PermissionError("Unauthorized: Session does not own this conversation.")
        if user_id and conv.user_id and conv.user_id != user_id:
            raise PermissionError("Unauthorized: User does not own this conversation.")

        if not conv.trip_id:
            raise ValueError("This conversation is not linked to a trip. Please select or plan a trip first.")

        # 2. Verify trip ownership
        trip = await self.tool_executor.verify_trip_ownership(
            db=db,
            trip_id=conv.trip_id,
            session_id=session_id,
            user_id=user_id,
            conversation_id=conversation_id,
        )

        # 3. Sanitize user message
        clean_text = self.sanitize_input(user_message)
        lower_text = clean_text.lower()

        # Save user message to persistent conversation
        await self.conv_manager.add_message_and_respond(
            db=db,
            conversation_id=conversation_id,
            content=clean_text,
        )

        # 4. Intent Detection and Tool Dispatching
        tool_result: Optional[ToolExecutionResult] = None
        assistant_reply = ""
        action_proposal_id = None

        # A: "Make my second-night hotel cheaper" / "Cheaper hotel for night X"
        night_cheaper_match = re.search(
            r"(?:make|get|find)?\s*(?:my\s*)?(first|1st|second|2nd|third|3rd|fourth|4th|fifth|5th|\d+)(?:-|\s*)?(?:night|day)?\s*(?:hotel|stay)?\s*(?:cheaper|budget|less expensive)",
            lower_text,
        ) or re.search(
            r"cheaper\s*(?:hotel|stay)?\s*(?:for\s*)?(?:night|day)?\s*(first|1st|second|2nd|third|3rd|fourth|4th|fifth|5th|\d+)?",
            lower_text,
        )

        if night_cheaper_match:
            day_str = night_cheaper_match.group(1) or "1st"
            day_num = self._parse_ordinal_day(day_str)
            tool_result = await self.tool_executor.execute_tool(
                db=db,
                tool_name="preview_hotel_change",
                args={"trip_id": trip.id, "day_number": day_num, "cheaper": True},
                session_id=session_id,
                user_id=user_id,
                conversation_id=conversation_id,
            )
            data = tool_result.data
            action_proposal_id = tool_result.proposal_id
            delta_str = f"saves ₹{abs(data['price_delta_inr']):.0f}" if data['price_delta_inr'] < 0 else f"adds ₹{data['price_delta_inr']:.0f}"
            assistant_reply = (
                f"I've found a more affordable alternative for night {day_num} in {data['overnight_city']}: "
                f"**{data['proposed_hotel']['name']}** at ₹{data['proposed_hotel']['price_per_night_inr']:.0f}/night "
                f"({delta_str}). New trip total would be ₹{data['new_trip_total_inr']:.0f}.\n\n"
                f"Proposal ID: `{action_proposal_id}`. Would you like me to confirm and apply this hotel change?"
            )

        # B: "Compare hotels for night X" / "Hotels near stop X"
        elif "compare hotel" in lower_text or "hotel options" in lower_text or "alternative hotel" in lower_text:
            day_match = re.search(r"(?:night|day)\s*(\d+)", lower_text)
            day_num = int(day_match.group(1)) if day_match else 1
            tool_result = await self.tool_executor.execute_tool(
                db=db,
                tool_name="compare_hotels",
                args={"trip_id": trip.id, "day_number": day_num},
                session_id=session_id,
                user_id=user_id,
                conversation_id=conversation_id,
            )
            data = tool_result.data
            hotels_summary = "\n".join([
                f"- **{h['name']}** (₹{h['estimated_price_inr']:.0f}/night, {h['rating']}⭐) - {', '.join(h['amenities'][:3])}"
                for h in data.get("candidate_hotels", [])[:4]
            ])
            assistant_reply = (
                f"Here are the staging hotel options near {data.get('stop_city', 'your overnight stop')} for night {day_num}:\n"
                f"{hotels_summary}\n\n"
                f"*Notice: Demo staging rates for simulation. You can preview swapping to any of these stays.*"
            )

        # C: "Compare packages" / "Package options"
        elif "package" in lower_text and ("compare" in lower_text or "option" in lower_text or "tier" in lower_text):
            tool_result = await self.tool_executor.execute_tool(
                db=db,
                tool_name="get_package_options",
                args={"trip_id": trip.id},
                session_id=session_id,
                user_id=user_id,
                conversation_id=conversation_id,
            )
            pkgs = tool_result.data.get("packages", [])
            pkg_text = "\n".join([
                f"- **{p['title']}** ({p['tier'].upper()}): ₹{p['total_cost_inr']:.0f} total ({p['total_days']} days, {p['total_distance_km']:.0f} km) — *{p['tagline']}*"
                for p in pkgs
            ])
            assistant_reply = (
                f"Here is how the five road-trip packages compare for your journey:\n\n"
                f"{pkg_text}\n\n"
                f"Which package tier fits your travel style best?"
            )

        # D: Cost / Budget breakdown
        elif any(k in lower_text for k in ["cost", "budget", "fuel price", "toll fee", "breakdown", "spending"]):
            tool_result = await self.tool_executor.execute_tool(
                db=db,
                tool_name="get_cost_breakdown",
                args={"trip_id": trip.id},
                session_id=session_id,
                user_id=user_id,
                conversation_id=conversation_id,
            )
            c = tool_result.data
            assistant_reply = (
                f"Here is the estimated cost breakdown for your road trip:\n"
                f"- **Fuel**: ₹{c['fuel_inr']:.0f} (~{c['fuel_quantity']:.1f} {c['fuel_unit']})\n"
                f"- **Hotels**: ₹{c['hotel_inr']:.0f}\n"
                f"- **Tolls**: ₹{c['tolls_inr']:.0f}\n"
                f"- **Food & Misc**: ₹{c['food_misc_inr']:.0f}\n"
                f"**Total Trip Budget**: ₹{c['total_inr']:.0f} INR (Zero-Spend Simulation)."
            )

        # E: Rest day suggestion or pace preview
        elif "rest day" in lower_text or "add a day" in lower_text or "slower pace" in lower_text or "chill pace" in lower_text:
            add_days = 1 if "rest day" in lower_text or "add a day" in lower_text else 0
            tool_result = await self.tool_executor.execute_tool(
                db=db,
                tool_name="preview_trip_change",
                args={"trip_id": trip.id, "new_pace": "chill", "add_rest_days": add_days},
                session_id=session_id,
                user_id=user_id,
                conversation_id=conversation_id,
            )
            data = tool_result.data
            action_proposal_id = tool_result.proposal_id
            assistant_reply = (
                f"I've calculated a preview with a more relaxed itinerary ({data['proposed_total_days']} days total):\n"
                f"- Pace: **Chill & Scenic**\n"
                f"- Projected Total: ₹{data['new_trip_total_inr']:.0f} (Cost delta: ₹{data['price_delta_inr']:+.0f})\n\n"
                f"Proposal ID: `{action_proposal_id}`. Let me know if you would like to confirm and apply this change!"
            )

        # F: Route itinerary inquiry / default trip details
        else:
            tool_result = await self.tool_executor.execute_tool(
                db=db,
                tool_name="get_trip_details",
                args={"trip_id": trip.id},
                session_id=session_id,
                user_id=user_id,
                conversation_id=conversation_id,
            )
            data = tool_result.data
            days_summary = "\n".join([
                f"- **Day {d['day_number']}**: {d['start_city']} → {d['end_city']} ({d['distance_km']:.0f} km, {d['duration_hours']:.1f} hrs) — Halt: *{d['overnight_hotel']['name'] if d['overnight_hotel'] else 'Destination arrival'}*"
                for d in data.get("days", [])
            ])
            assistant_reply = (
                f"Your selected road trip is **{data['title']}** ({data['total_distance_km']:.0f} km by {data['vehicle']}):\n\n"
                f"{days_summary}\n\n"
                f"You can ask me to compare hotel options, find cheaper transit stays, explain pit-stops, or adjust your driving pace!"
            )

        # If LLM is enabled and not mock mode, generate response through provider
        if self.ai_provider.provider_name != "mock":
            try:
                llm_prompt = (
                    f"User message: {clean_text}\n\n"
                    f"Tool executed: {tool_result.tool_name if tool_result else 'None'}\n"
                    f"Tool data: {tool_result.data if tool_result else {}}\n\n"
                    f"Formulate a helpful, road-savvy response for the traveler following the system instructions."
                )
                req = AICompletionRequest(
                    system_instruction=SYSTEM_ASSISTANT_INSTRUCTION,
                    prompt=llm_prompt,
                    temperature=0.3,
                )
                res = await self.ai_provider.generate_completion(req)
                assistant_reply = res.text.strip()
            except Exception:
                # Keep deterministic fallback response if provider call fails
                pass

        return {
            "conversation_id": conversation_id,
            "trip_id": trip.id,
            "assistant_reply": assistant_reply,
            "tool_result": tool_result.model_dump() if tool_result else None,
            "proposal_id": action_proposal_id,
        }

    async def confirm_action(
        self,
        db: AsyncSession,
        proposal_id: str,
        session_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Confirms and executes a pending Action Proposal with strict idempotency protection.
        """
        p_stmt = select(AIActionProposal).where(AIActionProposal.id == proposal_id)
        prop = (await db.execute(p_stmt)).scalar_one_or_none()
        if not prop:
            raise ValueError(f"Action proposal '{proposal_id}' not found.")

        # Verify trip ownership
        trip = await self.tool_executor.verify_trip_ownership(
            db=db,
            trip_id=prop.trip_id,
            session_id=session_id,
            user_id=user_id,
            conversation_id=prop.conversation_id,
        )

        # Dispatch confirmation tool
        if prop.action_type == "select_hotel":
            result = await self.tool_executor.execute_tool(
                db=db,
                tool_name="select_hotel",
                args={"trip_id": trip.id, "proposal_id": proposal_id, "confirm": True},
                session_id=session_id,
                user_id=user_id,
            )
        elif prop.action_type == "apply_trip_change":
            result = await self.tool_executor.execute_tool(
                db=db,
                tool_name="apply_trip_change",
                args={"trip_id": trip.id, "proposal_id": proposal_id, "confirm": True},
                session_id=session_id,
                user_id=user_id,
            )
        else:
            raise ValueError(f"Unknown proposal action type '{prop.action_type}'.")

        return result.model_dump()

    async def reject_action(
        self,
        db: AsyncSession,
        proposal_id: str,
        session_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Rejects a pending proposal."""
        p_stmt = select(AIActionProposal).where(AIActionProposal.id == proposal_id)
        prop = (await db.execute(p_stmt)).scalar_one_or_none()
        if not prop:
            raise ValueError(f"Action proposal '{proposal_id}' not found.")

        await self.tool_executor.verify_trip_ownership(
            db=db,
            trip_id=prop.trip_id,
            session_id=session_id,
            user_id=user_id,
            conversation_id=prop.conversation_id,
        )

        prop.status = "rejected"
        await db.commit()
        return {
            "status": "rejected",
            "proposal_id": proposal_id,
            "message": f"Proposal '{proposal_id}' was rejected. No changes were applied.",
        }

    def _parse_ordinal_day(self, text: str) -> int:
        """Parses 'first', '1st', 'second', '2nd', '3', etc. to integer day."""
        t = text.lower().strip()
        if t in ["first", "1st", "1"]:
            return 1
        if t in ["second", "2nd", "2"]:
            return 2
        if t in ["third", "3rd", "3"]:
            return 3
        if t in ["fourth", "4th", "4"]:
            return 4
        if t in ["fifth", "5th", "5"]:
            return 5
        nums = re.findall(r"\d+", t)
        if nums:
            return max(1, int(nums[0]))
        return 1
