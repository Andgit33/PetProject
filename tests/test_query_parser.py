import pytest

from src.query import TripPlanner


def test_parse_query_extracts_aspects():
    planner = TripPlanner.__new__(TripPlanner)

    parsed = planner._parse_query("I want hiking in iceland with beach views and luxury hotels")

    assert "hiking" in parsed["activities"].lower()
    assert "beach" in parsed["scenery"].lower() or "views" in parsed["scenery"].lower()
    assert "hotel" in parsed["amenities"].lower()
    assert "iceland" in parsed["location"].lower()


def test_generate_explanation_uses_stopword_aware_matching():
    planner = TripPlanner.__new__(TripPlanner)

    destination = {
        "name": "Sample Destination",
        "location": "Sample Region",
        "description": "A scenic location for hiking and photography.",
        "activities": ["mountain hiking", "kayaking"],
        "scenery": ["dramatic cliffs", "coastal views"],
        "amenities": ["boutique hotels", "restaurants"],
        "best_season": ["summer"],
    }

    explanation, matching = planner._generate_explanation(
        "I want hiking and coastal views with hotels",
        destination,
    )

    assert "Why this matches" in explanation
    assert any(item.startswith("Activity:") for item in matching)
    assert any(item.startswith("Scenery:") for item in matching)


def test_search_destinations_rejects_invalid_top_k():
    planner = TripPlanner.__new__(TripPlanner)

    with pytest.raises(ValueError, match="top_k"):
        planner.search_destinations("mountain trip", top_k=0)


def test_search_destinations_rejects_invalid_candidate_k():
    planner = TripPlanner.__new__(TripPlanner)

    with pytest.raises(ValueError, match="candidate_k"):
        planner.search_destinations("mountain trip", top_k=3, candidate_k=0)
