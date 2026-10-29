import json
from pathlib import Path
from typing import List
from app.schemas.vehicle import VehicleProfile, VehicleCategory
from app.schemas.advisory import AdvisoryItem, AdvisorySeverity, AdvisoryCategory
from app.schemas.common import GeoPoint


class VehicleRulesEngine:
    def __init__(self, expressways_path: str = None):
        if not expressways_path:
            expressways_path = str(Path(__file__).parent.parent / "data" / "expressways.json")
        self.expressways_path = expressways_path
        self._expressways = self._load_expressways()

    def _load_expressways(self) -> List[dict]:
        try:
            with open(self.expressways_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    def evaluate_vehicle_route_compatibility(
        self,
        vehicle: VehicleProfile,
        origin: GeoPoint,
        destination: GeoPoint,
        corridor_id: str = None,
    ) -> List[AdvisoryItem]:
        advisories: List[AdvisoryItem] = []

        # Motorcycle specific checks
        if vehicle.category == VehicleCategory.MOTORCYCLE:
            # Check for Mumbai-Goa / Mumbai-Pune expressway restriction
            if ("mumbai" in (origin.name or "").lower() or "mumbai" in (destination.name or "").lower()) or \
               ("pune" in (origin.name or "").lower() or "pune" in (destination.name or "").lower()):
                advisories.append(
                    AdvisoryItem(
                        severity=AdvisorySeverity.WARNING,
                        category=AdvisoryCategory.EXPRESSWAY_BAN,
                        title="Mumbai-Pune Expressway (NE-2) Prohibits Motorcycles",
                        message="Motorcycles and scooters are strictly barred from the Yashwantrao Chavan Expressway. Route automatically diverted to Old NH-48 via Khopoli & Khandala Ghat.",
                        action_item="Follow signs for Old NH-48 / Khopoli exit when approaching Kalamboli junction."
                    )
                )

            # Check for Bengaluru-Mysuru expressway restriction
            if ("bengaluru" in (origin.name or "").lower() or "bangalore" in (origin.name or "").lower()) and \
               ("mysuru" in (destination.name or "").lower() or "ooty" in (destination.name or "").lower() or "mysore" in (destination.name or "").lower()):
                advisories.append(
                    AdvisoryItem(
                        severity=AdvisorySeverity.CRITICAL,
                        category=AdvisoryCategory.EXPRESSWAY_BAN,
                        title="Bengaluru-Mysuru Expressway (NH-275) Bike Ban",
                        message="Two-wheelers are prohibited on the main elevated access-controlled expressway carriageway. Riders must use the two-lane service roads or the Kanakapura (NH-948) highway.",
                        action_item="Ride on the designated service road or take the Kanakapura-Malavalli route."
                    )
                )

            # Check for Delhi-Mumbai / Delhi-Jaipur expressways
            if ("delhi" in (origin.name or "").lower()) and ("jaipur" in (destination.name or "").lower() or "mumbai" in (destination.name or "").lower()):
                advisories.append(
                    AdvisoryItem(
                        severity=AdvisorySeverity.WARNING,
                        category=AdvisoryCategory.EXPRESSWAY_BAN,
                        title="Delhi-Mumbai Expressway (NE-4) Access Ban",
                        message="NHAI strictly forbids motorcycles on NE-4. Riders must utilize NH-48 via Dharuhera-Kotputli-Shahpura.",
                        action_item="Stay on NH-48; do not enter NE-4 toll ramps."
                    )
                )

            # General safety rules for motorcycles on Indian highways
            advisories.append(
                AdvisoryItem(
                    severity=AdvisorySeverity.WARNING,
                    category=AdvisoryCategory.SPEED_MONITORING,
                    title="Daylight Saddle-Time Priority",
                    message="Indian state highways and rural bypasses often lack street lighting and encounter stray cattle. Plan your halts to complete all riding before sunset (~6:30 PM).",
                    action_item="Wrap up daily riding before dusk; avoid unlit rural bypasses after dark."
                )
            )

        # Car specific checks
        else:
            advisories.append(
                AdvisoryItem(
                    severity=AdvisorySeverity.INFO,
                    category=AdvisoryCategory.TOLL_NOTICE,
                    title="FASTag Electronic Toll Requirement",
                    message="All National Highway and Expressway toll plazas are 100% electronic FASTag lanes. Ensure your FASTag wallet has at least ₹500 balance to avoid double cash penalty.",
                    action_item="Verify FASTag balance on your banking or issuer app before starting."
                )
            )

        return advisories

