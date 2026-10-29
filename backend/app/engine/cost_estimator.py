import math
from typing import List, Optional
from fastapi import HTTPException, status
from app.core.config import settings
from app.schemas.vehicle import VehicleProfile, VehicleCategory, FuelType
from app.schemas.hotel import HotelStay
from app.schemas.trip import CostBreakdown


class CostEstimator:
    FALLBACK_MEDIAN_ROOM_RATE_INR = 2200.0

    @classmethod
    def calculate_trip_cost(
        cls,
        total_distance_km: float,
        total_days: int,
        vehicle: VehicleProfile,
        staging_hotels: List[Optional[HotelStay]],
        travelers: int = 1,
        include_tolls: bool = True,
        include_food: bool = True,
        daily_food_rate_per_person: float = 750.0,
    ) -> CostBreakdown:
        """
        Calculates trip cost estimates and per-person breakdown.
        Clearly separates estimates from verified live quotes.
        """
        if travelers < 1:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Invalid travelers count: {travelers}. Minimum passenger count is 1.",
            )
        if travelers > 20:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Travelers count exceeds maximum capacity ({travelers} > 20).",
            )

        # 1. Fuel Calculation
        mileage = max(3.0, vehicle.mileage_kmpl)
        fuel_qty = round(total_distance_km / mileage, 1)

        if vehicle.fuel_type == FuelType.DIESEL:
            rate = settings.DIESEL_PRICE_INR
            unit = "litres"
        elif vehicle.fuel_type == FuelType.ELECTRIC:
            rate = settings.EV_PER_KWH_INR
            unit = "kWh"
        else:
            rate = settings.PETROL_PRICE_INR
            unit = "litres"

        fuel_cost = round(fuel_qty * rate, 2)

        # 2. Toll Calculation
        if not include_tolls:
            toll_cost = 0.0
        elif vehicle.category == VehicleCategory.MOTORCYCLE:
            # Under NHAI rules, motorcycles are exempt from toll on National Highways
            toll_cost = 150.0 if total_distance_km > 300.0 else 0.0
        else:
            # FASTag average for cars: ~₹1.95 per km on Indian 4/6 lane NH corridors
            toll_cost = round(total_distance_km * 1.95, 2)

        # 3. Accommodation Calculation
        rooms_needed = max(1, math.ceil(travelers / 2))
        hotel_cost = 0.0
        for h in staging_hotels:
            if h is not None:
                # Handle missing or zero price with fallback median rate
                price = h.estimated_price_inr if (h.estimated_price_inr and h.estimated_price_inr > 0) else cls.FALLBACK_MEDIAN_ROOM_RATE_INR
                hotel_cost += (price * rooms_needed)

        hotel_cost = round(hotel_cost, 2)

        # 4. Food & Dhaba Estimates
        if not include_food or daily_food_rate_per_person <= 0:
            food_cost = 0.0
        else:
            food_cost = round(daily_food_rate_per_person * travelers * total_days, 2)

        # 5. Total & Per-Person Cost
        total_inr = round(fuel_cost + toll_cost + hotel_cost + food_cost, 2)
        cost_per_person = round(total_inr / travelers, 2)

        return CostBreakdown(
            fuel_inr=fuel_cost,
            tolls_inr=toll_cost,
            hotel_inr=hotel_cost,
            food_misc_inr=food_cost,
            total_inr=total_inr,
            cost_per_person_inr=cost_per_person,
            travelers_count=travelers,
            rooms_count=rooms_needed,
            currency="INR",
            fuel_quantity=fuel_qty,
            fuel_unit=unit,
            quote_classification="ESTIMATIVE_SIMULATION",
            is_verified_quote=False,
            disclaimer="Estimates calculated from Indian highway fuel rates, FASTag matrices, and demo accommodation rates. Live booking requires verified partner quotes.",
        )
