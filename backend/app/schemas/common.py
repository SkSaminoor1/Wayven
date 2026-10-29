from typing import Optional
from pydantic import BaseModel, Field, field_validator


class GeoPoint(BaseModel):
    lat: float = Field(..., description="Latitude in decimal degrees")
    lng: float = Field(..., description="Longitude in decimal degrees")
    name: Optional[str] = Field(None, description="Descriptive location name")

    @field_validator("lat")
    @classmethod
    def validate_latitude(cls, v: float) -> float:
        if not (-90.0 <= v <= 90.0):
            raise ValueError("Latitude must be between -90.0 and 90.0")
        return round(v, 6)

    @field_validator("lng")
    @classmethod
    def validate_longitude(cls, v: float) -> float:
        if not (-180.0 <= v <= 180.0):
            raise ValueError("Longitude must be between -180.0 and 180.0")
        return round(v, 6)

    def is_within_india(self) -> bool:
        """Sanity check for coordinates within Indian territorial and offshore zones."""
        return 6.0 <= self.lat <= 37.5 and 68.0 <= self.lng <= 97.5

