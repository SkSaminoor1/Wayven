import pytest
from app.schemas.vehicle import VehicleProfile, VehicleCategory, VehicleSubtype
from app.schemas.common import GeoPoint
from app.schemas.advisory import AdvisoryCategory, AdvisorySeverity
from app.engine.vehicle_rules import VehicleRulesEngine


def test_motorcycle_mumbai_pune_expressway_restriction():
    engine = VehicleRulesEngine()
    bike = VehicleProfile.default_for(VehicleCategory.MOTORCYCLE, VehicleSubtype.ADVENTURE)
    origin = GeoPoint(lat=18.9220, lng=72.8347, name="Mumbai, Maharashtra")
    destination = GeoPoint(lat=15.4909, lng=73.8278, name="Goa")

    advisories = engine.evaluate_vehicle_route_compatibility(bike, origin, destination)

    categories = [a.category for a in advisories]
    assert AdvisoryCategory.EXPRESSWAY_BAN in categories
    mumbai_adv = next(a for a in advisories if a.category == AdvisoryCategory.EXPRESSWAY_BAN)
    assert "Mumbai-Pune" in mumbai_adv.title or "Old NH-48" in mumbai_adv.message


def test_motorcycle_bengaluru_mysuru_expressway_restriction():
    engine = VehicleRulesEngine()
    bike = VehicleProfile.default_for(VehicleCategory.MOTORCYCLE, VehicleSubtype.CRUISER)
    origin = GeoPoint(lat=12.9716, lng=77.5946, name="Bengaluru, Karnataka")
    destination = GeoPoint(lat=11.4102, lng=76.6950, name="Ooty, Tamil Nadu")

    advisories = engine.evaluate_vehicle_route_compatibility(bike, origin, destination)

    categories = [a.category for a in advisories]
    assert AdvisoryCategory.EXPRESSWAY_BAN in categories
    ban_adv = next(a for a in advisories if a.category == AdvisoryCategory.EXPRESSWAY_BAN)
    assert "Bengaluru-Mysuru" in ban_adv.title


def test_car_receives_fastag_advisory_not_bike_ban():
    engine = VehicleRulesEngine()
    car = VehicleProfile.default_for(VehicleCategory.CAR, VehicleSubtype.SUV)
    origin = GeoPoint(lat=18.9220, lng=72.8347, name="Mumbai, Maharashtra")
    destination = GeoPoint(lat=15.4909, lng=73.8278, name="Goa")

    advisories = engine.evaluate_vehicle_route_compatibility(car, origin, destination)

    categories = [a.category for a in advisories]
    assert AdvisoryCategory.TOLL_NOTICE in categories
    assert AdvisoryCategory.EXPRESSWAY_BAN not in categories

