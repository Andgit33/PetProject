from src.app.models import SearchFilters, SearchRequest
from src.app.services.search_service import SearchService


class FakePlanner:
    def __init__(self):
        self.weights = {
            "activities": 0.4,
            "scenery": 0.3,
            "amenities": 0.2,
            "location": 0.1,
        }
        self.calls = []

    def search_destinations(self, query_text, top_k, candidate_k=None, diversity_mode=False, diversity_lambda=0.75):
        self.calls.append(
            {
                "query_text": query_text,
                "top_k": top_k,
                "candidate_k": candidate_k,
                "diversity_mode": diversity_mode,
                "diversity_lambda": diversity_lambda,
            }
        )
        return [
            {
                "destination": "Tokyo",
                "location": "Kanto",
                "score": 0.9,
                "activities_score": 0.9,
                "scenery_score": 0.7,
                "amenities_score": 0.8,
                "location_score": 0.6,
                "full_data": {"country": "Japan", "best_season": ["spring"], "amenities": []},
            },
            {
                "destination": "Cinque Terre",
                "location": "Liguria",
                "score": 0.65,
                "activities_score": 0.62,
                "scenery_score": 0.71,
                "amenities_score": 0.5,
                "location_score": 0.41,
                "full_data": {"country": "Italy", "best_season": ["summer"], "amenities": []},
            },
            {
                "destination": "Banff",
                "location": "Alberta",
                "score": 0.61,
                "activities_score": 0.7,
                "scenery_score": 0.63,
                "amenities_score": 0.4,
                "location_score": 0.35,
                "full_data": {"country": "Canada", "best_season": ["winter"], "amenities": []},
            },
        ]


def test_candidate_pool_filtering_returns_later_match():
    planner = FakePlanner()
    service = SearchService(planner=planner)

    request = SearchRequest(
        query_text="coastal towns",
        top_k=1,
        candidate_k=10,
        filters=SearchFilters(country="Italy", budget="Any Budget", season="Any Season"),
    )

    results = service.search(request)

    assert len(results) == 1
    assert results[0]["destination"] == "Cinque Terre"
    assert planner.calls[0]["top_k"] == 10
    assert planner.calls[0]["candidate_k"] == 10


def test_diversity_flags_forwarded_to_planner():
    planner = FakePlanner()
    service = SearchService(planner=planner)

    request = SearchRequest(
        query_text="mountain drives",
        top_k=2,
        candidate_k=10,
        diversity_mode=True,
        diversity_lambda=0.55,
    )

    service.search(request)

    assert planner.calls[0]["diversity_mode"] is True
    assert planner.calls[0]["diversity_lambda"] == 0.55
