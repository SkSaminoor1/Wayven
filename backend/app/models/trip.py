import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, Integer, Boolean, DateTime, Date, ForeignKey, JSON, Text
from sqlalchemy.orm import relationship
from app.core.database import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


class Trip(Base):
    __tablename__ = "trips"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    title = Column(String(255), nullable=False)
    origin_name = Column(String(255), nullable=False)
    origin_lat = Column(Float, nullable=False)
    origin_lng = Column(Float, nullable=False)
    destination_name = Column(String(255), nullable=False)
    destination_lat = Column(Float, nullable=False)
    destination_lng = Column(Float, nullable=False)
    
    vehicle_category = Column(String(50), nullable=False)     # car / motorcycle
    vehicle_subtype = Column(String(50), nullable=False)      # sedan, suv, adventure, cruiser...
    fuel_type = Column(String(50), nullable=False, default="petrol")
    travel_pace = Column(String(50), nullable=False, default="balanced")
    
    start_date = Column(Date, nullable=True)
    total_days = Column(Integer, nullable=False, default=1)
    total_distance_km = Column(Float, nullable=False)
    total_duration_hours = Column(Float, nullable=False)
    
    route_provider = Column(String(50), nullable=False, default="mock")
    is_simulated = Column(Boolean, nullable=False, default=True)
    full_polyline = Column(JSON, nullable=True)
    advisories = Column(JSON, nullable=True)
    packing_checklist = Column(JSON, nullable=True)
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    days = relationship("ItineraryDayModel", back_populates="trip", cascade="all, delete-orphan", order_by="ItineraryDayModel.day_number")
    cost = relationship("TripCostModel", back_populates="trip", uselist=False, cascade="all, delete-orphan")


class ItineraryDayModel(Base):
    __tablename__ = "itinerary_days"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    trip_id = Column(String(36), ForeignKey("trips.id"), nullable=False)
    day_number = Column(Integer, nullable=False)
    date_str = Column(String(50), nullable=True)
    start_city = Column(String(255), nullable=False)
    end_city = Column(String(255), nullable=False)
    distance_km = Column(Float, nullable=False)
    duration_hours = Column(Float, nullable=False)
    summary = Column(Text, nullable=True)
    polyline = Column(JSON, nullable=True)
    
    trip = relationship("Trip", back_populates="days")
    stops = relationship("WaypointStopModel", back_populates="day", cascade="all, delete-orphan", order_by="WaypointStopModel.stop_order")
    hotel = relationship("StagingHotelModel", back_populates="day", uselist=False, cascade="all, delete-orphan")


class WaypointStopModel(Base):
    __tablename__ = "waypoint_stops"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    itinerary_day_id = Column(String(36), ForeignKey("itinerary_days.id"), nullable=False)
    stop_order = Column(Integer, nullable=False)
    stop_type = Column(String(50), nullable=False)
    name = Column(String(255), nullable=False)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    stop_after_km = Column(Float, nullable=False)
    recommended_duration_min = Column(Integer, default=20)
    note = Column(Text, nullable=True)

    day = relationship("ItineraryDayModel", back_populates="stops")


class StagingHotelModel(Base):
    __tablename__ = "staging_hotels"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    itinerary_day_id = Column(String(36), ForeignKey("itinerary_days.id"), nullable=False)
    hotel_id = Column(String(100), nullable=True)
    name = Column(String(255), nullable=False)
    city = Column(String(255), nullable=False)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    estimated_price_inr = Column(Float, nullable=False)
    rating = Column(Float, default=4.0)
    has_secured_parking = Column(Boolean, default=True)
    has_ev_charging = Column(Boolean, default=False)
    is_bike_friendly = Column(Boolean, default=True)
    amenities = Column(JSON, nullable=True)
    is_demo_data = Column(Boolean, default=True)

    day = relationship("ItineraryDayModel", back_populates="hotel")


class TripCostModel(Base):
    __tablename__ = "trip_costs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    trip_id = Column(String(36), ForeignKey("trips.id"), nullable=False)
    fuel_inr = Column(Float, nullable=False)
    tolls_inr = Column(Float, nullable=False)
    hotel_inr = Column(Float, nullable=False)
    food_misc_inr = Column(Float, nullable=False)
    total_inr = Column(Float, nullable=False)
    fuel_quantity = Column(Float, nullable=False)

    trip = relationship("Trip", back_populates="cost")
