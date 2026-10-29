from typing import List, Optional
from app.core.config import settings
from app.schemas.vehicle import VehicleProfile, VehicleCategory, FuelType
from app.schemas.hotel import HotelStay
from app.schemas.trip import CostBreakdown


class CostEstimator:
    @staticmethod
    def calculate_trip_cost(
        total_distance_km: float,
        total_days: int,
        vehicle: VehicleProfile,
        staging_hotels: List[Optional[HotelStay]],
        avoid_tolls: bool = False,
    ) -> CostBreakdown:
        # 1. Fuel Calculation
        mileage = max(5.0, vehicle.mileage_kmpl)
        fuel_qty = round(total_distance_km / mileage, 1)

        if vehicle.fuel_type == FuelType.DIESEL:
            rate = settings.DIESEL_PRICE_INR
        elif vehicle.fuel_type == FuelType.ELECTRIC:
            rate = settings.EV_PER_KWH_INR
        else:
            rate = settings.PETROL_PRICE_INR

        fuel_cost = round(fuel_qty * rate, 2)

        # 2. Toll Calculation
        if avoid_tolls:
            toll_cost = 0.0
        elif vehicle.category == VehicleCategory.MOTORCYCLE:
            # Under NHAI rules, motorcycles are exempt from toll on National Highways
            # Small occasional toll on private bridges or Yamuna Expressway
            toll_cost = 150.0 if total_distance_km > 300.0 else 0.0
        else:
            # Average FASTag rate for 4-wheelers: ~₹1.95 per km on Indian 4/6 lane NHs
            toll_cost = round(total_distance_km * 1.95, 2)

        # 3. Hotel Staging Cost
        hotel_cost = 0.0
        for h in staging_hotels:
            if h:
                hotel_cost += h.estimated_price_inr

        # 4. Food & Daily Misc (dhaba breakfast, thali, kulhad chai, bottled water)
        daily_food_rate = 750.0
        food_cost = round(daily_food_rate * total_days, 2)

        total = round(fuel_cost + toll_cost + hotel_cost + food_cost, 2)

        return CostBreakdown(
            fuel_inr=fuel_cost,
            tolls_inr=toll_cost,
            hotel_inr=hotel_cost,
            food_misc_inr=food_cost,
            total_inr=total,
            fuel_quantity=fuel_qty,
        )

