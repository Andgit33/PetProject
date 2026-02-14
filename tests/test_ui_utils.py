from src.ui_utils import find_nearby_destinations


def test_find_nearby_destinations_accepts_zero_coordinates():
    target = {"name": "Origin", "latitude": 0.0, "longitude": 30.0}
    all_destinations = [
        {"name": "Origin", "latitude": 0.0, "longitude": 30.0},
        {"name": "Nearby", "latitude": 0.1, "longitude": 30.0},
    ]

    nearby = find_nearby_destinations(target, all_destinations, max_distance_km=50, max_results=3)

    assert len(nearby) == 1
    assert nearby[0]["destination"]["name"] == "Nearby"
