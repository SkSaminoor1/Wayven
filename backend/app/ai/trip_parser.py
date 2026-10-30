import json
import re
from datetime import date, timedelta
from typing import Optional, List, Tuple, Dict, Any

from app.schemas.common import GeoPoint
from app.schemas.vehicle import (
    VehicleProfile,
    VehicleCategory,
    VehicleSubtype,
    FuelType,
)
from app.schemas.trip import (
    TripPlanRequest,
    TripPreferences,
    TravelPace,
)
from app.ai.base import IAIProvider
from app.ai.schemas import AICompletionRequest, AIMessage, AIMessageRole
from app.ai.trip_schemas import (
    ParseStatus,
    ClarificationQuestion,
    ExtractedTripPreferences,
    TripParseResponse,
)


KNOWN_INDIAN_HUBS: Dict[str, GeoPoint] = {
    "mumbai": GeoPoint(lat=18.9220, lng=72.8347, name="Mumbai, Maharashtra"),
    "bombay": GeoPoint(lat=18.9220, lng=72.8347, name="Mumbai, Maharashtra"),
    "goa": GeoPoint(lat=15.4909, lng=73.8278, name="Panaji, Goa"),
    "panaji": GeoPoint(lat=15.4909, lng=73.8278, name="Panaji, Goa"),
    "bangalore": GeoPoint(lat=12.9716, lng=77.5946, name="Bengaluru, Karnataka"),
    "bengaluru": GeoPoint(lat=12.9716, lng=77.5946, name="Bengaluru, Karnataka"),
    "delhi": GeoPoint(lat=28.6139, lng=77.2090, name="New Delhi"),
    "new delhi": GeoPoint(lat=28.6139, lng=77.2090, name="New Delhi"),
    "manali": GeoPoint(lat=32.2396, lng=77.1887, name="Manali, Himachal Pradesh"),
    "jaipur": GeoPoint(lat=26.9124, lng=75.7873, name="Jaipur, Rajasthan"),
    "pune": GeoPoint(lat=18.5204, lng=73.8567, name="Pune, Maharashtra"),
    "ooty": GeoPoint(lat=11.4102, lng=76.6950, name="Ooty, Tamil Nadu"),
    "mysore": GeoPoint(lat=12.2958, lng=76.6394, name="Mysuru, Karnataka"),
    "mysuru": GeoPoint(lat=12.2958, lng=76.6394, name="Mysuru, Karnataka"),
    "chandigarh": GeoPoint(lat=30.7333, lng=76.7794, name="Chandigarh"),
    "leh": GeoPoint(lat=34.1526, lng=77.5771, name="Leh, Ladakh"),
    "kolhapur": GeoPoint(lat=16.7050, lng=74.2433, name="Kolhapur, Maharashtra"),
    "belagavi": GeoPoint(lat=15.8497, lng=74.4977, name="Belagavi, Karnataka"),
    "hubli": GeoPoint(lat=15.3647, lng=75.1240, name="Hubballi, Karnataka"),
    "hubballi": GeoPoint(lat=15.3647, lng=75.1240, name="Hubballi, Karnataka"),
    "chennai": GeoPoint(lat=13.0827, lng=80.2707, name="Chennai, Tamil Nadu"),
    "hyderabad": GeoPoint(lat=17.3850, lng=78.4867, name="Hyderabad, Telangana"),
    "shimla": GeoPoint(lat=31.1048, lng=77.1734, name="Shimla, Himachal Pradesh"),
}


SYSTEM_PARSER_INSTRUCTION = """
You are Wayven's natural-language Indian road-trip preference extractor.
Extract user road-trip parameters accurately into JSON.
CRITICAL RULES:
1. Do NOT generate route geometry, polylines, hotel rates, or travel prices.
2. Only extract stated facts. If a parameter is not stated, leave it null.
3. Identify vehicle type (car or motorcycle), subtype (e.g. adventure, cruiser, suv, sedan, hatchback, ev), passenger count, start date, budget, daily limits, scenic and toll preferences.
4. Output ONLY valid JSON matching this schema:
{
  "origin_name": string or null,
  "destination_name": string or null,
  "start_date": "YYYY-MM-DD" or null,
  "vehicle_category": "car" | "motorcycle" | null,
  "vehicle_subtype": "hatchback" | "sedan" | "suv" | "car_ev" | "commuter" | "cruiser" | "adventure" | "sport_tourer" | null,
  "fuel_type": "petrol" | "diesel" | "ev" | null,
  "tank_range_km": number or null,
  "travelers": integer or null,
  "rooms_count": integer or null,
  "hotel_budget": number or null,
  "pace": "chill" | "balanced" | "hardcore" | null,
  "preferred_daily_distance": number or null,
  "max_driving_duration": number or null,
  "avoid_tolls": boolean or null,
  "prefer_scenic": boolean or null
}
"""


class NaturalLanguageTripParser:
    """
    Parses natural language road trip descriptions into structured Wayven trip requests.
    Identifies missing fields, resolves Indian corridor hubs, and validates feasibility.
    """

    def __init__(self, ai_provider: IAIProvider):
        self.ai_provider = ai_provider

    def _resolve_hub(self, text: Optional[str]) -> Optional[GeoPoint]:
        if not text:
            return None
        t_clean = text.strip().lower()
        for k, pt in KNOWN_INDIAN_HUBS.items():
            if k in t_clean:
                return pt
        return None

    def _rule_based_fallback_extract(self, prompt: str) -> Dict[str, Any]:
        """
        Fast deterministic regex / keyword extraction ensuring 100% reliable baseline parsing
        even in offline, mock, or zero-AI mode.
        """
        data: Dict[str, Any] = {}
        text = prompt.lower()

        # 1. From / To Location extraction
        # e.g., "from Bangalore to Goa", "Mumbai to Goa", "Delhi - Manali"
        from_to_match = re.search(r"(?:from\s+)?([a-z\s]+?)\s+(?:to|->|—|-)\s+([a-z\s]+?)(?:[\.,;\n]|$)", text)
        if from_to_match:
            cand_from = from_to_match.group(1).strip()
            cand_to = from_to_match.group(2).strip()
            # Clean extraneous leading words
            cand_from = re.sub(r"^(plan|ride|drive|take|a|trip|road\s*trip)\s+", "", cand_from).strip()
            for k in KNOWN_INDIAN_HUBS.keys():
                if k in cand_from:
                    data["origin_name"] = k
                if k in cand_to:
                    data["destination_name"] = k

        # Direct hub scanning if from_to regex didn't catch both
        if not data.get("origin_name") or not data.get("destination_name"):
            found_hubs = []
            for k in KNOWN_INDIAN_HUBS.keys():
                # Word boundary check
                if re.search(rf"\b{k}\b", text):
                    found_hubs.append(k)
            if len(found_hubs) >= 2:
                # First mentioned is origin, second is destination
                pos1 = text.find(found_hubs[0])
                pos2 = text.find(found_hubs[1])
                if pos1 < pos2:
                    data.setdefault("origin_name", found_hubs[0])
                    data.setdefault("destination_name", found_hubs[1])
                else:
                    data.setdefault("origin_name", found_hubs[1])
                    data.setdefault("destination_name", found_hubs[0])

        # 2. Vehicle Category & Subtype
        if any(w in text for w in ["bike", "motorcycle", "motorbike", "rider", "saddle"]):
            data["vehicle_category"] = "motorcycle"
            if "adventure" in text or "adv" in text or "himalayan" in text or "gs" in text:
                data["vehicle_subtype"] = "adventure"
            elif "cruiser" in text or "bullet" in text or "meteor" in text or "classic" in text:
                data["vehicle_subtype"] = "cruiser"
            elif "tourer" in text or "ninja" in text or "dominar" in text:
                data["vehicle_subtype"] = "sport_tourer"
            elif "commuter" in text or "splendor" in text or "125cc" in text:
                data["vehicle_subtype"] = "commuter"
        elif any(w in text for w in ["car", "suv", "sedan", "hatchback", "drive", "driving"]):
            data["vehicle_category"] = "car"
            if "suv" in text or "thar" in text or "scorpio" in text or "creta" in text:
                data["vehicle_subtype"] = "suv"
            elif "sedan" in text or "city" in text or "verna" in text or "slavia" in text:
                data["vehicle_subtype"] = "sedan"
            elif "hatchback" in text or "swift" in text or "i20" in text:
                data["vehicle_subtype"] = "hatchback"
            elif "ev" in text or "electric" in text or "nexon ev" in text:
                data["vehicle_subtype"] = "car_ev"
                data["fuel_type"] = "ev"

        # 3. Fuel Type & Tank Range
        if "diesel" in text:
            data["fuel_type"] = "diesel"
        elif "electric" in text or "ev" in text:
            data["fuel_type"] = "ev"
        elif "petrol" in text:
            data["fuel_type"] = "petrol"

        # Tank range (e.g. "20-litre", "350 km range", "400km tank")
        range_match = re.search(r"(\d{2,4})\s*(?:km|kms)\s*(?:range|tank)?", text)
        if range_match:
            data["tank_range_km"] = float(range_match.group(1))
        tank_l_match = re.search(r"(\d{1,3})[-\s]*(?:litre|liter|l)\s*(?:fuel\s*)?tank", text)
        if tank_l_match:
            litres = float(tank_l_match.group(1))
            # Rough km conversion for motorcycle vs car
            mileage = 30.0 if data.get("vehicle_category") == "motorcycle" else 15.0
            data["tank_range_km"] = litres * mileage

        # 4. Travelers / Passenger count
        trav_match = re.search(r"(\d{1,2})\s*(?:travelers?|travellers?|people|passengers?|riders?|adults?|friends?|guys?|of us)", text)
        if trav_match:
            data["travelers"] = int(trav_match.group(1))
        elif "solo" in text or "alone" in text or "single rider" in text:
            data["travelers"] = 1
        elif "two" in text or "couple" in text:
            data["travelers"] = 2
        elif "three" in text:
            data["travelers"] = 3
        elif "four" in text:
            data["travelers"] = 4

        # 5. Daily distance & Duration constraints
        dist_match = re.search(r"(?:max|maximum|under|around|upto|up to)?\s*(\d{2,4})\s*(?:km|kms)\s*(?:daily|per day|a day)?", text)
        if dist_match:
            val = float(dist_match.group(1))
            if 50 <= val <= 1000:
                data["preferred_daily_distance"] = val

        dur_match = re.search(r"(\d{1,2})\s*(?:hours?|hrs?)\s*(?:driving|drive|saddle|per day|daily)?", text)
        if dur_match:
            hours = float(dur_match.group(1))
            if 2 <= hours <= 16:
                data["max_driving_duration"] = hours

        # 6. Budget
        budget_match = re.search(r"(?:₹|rs\.?|inr|budget\s*(?:of|is|:)?)\s*(\d{3,5})|(\d{3,5})\s*(?:rupees|per room|per night|night|inr|rs\.?)", text)
        if budget_match:
            b_str = budget_match.group(1) or budget_match.group(2)
            b_val = float(b_str)
            if 800 <= b_val <= 50000:
                data["hotel_budget"] = b_val
        if "hotel_budget" not in data:
            if "budget" in text or "affordable" in text or "cheap" in text:
                data["hotel_budget"] = 2000.0
            elif "luxury" in text or "resort" in text or "5 star" in text or "premium" in text:
                data["hotel_budget"] = 7500.0

        # 7. Scenic & Tolls
        if "avoid toll" in text or "no toll" in text or "toll-free" in text or "without toll" in text:
            data["avoid_tolls"] = True
        elif "include toll" in text or "fastag" in text:
            data["avoid_tolls"] = False

        if "scenic" in text or "nature" in text or "ghat" in text or "coastal" in text or "hills" in text:
            data["prefer_scenic"] = True
        elif "fastest" in text or "expressway" in text or "quickest" in text:
            data["prefer_scenic"] = False

        # 8. Pace
        if "chill" in text or "relaxed" in text or "leisure" in text or "slow" in text:
            data["pace"] = "chill"
        elif "hardcore" in text or "iron butt" in text or "dawn to dusk" in text:
            data["pace"] = "hardcore"
        elif "balanced" in text or "standard" in text:
            data["pace"] = "balanced"

        return data

    async def _call_ai_extractor(self, user_prompt: str) -> Dict[str, Any]:
        """Call AI provider with system instructions and parse JSON completion."""
        # Baseline heuristic parsing
        base_data = self._rule_based_fallback_extract(user_prompt)

        # In mock mode, the rule-based extractor provides immediate deterministic accuracy
        if self.ai_provider.provider_name == "mock":
            return base_data

        try:
            req = AICompletionRequest(
                system_instruction=SYSTEM_PARSER_INSTRUCTION,
                prompt=f"User road trip description:\n{user_prompt}",
                temperature=0.1,
            )
            res = await self.ai_provider.generate_completion(req)
            # Find and parse JSON inside model text
            json_match = re.search(r"\{[\s\S]*\}", res.text)
            if json_match:
                parsed_json = json.loads(json_match.group(0))
                # Merge: AI fields overwrite base_data only if non-null
                for k, v in parsed_json.items():
                    if v is not None:
                        base_data[k] = v
        except Exception:
            # On provider timeout or error, safely fallback to rule-based parsed output
            pass

        return base_data

    async def parse_trip(
        self,
        user_prompt: str,
        context_preferences: Optional[ExtractedTripPreferences] = None,
    ) -> TripParseResponse:
        """
        Primary endpoint logic for /api/v1/ai/parse-trip.
        Preserves previously extracted preferences and merges new facts.
        """
        extracted_dict = await self._call_ai_extractor(user_prompt)

        # Merge with context preferences if provided (preservation)
        prev = context_preferences or ExtractedTripPreferences()
        
        # Origin
        origin_pt = None
        orig_text = extracted_dict.get("origin_name") or prev.raw_origin_text
        if orig_text:
            origin_pt = self._resolve_hub(orig_text) or prev.origin
        elif prev.origin:
            origin_pt = prev.origin

        # Destination
        dest_pt = None
        dest_text = extracted_dict.get("destination_name") or prev.raw_destination_text
        if dest_text:
            dest_pt = self._resolve_hub(dest_text) or prev.destination
        elif prev.destination:
            dest_pt = prev.destination

        # Vehicle Category & Subtype
        v_cat_str = extracted_dict.get("vehicle_category")
        v_cat = VehicleCategory(v_cat_str) if v_cat_str else prev.vehicle_category

        v_sub_str = extracted_dict.get("vehicle_subtype")
        v_sub = VehicleSubtype(v_sub_str) if v_sub_str else prev.vehicle_subtype

        f_type_str = extracted_dict.get("fuel_type")
        f_type = FuelType(f_type_str) if f_type_str else prev.fuel_type

        # Numbers and Booleans
        travelers = extracted_dict.get("travelers") or prev.travelers
        tank_range = extracted_dict.get("tank_range_km") or prev.tank_range_km
        mileage = extracted_dict.get("mileage_kmpl") or prev.mileage_kmpl
        hotel_budget = extracted_dict.get("hotel_budget") or prev.hotel_budget
        pref_dist = extracted_dict.get("preferred_daily_distance") or prev.preferred_daily_distance
        max_dur = extracted_dict.get("max_driving_duration") or prev.max_driving_duration
        avoid_tolls = extracted_dict.get("avoid_tolls") if extracted_dict.get("avoid_tolls") is not None else prev.avoid_tolls
        prefer_scenic = extracted_dict.get("prefer_scenic") if extracted_dict.get("prefer_scenic") is not None else prev.prefer_scenic

        pace_str = extracted_dict.get("pace")
        pace = TravelPace(pace_str) if pace_str else prev.pace

        # Date handling
        start_date = None
        date_str = extracted_dict.get("start_date")
        if date_str:
            try:
                parsed_d = date.fromisoformat(date_str)
                start_date = parsed_d
            except ValueError:
                pass
        if not start_date:
            start_date = prev.start_date

        current_prefs = ExtractedTripPreferences(
            origin=origin_pt,
            destination=dest_pt,
            start_date=start_date,
            vehicle_category=v_cat,
            vehicle_subtype=v_sub,
            fuel_type=f_type,
            mileage_kmpl=mileage,
            tank_range_km=tank_range,
            travelers=travelers,
            rooms_count=max(1, (travelers + 1) // 2) if travelers else prev.rooms_count,
            hotel_budget=hotel_budget,
            pace=pace,
            preferred_daily_distance=pref_dist,
            max_driving_duration=max_dur,
            avoid_tolls=avoid_tolls,
            prefer_scenic=prefer_scenic,
            raw_origin_text=orig_text,
            raw_destination_text=dest_text,
        )

        # Assess Missing Fields & Clarification Questions
        missing_fields: List[str] = []
        clarifications: List[ClarificationQuestion] = []
        assumptions: List[str] = []

        # Origin Check
        if not current_prefs.origin:
            missing_fields.append("origin")
            clarifications.append(
                ClarificationQuestion(
                    field="origin",
                    question="Which city will you be departing from in India?",
                    options=["Mumbai", "Bengaluru", "New Delhi", "Pune", "Hyderabad"],
                )
            )

        # Destination Check
        if not current_prefs.destination:
            missing_fields.append("destination")
            clarifications.append(
                ClarificationQuestion(
                    field="destination",
                    question="Where is your road trip destination?",
                    options=["Panaji, Goa", "Manali", "Ooty", "Jaipur", "Leh"],
                )
            )

        # Vehicle Category Check
        if not current_prefs.vehicle_category:
            missing_fields.append("vehicle_category")
            clarifications.append(
                ClarificationQuestion(
                    field="vehicle_category",
                    question="Will you be touring on a motorcycle or driving a car?",
                    options=["Motorcycle (Two Wheeler)", "Four Wheeler (Car / SUV)"],
                )
            )

        # Conflicting / Same Origin and Destination check
        if (
            current_prefs.origin
            and current_prefs.destination
            and abs(current_prefs.origin.lat - current_prefs.destination.lat) < 0.005
            and abs(current_prefs.origin.lng - current_prefs.destination.lng) < 0.005
        ):
            return TripParseResponse(
                status=ParseStatus.INVALID,
                extracted_preferences=current_prefs,
                missing_fields=["destination"],
                assumptions=[],
                clarification_questions=[
                    ClarificationQuestion(
                        field="destination",
                        question="Origin and destination cannot be the same city. Where are you heading?",
                        options=["Goa", "Ooty", "Manali", "Jaipur"],
                    )
                ],
                ready_for_generation=False,
            )

        # Past date check
        if current_prefs.start_date and current_prefs.start_date < date.today():
            return TripParseResponse(
                status=ParseStatus.INVALID,
                extracted_preferences=current_prefs,
                missing_fields=["start_date"],
                assumptions=[],
                clarification_questions=[
                    ClarificationQuestion(
                        field="start_date",
                        question="Your departure date is in the past. What future date would you like to depart?",
                        options=[
                            (date.today() + timedelta(days=7)).isoformat(),
                            (date.today() + timedelta(days=14)).isoformat(),
                        ],
                    )
                ],
                ready_for_generation=False,
            )

        # Non-mandatory Defaults and Assumptions
        if current_prefs.travelers is None:
            current_prefs.travelers = 1 if current_prefs.vehicle_category == VehicleCategory.MOTORCYCLE else 2
            assumptions.append(f"Assumed {current_prefs.travelers} traveler(s).")

        if current_prefs.hotel_budget is None:
            current_prefs.hotel_budget = 3500.0
            assumptions.append("Assumed standard midscale hotel budget of ₹3,500/room/night.")

        if current_prefs.avoid_tolls is None:
            current_prefs.avoid_tolls = False

        if current_prefs.prefer_scenic is None:
            current_prefs.prefer_scenic = True

        if current_prefs.pace is None:
            current_prefs.pace = TravelPace.BALANCED

        # Construct final TripPlanRequest if ready
        ready = len(missing_fields) == 0
        plan_request = None
        if ready:
            # Build concrete VehicleProfile
            category = current_prefs.vehicle_category or VehicleCategory.CAR
            default_v = VehicleProfile.default_for(category, current_prefs.vehicle_subtype)
            if current_prefs.tank_range_km:
                default_v.tank_range_km = current_prefs.tank_range_km
            if current_prefs.fuel_type:
                default_v.fuel_type = current_prefs.fuel_type
            if current_prefs.mileage_kmpl:
                default_v.mileage_kmpl = current_prefs.mileage_kmpl

            # Build TripPreferences
            prefs = TripPreferences(
                pace=current_prefs.pace or TravelPace.BALANCED,
                avoid_tolls=current_prefs.avoid_tolls or False,
                prefer_scenic=current_prefs.prefer_scenic if current_prefs.prefer_scenic is not None else True,
                preferred_daily_distance=current_prefs.preferred_daily_distance,
                max_driving_duration=current_prefs.max_driving_duration,
                hotel_budget=current_prefs.hotel_budget or 3500.0,
                travelers=current_prefs.travelers or 2,
            )

            plan_request = TripPlanRequest(
                origin=current_prefs.origin,
                destination=current_prefs.destination,
                start_date=current_prefs.start_date,
                vehicle=default_v,
                preferences=prefs,
            )

        status = ParseStatus.COMPLETE if ready else ParseStatus.NEEDS_CLARIFICATION

        return TripParseResponse(
            status=status,
            extracted_preferences=current_prefs,
            missing_fields=missing_fields,
            assumptions=assumptions,
            clarification_questions=clarifications,
            ready_for_generation=ready,
            structured_plan_request=plan_request,
        )

    async def clarify_trip(
        self,
        user_response: str,
        previous_preferences: ExtractedTripPreferences,
    ) -> TripParseResponse:
        """
        Clarification endpoint logic for /api/v1/ai/clarify-trip.
        Combines previous preferences with the user's targeted answer.
        """
        # Parse the new answer in the context of the previous preferences
        return await self.parse_trip(
            user_prompt=user_response,
            context_preferences=previous_preferences,
        )
