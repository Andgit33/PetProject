from __future__ import annotations

from typing import Iterable, List

from src.app.models import DestinationResult, SearchFilters, SearchRequest
from src.app.state import normalize_weights
from src.query import TripPlanner
from src.ui_utils import infer_budget_level


class SearchService:
    """Application service to encapsulate search + filtering workflow."""

    def __init__(self, planner: TripPlanner | None = None):
        self.planner = planner or TripPlanner()
        self.last_candidates: List[DestinationResult] = []

    @staticmethod
    def _matches_filters(result: DestinationResult, filters: SearchFilters) -> bool:
        dest_data = result.get("full_data", {})

        if filters.country != "All Countries" and dest_data.get("country") != filters.country:
            return False

        if filters.budget != "Any Budget":
            if infer_budget_level(dest_data) != filters.budget:
                return False

        if filters.season != "Any Season":
            desired = filters.season.lower()
            seasons = [season.lower() for season in dest_data.get("best_season", [])]
            if not any(desired in season for season in seasons):
                return False

        return True

    def _apply_filters(
        self,
        results: Iterable[DestinationResult],
        filters: SearchFilters,
    ) -> List[DestinationResult]:
        return [result for result in results if self._matches_filters(result, filters)]

    def search(self, request: SearchRequest) -> List[DestinationResult]:
        weights = normalize_weights(request.weights)
        candidate_k = max(int(request.candidate_k), int(request.top_k))

        original_weights = self.planner.weights.copy()
        self.planner.weights = weights

        try:
            candidates = self.planner.search_destinations(
                query_text=request.query_text,
                top_k=candidate_k,
                candidate_k=candidate_k,
                diversity_mode=request.diversity_mode,
                diversity_lambda=request.diversity_lambda,
            )
        finally:
            self.planner.weights = original_weights

        self.last_candidates = candidates
        filtered = self._apply_filters(candidates, request.filters)
        return filtered[: int(request.top_k)]

    def all_destinations(self) -> List[dict]:
        return list(self.planner.index.destinations)
