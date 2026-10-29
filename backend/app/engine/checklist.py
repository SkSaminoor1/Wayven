from typing import List
from app.schemas.vehicle import VehicleProfile, VehicleCategory
from app.schemas.trip import ChecklistCategory


class ChecklistGenerator:
    @staticmethod
    def generate(vehicle: VehicleProfile, is_hilly: bool = False) -> List[ChecklistCategory]:
        categories: List[ChecklistCategory] = []

        if vehicle.category == VehicleCategory.MOTORCYCLE:
            categories.append(
                ChecklistCategory(
                    category_name="Essential Riding Gear",
                    items=[
                        "DOT/ECE/ISI certified full-face helmet with clear/anti-fog pinlock visor",
                        "All-weather riding jacket with CE Level 2 shoulder & back armor",
                        "Full-gauntlet or reinforced riding gloves with knuckle protection",
                        "Over-the-ankle sturdy riding boots with heel & toe cup protection",
                        "Lightweight thermal base-layer and compact rain overtrousers",
                    ],
                )
            )
            categories.append(
                ChecklistCategory(
                    category_name="Motorcycle Spares & Tool Kit",
                    items=[
                        "Tubeless tyre puncture repair kit (mushroom/strip plugs + reamer tool)",
                        "Compact portable 12V / USB battery tyre inflator",
                        "Can of O-ring chain lube spray & grunge brush (clean every 500 km)",
                        "Spare clutch cable & throttle inner wire pre-routed",
                        "Set of allen keys, multi-tool, and 10/12/14mm spanners",
                        "Assorted automotive fuses (10A, 15A, 25A) and heavy-duty zip ties",
                    ],
                )
            )
            categories.append(
                ChecklistCategory(
                    category_name="Luggage & Electronics",
                    items=[
                        "Heavy-duty Rok straps or bungee net (never use frayed cords)",
                        "Waterproof tail-bag or dry-bag with reflective strips",
                        "Vibration-dampened mobile mount with waterproof silicone cover",
                        "High-capacity 20,000mAh power bank (kept in tank bag)",
                    ],
                )
            )
        else:  # Car
            categories.append(
                ChecklistCategory(
                    category_name="Car Tools & Recovery Equipment",
                    items=[
                        "Stepney spare wheel inspected and inflated to recommended 33-35 PSI",
                        "Functioning hydraulic or scissor jack and sturdy wheel spanner",
                        "12V digital tyre inflator with pressure gauge",
                        "Heavy-duty jumper cables (8-gauge copper wire)",
                        "Tow strap with forged steel D-ring shackles",
                        "Hazard warning triangle reflector and reflective safety vest",
                    ],
                )
            )
            categories.append(
                ChecklistCategory(
                    category_name="Highway Electronics & FASTag",
                    items=[
                        "FASTag active with verified minimum ₹500 balance",
                        "Dual-channel dashcam with formatted Class 10 high-endurance SD card",
                        "Multi-port QC3.0/PD car charger and sturdy braided cables",
                        "Offline map areas downloaded in advance for weak cellular zones",
                    ],
                )
            )

        # Common India Road Trip Essentials
        common_items = [
            "Physical vehicle documentation folder: Original RC, valid Insurance, and valid PUC certificate",
            "Valid Driving Licence & Aadhaar / Voter ID",
            "Medical kit: Paracetamol, anti-diarrheal, Band-Aids, antiseptic liquid, and ORS electrolyte powder",
            "Bottled drinking water (minimum 2 litres per person) and dry fruits/energy bars",
        ]

        if is_hilly:
            common_items.extend([
                "High-altitude mountain sickness remedies and throat lozenges",
                "Warm windbreaker fleece jacket and polarized UV-protective sunglasses",
                "Working torch/headlamp with extra batteries",
            ])

        categories.append(
            ChecklistCategory(
                category_name="Documentation & Health Safety",
                items=common_items,
            )
        )

        return categories

