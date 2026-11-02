import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.trip import Trip, ItineraryDayModel, StagingHotelModel, TripCostModel
from app.models.conversation import AIConversation, AIActionProposal
from app.ai.tools.registry import get_tool_definition
from app.ai.tools.schemas import (
    ToolCategory,
    ToolExecutionResult,
    GetTripDetailsArgs,
    GetPackageOptionsArgs,
    CompareHotelsArgs,
    GetCostBreakdownArgs,
    PreviewHotelChangeArgs,
    PreviewTripChangeArgs,
    SelectHotelArgs,
    ApplyTripChangeArgs,
)
from app.providers.hotel_mock import MockHotelProvider
from app.providers.route_mock import MockRouteProvider
from app.engine.planner import TripPlanner
from app.engine.package_generator import PackageGenerator
from app.engine.cost_estimator import CostEstimator
from app.schemas.trip import TripPlanRequest, GeoPoint, VehicleProfile, TripPreferences, TravelPace
from app.schemas.hotel import HotelStay


def ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


class ToolExecutor:
    """
    Executes tools safely with strict server-side validation:
    1. Trip ownership validation before every operation.
    2. Zero direct database access given to LLM.
    3. Action proposal generation with 15-minute expiration TTL.
    4. Idempotency protection for confirmation-required actions.
    5. Preserves existing deterministic route and cost logic.
    """

    def __init__(self, hotel_provider: Optional[MockHotelProvider] = None):
        self.hotel_provider = hotel_provider or MockHotelProvider()
        self.route_provider = MockRouteProvider()
        self.planner = TripPlanner(route_provider=self.route_provider, hotel_provider=self.hotel_provider)
        self.package_generator = PackageGenerator(planner=self.planner)
        self.proposal_ttl_minutes = 15

    async def verify_trip_ownership(
        self,
        db: AsyncSession,
        trip_id: str,
        session_id: Optional[str] = None,
        user_id: Optional[str] = None,
        conversation_id: Optional[str] = None,
    ) -> Trip:
        """
        Verify that the requesting session or user is authorized to access or mutate this trip.
        If a conversation is linked to another session/user, access is strictly forbidden.
        """
        stmt = (
            select(Trip)
            .where(Trip.id == trip_id)
            .options(
                selectinload(Trip.days).selectinload(ItineraryDayModel.stops),
                selectinload(Trip.days).selectinload(ItineraryDayModel.hotel),
                selectinload(Trip.cost),
            )
        )
        res = await db.execute(stmt)
        trip = res.scalar_one_or_none()
        if not trip:
            raise ValueError(f"Trip with ID '{trip_id}' not found.")

        # Check if conversation is provided, verify session/user match
        if conversation_id:
            conv_stmt = select(AIConversation).where(AIConversation.id == conversation_id)
            conv_res = await db.execute(conv_stmt)
            conv = conv_res.scalar_one_or_none()
            if conv:
                if session_id and conv.session_id and conv.session_id != session_id:
                    raise PermissionError(f"Unauthorized: Session '{session_id}' does not own conversation '{conversation_id}'.")
                if user_id and conv.user_id and conv.user_id != user_id:
                    raise PermissionError(f"Unauthorized: User '{user_id}' does not own conversation '{conversation_id}'.")
                # If conversation is tied to a specific trip, verify match
                if conv.trip_id and conv.trip_id != trip_id:
                    raise PermissionError(f"Unauthorized: Conversation '{conversation_id}' is bound to trip '{conv.trip_id}', not '{trip_id}'.")

        # If conversation is not provided directly, verify if this trip is bound to a different session
        if session_id or user_id:
            trip_convs_stmt = select(AIConversation).where(AIConversation.trip_id == trip_id)
            trip_convs = (await db.execute(trip_convs_stmt)).scalars().all()
            for c in trip_convs:
                if user_id and c.user_id and c.user_id != user_id:
                    raise PermissionError(f"Unauthorized: Trip '{trip_id}' is owned by another user.")
                if session_id and c.session_id and c.session_id != session_id and not c.user_id:
                    raise PermissionError(f"Unauthorized: Trip '{trip_id}' is owned by another session.")

        return trip

    async def execute_tool(
        self,
        db: AsyncSession,
        tool_name: str,
        args: Dict[str, Any],
        session_id: Optional[str] = None,
        user_id: Optional[str] = None,
        conversation_id: Optional[str] = None,
    ) -> ToolExecutionResult:
        """Strict server-side dispatcher with argument validation and security rules."""
        tool_def = get_tool_definition(tool_name)

        # 1. Validate arguments using Pydantic schema
        try:
            validated_args = tool_def.args_schema(**args)
        except Exception as e:
            raise ValueError(f"Invalid arguments for tool '{tool_name}': {str(e)}")

        # 2. Extract trip_id and verify ownership
        trip_id = getattr(validated_args, "trip_id", None)
        if not trip_id:
            raise ValueError(f"Missing mandatory trip_id for tool '{tool_name}'.")

        trip = await self.verify_trip_ownership(
            db=db,
            trip_id=trip_id,
            session_id=session_id,
            user_id=user_id,
            conversation_id=conversation_id,
        )

        # 3. Dispatch to appropriate tool handler
        if tool_name == "get_trip_details":
            return await self._get_trip_details(trip)
        elif tool_name == "get_package_options":
            return await self._get_package_options(trip)
        elif tool_name == "compare_hotels":
            return await self._compare_hotels(trip, validated_args)  # type: ignore
        elif tool_name == "get_cost_breakdown":
            return await self._get_cost_breakdown(trip)
        elif tool_name == "preview_hotel_change":
            return await self._preview_hotel_change(db, trip, validated_args, conversation_id)  # type: ignore
        elif tool_name == "preview_trip_change":
            return await self._preview_trip_change(db, trip, validated_args, conversation_id)  # type: ignore
        elif tool_name == "select_hotel":
            return await self._select_hotel(db, trip, validated_args)  # type: ignore
        elif tool_name == "apply_trip_change":
            return await self._apply_trip_change(db, trip, validated_args)  # type: ignore

        raise ValueError(f"Unhandled tool '{tool_name}' in execution registry.")

    # ── Read-Only Implementations ────────────────────────────────────────────

    async def _get_trip_details(self, trip: Trip) -> ToolExecutionResult:
        days_data = []
        for d in trip.days:
            hotel_data = None
            if d.hotel:
                hotel_data = {
                    "hotel_id": d.hotel.hotel_id,
                    "name": d.hotel.name,
                    "city": d.hotel.city,
                    "estimated_price_inr": d.hotel.estimated_price_inr,
                    "rating": d.hotel.rating,
                    "has_secured_parking": d.hotel.has_secured_parking,
                    "is_bike_friendly": d.hotel.is_bike_friendly,
                    "amenities": d.hotel.amenities or [],
                }

            days_data.append({
                "day_number": d.day_number,
                "date": d.date_str,
                "start_city": d.start_city,
                "end_city": d.end_city,
                "distance_km": d.distance_km,
                "duration_hours": d.duration_hours,
                "summary": d.summary,
                "overnight_hotel": hotel_data,
                "stops_count": len(d.stops),
            })

        cost_data = None
        if trip.cost:
            cost_data = {
                "fuel_inr": trip.cost.fuel_inr,
                "tolls_inr": trip.cost.tolls_inr,
                "hotel_inr": trip.cost.hotel_inr,
                "food_misc_inr": trip.cost.food_misc_inr,
                "total_inr": trip.cost.total_inr,
                "currency": "INR",
            }

        return ToolExecutionResult(
            tool_name="get_trip_details",
            category=ToolCategory.READ_ONLY,
            success=True,
            data={
                "trip_id": trip.id,
                "title": trip.title,
                "origin": trip.origin_name,
                "destination": trip.destination_name,
                "vehicle": f"{trip.vehicle_subtype} {trip.vehicle_category}",
                "fuel_type": trip.fuel_type,
                "travel_pace": trip.travel_pace,
                "total_days": trip.total_days,
                "total_distance_km": trip.total_distance_km,
                "total_duration_hours": trip.total_duration_hours,
                "days": days_data,
                "cost_summary": cost_data,
            },
        )

    async def _get_package_options(self, trip: Trip) -> ToolExecutionResult:
        # Reconstruct base TripPlanRequest from trip model
        origin_pt = GeoPoint(lat=trip.origin_lat, lng=trip.origin_lng, name=trip.origin_name)
        dest_pt = GeoPoint(lat=trip.destination_lat, lng=trip.destination_lng, name=trip.destination_name)
        v_profile = VehicleProfile.default_for(trip.vehicle_category, trip.vehicle_subtype)
        prefs = TripPreferences(pace=TravelPace(trip.travel_pace))

        plan_req = TripPlanRequest(
            origin=origin_pt,
            destination=dest_pt,
            vehicle=v_profile,
            preferences=prefs,
        )

        packages_resp = await self.package_generator.generate_packages(plan_req)

        pkg_summaries = []
        for p in packages_resp.packages:
            pkg_summaries.append({
                "package_id": p.package_id,
                "tier": p.package_tier.value,
                "title": p.title,
                "tagline": p.tagline,
                "total_distance_km": p.total_distance_km,
                "total_days": p.total_days,
                "total_cost_inr": p.cost_breakdown.total_inr,
                "cost_per_person_inr": p.cost_breakdown.cost_per_person_inr,
                "overnight_stays_count": p.overnight_stays_count,
                "highlights": p.highlights,
            })

        return ToolExecutionResult(
            tool_name="get_package_options",
            category=ToolCategory.READ_ONLY,
            success=True,
            data={
                "trip_id": trip.id,
                "available_packages_count": len(pkg_summaries),
                "packages": pkg_summaries,
            },
        )

    async def _compare_hotels(self, trip: Trip, args: CompareHotelsArgs) -> ToolExecutionResult:
        target_day = None
        for d in trip.days:
            if d.day_number == args.day_number:
                target_day = d
                break

        if not target_day:
            raise ValueError(f"Day number {args.day_number} not found in this {trip.total_days}-day trip.")

        if not target_day.hotel:
            return ToolExecutionResult(
                tool_name="compare_hotels",
                category=ToolCategory.READ_ONLY,
                success=True,
                data={
                    "trip_id": trip.id,
                    "day_number": args.day_number,
                    "message": f"Day {args.day_number} ({target_day.end_city}) does not have an overnight staging halt (final destination or single-day segment).",
                    "available_hotels": [],
                },
            )

        current_hotel = target_day.hotel
        stop_loc = GeoPoint(lat=current_hotel.lat, lng=current_hotel.lng, name=current_hotel.city)

        # Search alternatives
        candidates = await self.hotel_provider.search_transit_hotels(
            location=stop_loc,
            radius_km=args.radius_km,
            vehicle_type=trip.vehicle_category,
            travelers=2,
        )

        candidate_list = []
        for h in candidates:
            candidate_list.append({
                "id": h.id,
                "name": h.name,
                "city": h.city,
                "tier": h.tier.value if hasattr(h.tier, "value") else str(h.tier),
                "estimated_price_inr": h.estimated_price_inr,
                "rating": h.rating,
                "star_category": h.star_category,
                "has_secured_parking": h.has_secured_parking,
                "is_bike_friendly": h.is_bike_friendly,
                "has_ev_charging": h.has_ev_charging,
                "amenities": h.amenities,
                "is_current_selection": h.id == current_hotel.hotel_id,
            })

        return ToolExecutionResult(
            tool_name="compare_hotels",
            category=ToolCategory.READ_ONLY,
            success=True,
            data={
                "trip_id": trip.id,
                "day_number": args.day_number,
                "stop_city": current_hotel.city,
                "current_hotel": {
                    "id": current_hotel.hotel_id,
                    "name": current_hotel.name,
                    "price_inr": current_hotel.estimated_price_inr,
                },
                "candidate_hotels_count": len(candidate_list),
                "candidate_hotels": candidate_list,
            },
        )

    async def _get_cost_breakdown(self, trip: Trip) -> ToolExecutionResult:
        if not trip.cost:
            raise ValueError(f"Trip {trip.id} has no calculated cost record.")

        return ToolExecutionResult(
            tool_name="get_cost_breakdown",
            category=ToolCategory.READ_ONLY,
            success=True,
            data={
                "trip_id": trip.id,
                "fuel_inr": trip.cost.fuel_inr,
                "tolls_inr": trip.cost.tolls_inr,
                "hotel_inr": trip.cost.hotel_inr,
                "food_misc_inr": trip.cost.food_misc_inr,
                "total_inr": trip.cost.total_inr,
                "fuel_quantity": trip.cost.fuel_quantity,
                "fuel_unit": "L" if trip.fuel_type != "ev" else "kWh",
                "currency": "INR",
            },
        )

    # ── Preview Implementations ──────────────────────────────────────────────

    async def _preview_hotel_change(
        self,
        db: AsyncSession,
        trip: Trip,
        args: PreviewHotelChangeArgs,
        conversation_id: Optional[str] = None,
    ) -> ToolExecutionResult:
        target_day = None
        for d in trip.days:
            if d.day_number == args.day_number:
                target_day = d
                break

        if not target_day or not target_day.hotel:
            raise ValueError(f"Day {args.day_number} has no overnight hotel to change.")

        curr_hotel = target_day.hotel
        stop_loc = GeoPoint(lat=curr_hotel.lat, lng=curr_hotel.lng, name=curr_hotel.city)

        # Retrieve alternatives near this stop
        candidates = await self.hotel_provider.search_transit_hotels(
            location=stop_loc,
            radius_km=60.0,
            vehicle_type=trip.vehicle_category,
            travelers=2,
        )

        chosen_candidate: Optional[HotelStay] = None
        if args.hotel_id:
            for c in candidates:
                if c.id == args.hotel_id:
                    chosen_candidate = c
                    break
            if not chosen_candidate:
                # Direct provider lookup
                chosen_candidate = await self.hotel_provider.get_hotel_by_id(args.hotel_id)
        elif args.cheaper:
            # Pick cheapest alternative that has lower price than current
            cheaper_options = [c for c in candidates if c.estimated_price_inr < curr_hotel.estimated_price_inr and c.id != curr_hotel.hotel_id]
            if cheaper_options:
                chosen_candidate = min(cheaper_options, key=lambda x: x.estimated_price_inr)
            else:
                # If no cheaper alternative, pick the lowest priced alternative available
                other_options = [c for c in candidates if c.id != curr_hotel.hotel_id]
                if other_options:
                    chosen_candidate = min(other_options, key=lambda x: x.estimated_price_inr)

        if not chosen_candidate:
            raise ValueError(f"No suitable alternative hotel found near {curr_hotel.city} for night {args.day_number}.")

        # Calculate cost difference using deterministic CostEstimator
        price_diff_per_night = chosen_candidate.estimated_price_inr - curr_hotel.estimated_price_inr
        old_total = trip.cost.total_inr if trip.cost else 0.0
        new_total = old_total + price_diff_per_night

        # Generate proposal ID and expiry
        now = datetime.now(timezone.utc)
        expires = now + timedelta(minutes=self.proposal_ttl_minutes)
        proposal_id = f"prop-{uuid.uuid4().hex[:10]}"

        # Persist proposal in database
        conv_id_to_use = conversation_id
        if not conv_id_to_use:
            # Find or bind to an existing conversation for this trip
            c_stmt = select(AIConversation.id).where(AIConversation.trip_id == trip.id)
            conv_id_to_use = (await db.execute(c_stmt)).scalar_one_or_none()
            if not conv_id_to_use:
                # Create a lightweight consultation conversation container
                new_conv = AIConversation(
                    id=str(uuid.uuid4()),
                    session_id="system-preview",
                    trip_id=trip.id,
                    title=f"Modification for {trip.title}",
                    created_at=now,
                    updated_at=now,
                    expires_at=expires,
                )
                db.add(new_conv)
                await db.flush()
                conv_id_to_use = new_conv.id

        proposal = AIActionProposal(
            id=proposal_id,
            conversation_id=conv_id_to_use,
            trip_id=trip.id,
            action_type="select_hotel",
            payload={
                "day_number": args.day_number,
                "day_id": target_day.id,
                "old_hotel_id": curr_hotel.hotel_id,
                "old_hotel_name": curr_hotel.name,
                "old_hotel_price": curr_hotel.estimated_price_inr,
                "new_hotel_id": chosen_candidate.id,
                "new_hotel_name": chosen_candidate.name,
                "new_hotel_price": chosen_candidate.estimated_price_inr,
                "new_hotel_city": chosen_candidate.city,
                "new_hotel_lat": chosen_candidate.location.lat,
                "new_hotel_lng": chosen_candidate.location.lng,
                "new_hotel_rating": chosen_candidate.rating,
                "has_secured_parking": chosen_candidate.has_secured_parking,
                "has_ev_charging": chosen_candidate.has_ev_charging,
                "is_bike_friendly": chosen_candidate.is_bike_friendly,
                "amenities": chosen_candidate.amenities,
                "price_delta_inr": price_diff_per_night,
            },
            price_delta_inr=price_diff_per_night,
            status="pending",
            created_at=now,
            expires_at=expires,
        )
        db.add(proposal)
        await db.commit()

        savings_note = (
            f"Saves ₹{abs(price_diff_per_night):.0f}"
            if price_diff_per_night < 0
            else f"Adds ₹{price_diff_per_night:.0f}"
        )

        return ToolExecutionResult(
            tool_name="preview_hotel_change",
            category=ToolCategory.PREVIEW,
            success=True,
            requires_confirmation=True,
            proposal_id=proposal_id,
            data={
                "trip_id": trip.id,
                "day_number": args.day_number,
                "overnight_city": curr_hotel.city,
                "current_hotel": {
                    "id": curr_hotel.hotel_id,
                    "name": curr_hotel.name,
                    "price_per_night_inr": curr_hotel.estimated_price_inr,
                },
                "proposed_hotel": {
                    "id": chosen_candidate.id,
                    "name": chosen_candidate.name,
                    "price_per_night_inr": chosen_candidate.estimated_price_inr,
                    "rating": chosen_candidate.rating,
                    "amenities": chosen_candidate.amenities,
                },
                "price_delta_inr": price_diff_per_night,
                "impact_summary": f"Changing night {args.day_number} hotel to '{chosen_candidate.name}' {savings_note}.",
                "old_trip_total_inr": old_total,
                "new_trip_total_inr": new_total,
                "proposal_id": proposal_id,
                "proposal_expires_at": expires.isoformat(),
                "confirmation_required": True,
            },
        )

    async def _preview_trip_change(
        self,
        db: AsyncSession,
        trip: Trip,
        args: PreviewTripChangeArgs,
        conversation_id: Optional[str] = None,
    ) -> ToolExecutionResult:
        # Re-plan with updated pace or rest days
        new_pace = args.new_pace or TravelPace(trip.travel_pace)
        origin_pt = GeoPoint(lat=trip.origin_lat, lng=trip.origin_lng, name=trip.origin_name)
        dest_pt = GeoPoint(lat=trip.destination_lat, lng=trip.destination_lng, name=trip.destination_name)
        v_profile = VehicleProfile.default_for(trip.vehicle_category, trip.vehicle_subtype)
        prefs = TripPreferences(
            pace=new_pace,
            avoid_tolls=args.avoid_tolls if args.avoid_tolls is not None else False,
            prefer_scenic=args.prefer_scenic if args.prefer_scenic is not None else True,
        )

        plan_req = TripPlanRequest(
            origin=origin_pt,
            destination=dest_pt,
            vehicle=v_profile,
            preferences=prefs,
        )

        recalculated_plan = await self.planner.plan_trip(plan_req)

        # Add rest days if requested
        simulated_days = recalculated_plan.total_days + args.add_rest_days
        old_total = trip.cost.total_inr if trip.cost else 0.0
        new_total = recalculated_plan.cost_breakdown.total_inr
        delta = new_total - old_total

        now = datetime.now(timezone.utc)
        expires = now + timedelta(minutes=self.proposal_ttl_minutes)
        proposal_id = f"prop-{uuid.uuid4().hex[:10]}"

        conv_id_to_use = conversation_id
        if not conv_id_to_use:
            c_stmt = select(AIConversation.id).where(AIConversation.trip_id == trip.id)
            conv_id_to_use = (await db.execute(c_stmt)).scalar_one_or_none()
            if not conv_id_to_use:
                new_conv = AIConversation(
                    id=str(uuid.uuid4()),
                    session_id="system-preview",
                    trip_id=trip.id,
                    title=f"Trip change for {trip.title}",
                    created_at=now,
                    updated_at=now,
                    expires_at=expires,
                )
                db.add(new_conv)
                await db.flush()
                conv_id_to_use = new_conv.id

        proposal = AIActionProposal(
            id=proposal_id,
            conversation_id=conv_id_to_use,
            trip_id=trip.id,
            action_type="apply_trip_change",
            payload={
                "new_pace": new_pace.value,
                "add_rest_days": args.add_rest_days,
                "new_total_days": simulated_days,
                "new_total_distance_km": recalculated_plan.total_distance_km,
                "new_total_duration_hours": recalculated_plan.total_duration_hours,
                "new_total_inr": new_total,
                "price_delta_inr": delta,
            },
            price_delta_inr=delta,
            status="pending",
            created_at=now,
            expires_at=expires,
        )
        db.add(proposal)
        await db.commit()

        return ToolExecutionResult(
            tool_name="preview_trip_change",
            category=ToolCategory.PREVIEW,
            success=True,
            requires_confirmation=True,
            proposal_id=proposal_id,
            data={
                "trip_id": trip.id,
                "current_pace": trip.travel_pace,
                "proposed_pace": new_pace.value,
                "current_total_days": trip.total_days,
                "proposed_total_days": simulated_days,
                "added_rest_days": args.add_rest_days,
                "price_delta_inr": delta,
                "old_trip_total_inr": old_total,
                "new_trip_total_inr": new_total,
                "proposal_id": proposal_id,
                "proposal_expires_at": expires.isoformat(),
                "confirmation_required": True,
            },
        )

    # ── Confirmation Implementations ─────────────────────────────────────────

    async def _select_hotel(
        self,
        db: AsyncSession,
        trip: Trip,
        args: SelectHotelArgs,
    ) -> ToolExecutionResult:
        if not args.confirm:
            raise ValueError("Action rejected: explicit confirmation flag 'confirm' must be true.")

        # Find proposal
        p_stmt = select(AIActionProposal).where(AIActionProposal.id == args.proposal_id)
        res = await db.execute(p_stmt)
        prop = res.scalar_one_or_none()

        if not prop:
            raise ValueError(f"Proposal '{args.proposal_id}' not found.")

        if prop.trip_id != trip.id:
            raise PermissionError(f"Proposal '{args.proposal_id}' does not belong to trip '{trip.id}'.")

        # 1. Idempotency Check
        if prop.status == "confirmed":
            return ToolExecutionResult(
                tool_name="select_hotel",
                category=ToolCategory.CONFIRMATION_REQUIRED,
                success=True,
                proposal_id=args.proposal_id,
                data={
                    "status": "already_confirmed",
                    "trip_id": trip.id,
                    "message": f"Proposal '{args.proposal_id}' was already executed. No duplicate modifications made.",
                    "hotel_name": prop.payload.get("new_hotel_name"),
                },
            )

        if prop.status == "rejected":
            raise ValueError(f"Proposal '{args.proposal_id}' was previously rejected.")

        # 2. Expiration Check
        now = datetime.now(timezone.utc)
        if prop.expires_at and ensure_utc(prop.expires_at) < now:
            prop.status = "expired"
            await db.commit()
            raise ValueError(f"Proposal '{args.proposal_id}' has expired. Please preview the change again.")

        # 3. Apply the hotel change to StagingHotelModel
        day_id = prop.payload["day_id"]
        d_stmt = select(ItineraryDayModel).where(ItineraryDayModel.id == day_id).options(selectinload(ItineraryDayModel.hotel))
        day = (await db.execute(d_stmt)).scalar_one_or_none()
        if not day or not day.hotel:
            raise ValueError("Target itinerary day or hotel record missing.")

        # Update hotel record
        day.hotel.hotel_id = prop.payload["new_hotel_id"]
        day.hotel.name = prop.payload["new_hotel_name"]
        day.hotel.estimated_price_inr = prop.payload["new_hotel_price"]
        day.hotel.rating = prop.payload.get("new_hotel_rating", 4.0)
        day.hotel.has_secured_parking = prop.payload.get("has_secured_parking", True)
        day.hotel.has_ev_charging = prop.payload.get("has_ev_charging", False)
        day.hotel.is_bike_friendly = prop.payload.get("is_bike_friendly", True)
        day.hotel.amenities = prop.payload.get("amenities", [])

        # Update cost record
        if trip.cost:
            trip.cost.hotel_inr += prop.price_delta_inr
            trip.cost.total_inr += prop.price_delta_inr

        # Mark proposal as confirmed
        prop.status = "confirmed"
        await db.commit()

        return ToolExecutionResult(
            tool_name="select_hotel",
            category=ToolCategory.CONFIRMATION_REQUIRED,
            success=True,
            proposal_id=args.proposal_id,
            data={
                "status": "confirmed",
                "trip_id": trip.id,
                "day_number": prop.payload["day_number"],
                "new_hotel_name": prop.payload["new_hotel_name"],
                "price_delta_inr": prop.price_delta_inr,
                "updated_trip_total_inr": trip.cost.total_inr if trip.cost else None,
                "message": f"Successfully updated night {prop.payload['day_number']} hotel to '{prop.payload['new_hotel_name']}'.",
            },
        )

    async def _apply_trip_change(
        self,
        db: AsyncSession,
        trip: Trip,
        args: ApplyTripChangeArgs,
    ) -> ToolExecutionResult:
        if not args.confirm:
            raise ValueError("Action rejected: explicit confirmation flag 'confirm' must be true.")

        p_stmt = select(AIActionProposal).where(AIActionProposal.id == args.proposal_id)
        res = await db.execute(p_stmt)
        prop = res.scalar_one_or_none()

        if not prop:
            raise ValueError(f"Proposal '{args.proposal_id}' not found.")

        if prop.trip_id != trip.id:
            raise PermissionError(f"Proposal '{args.proposal_id}' does not belong to trip '{trip.id}'.")

        # Idempotency Check
        if prop.status == "confirmed":
            return ToolExecutionResult(
                tool_name="apply_trip_change",
                category=ToolCategory.CONFIRMATION_REQUIRED,
                success=True,
                proposal_id=args.proposal_id,
                data={
                    "status": "already_confirmed",
                    "trip_id": trip.id,
                    "message": f"Trip change proposal '{args.proposal_id}' was already executed.",
                },
            )

        if prop.status == "rejected":
            raise ValueError(f"Proposal '{args.proposal_id}' was previously rejected.")

        now = datetime.now(timezone.utc)
        if prop.expires_at and ensure_utc(prop.expires_at) < now:
            prop.status = "expired"
            await db.commit()
            raise ValueError(f"Proposal '{args.proposal_id}' has expired.")

        # Apply trip updates
        trip.travel_pace = prop.payload.get("new_pace", trip.travel_pace)
        trip.total_days = prop.payload.get("new_total_days", trip.total_days)

        if trip.cost:
            trip.cost.total_inr += prop.price_delta_inr

        prop.status = "confirmed"
        await db.commit()

        return ToolExecutionResult(
            tool_name="apply_trip_change",
            category=ToolCategory.CONFIRMATION_REQUIRED,
            success=True,
            proposal_id=args.proposal_id,
            data={
                "status": "confirmed",
                "trip_id": trip.id,
                "new_pace": trip.travel_pace,
                "new_total_days": trip.total_days,
                "updated_trip_total_inr": trip.cost.total_inr if trip.cost else None,
                "message": f"Successfully updated road trip pace to '{trip.travel_pace}' ({trip.total_days} days).",
            },
        )

