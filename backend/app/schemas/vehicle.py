from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class VehicleCategory(str, Enum):
    CAR = "car"
    MOTORCYCLE = "motorcycle"


class VehicleSubtype(str, Enum):
    # Cars
    HATCHBACK = "hatchback"
    SEDAN = "sedan"
    SUV = "suv"
    CAR_EV = "car_ev"
    
    # Motorcycles
    COMMUTER = "commuter"          # 100-150cc
    CRUISER = "cruiser"            # Royal Enfield Classic/Meteor, Honda H'ness
    ADVENTURE = "adventure"        # Himalayan, KTM Adventure, BMW GS
    SPORT_TOURER = "sport_tourer"  # Dominar, Ninja, CBR


class FuelType(str, Enum):
    PETROL = "petrol"
    DIESEL = "diesel"
    ELECTRIC = "ev"


class VehicleProfile(BaseModel):
    category: VehicleCategory = Field(default=VehicleCategory.CAR)
    subtype: VehicleSubtype = Field(default=VehicleSubtype.SUV)
    fuel_type: FuelType = Field(default=FuelType.PETROL)
    mileage_kmpl: float = Field(default=15.0, description="Fuel economy in km/l (or km/kWh for EV)")
    tank_range_km: float = Field(default=450.0, description="Full tank or battery range in km")
    ground_clearance_mm: Optional[int] = Field(default=180, description="Ground clearance for rough patch assessment")

    @classmethod
    def default_for(cls, category: VehicleCategory, subtype: Optional[VehicleSubtype] = None) -> "VehicleProfile":
        if category == VehicleCategory.MOTORCYCLE:
            st = subtype or VehicleSubtype.ADVENTURE
            return cls(
                category=category,
                subtype=st,
                fuel_type=FuelType.PETROL,
                mileage_kmpl=32.0,
                tank_range_km=320.0,
                ground_clearance_mm=210 if st == VehicleSubtype.ADVENTURE else 165
            )
        else:
            st = subtype or VehicleSubtype.SUV
            return cls(
                category=category,
                subtype=st,
                fuel_type=FuelType.DIESEL if st == VehicleSubtype.SUV else FuelType.PETROL,
                mileage_kmpl=16.0 if st == VehicleSubtype.SUV else 18.0,
                tank_range_km=550.0,
                ground_clearance_mm=200 if st == VehicleSubtype.SUV else 165
            )

