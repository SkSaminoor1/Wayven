import pytest
from app.schemas.vehicle import VehicleProfile, VehicleCategory
from app.schemas.trip import TravelPace
from app.engine.day_splitter import DaySplitterEngine


def test_motorcycle_requires_more_days_than_car_for_long_distance():
    bike = VehicleProfile.default_for(VehicleCategory.MOTORCYCLE)
    car = VehicleProfile.default_for(VehicleCategory.CAR)
    
    # 580 km trip (e.g. Mumbai to Goa)
    distance = 580.0
    
    bike_days = DaySplitterEngine.calculate_days_needed(distance, bike, TravelPace.BALANCED)
    car_days = DaySplitterEngine.calculate_days_needed(distance, car, TravelPace.BALANCED)
    
    assert bike_days >= 2
    assert car_days == 1


def test_chill_pace_splits_shorter_trips():
    bike = VehicleProfile.default_for(VehicleCategory.MOTORCYCLE)
    # 280 km trip at chill pace (max 240km/day)
    days = DaySplitterEngine.calculate_days_needed(280.0, bike, TravelPace.CHILL)
    assert days == 2


def test_polyline_splitting_preserves_endpoints():
    mock_polyline = [
        [19.0, 72.8],
        [18.5, 73.0],
        [17.5, 73.4],
        [16.5, 73.6],
        [15.4, 73.8],
    ]
    split = DaySplitterEngine.split_polyline_by_days(mock_polyline, total_days=2)
    assert len(split) == 2
    # Day 1 start matches polyline start
    assert split[0][0] == mock_polyline[0]
    # Day 2 end matches polyline end
    assert split[1][-1] == mock_polyline[-1]

