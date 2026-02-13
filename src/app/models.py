from dataclasses import dataclass, field
from typing import Dict

from src.config import MATCH_WEIGHTS


@dataclass
class SearchFilters:
    country: str = "All Countries"
    budget: str = "Any Budget"
    season: str = "Any Season"


@dataclass
class SearchRequest:
    query_text: str
    top_k: int = 5
    candidate_k: int = 124
    weights: Dict[str, float] = field(default_factory=lambda: MATCH_WEIGHTS.copy())
    filters: SearchFilters = field(default_factory=SearchFilters)
    diversity_mode: bool = False
    diversity_lambda: float = 0.75


DestinationResult = Dict[str, object]
