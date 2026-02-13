from typing import Dict, Iterable, Mapping

import streamlit as st

from src.config import MATCH_WEIGHTS
from src.ui_utils import get_random_query

DEFAULT_PROMPT = (
    "I want to drive along the coast, stopping at charming seaside towns, "
    "lighthouses, and beaches. I'd like spots where I can walk on cliffs, take photos, "
    "and enjoy fresh seafood."
)

QUERY_SUGGESTIONS = [
    "Scenic mountain road trip with hiking and small alpine towns",
    "Warm beach itinerary with snorkeling, sunsets, and seafood",
    "Historic cities with museums, local markets, and walkable neighborhoods",
    "Family-friendly route with easy activities and nature viewpoints",
]

WEIGHT_STATE_KEYS = {
    "activities": "activities_weight",
    "scenery": "scenery_weight",
    "amenities": "amenities_weight",
    "location": "location_weight",
}

MAX_COMPARE_ITEMS = 3


def _first_value(value: object, default: str = "") -> str:
    if value is None:
        return default
    if isinstance(value, list):
        return str(value[0]) if value else default
    return str(value)


def clamp_progress_value(value: float) -> float:
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return 0.0
    return max(0.0, min(1.0, numeric))


def normalize_weights(weights: Mapping[str, float]) -> Dict[str, float]:
    cleaned = {k: max(0.0, float(v)) for k, v in weights.items()}
    total = sum(cleaned.values())
    if total <= 1e-8:
        return MATCH_WEIGHTS.copy()
    return {k: v / total for k, v in cleaned.items()}


def get_current_weights() -> Dict[str, float]:
    return {
        aspect: float(st.session_state.get(state_key, MATCH_WEIGHTS[aspect]))
        for aspect, state_key in WEIGHT_STATE_KEYS.items()
    }


def set_query_from_random() -> None:
    st.session_state["_pending_query_text"] = get_random_query()
    st.session_state["_last_suggestion_pick"] = None


def apply_toggle_selection(
    selected: list[str],
    destination_name: str,
    max_items: int = MAX_COMPARE_ITEMS,
) -> tuple[bool, str | None]:
    if destination_name in selected:
        selected.remove(destination_name)
        return True, None

    if len(selected) >= max_items:
        return False, f"You can compare up to {max_items} destinations."

    selected.append(destination_name)
    return True, None


def toggle_comparison(destination_name: str) -> tuple[bool, str | None]:
    selected = st.session_state.comparison_list
    return apply_toggle_selection(selected, destination_name, max_items=MAX_COMPARE_ITEMS)


def serialize_state_for_query_params() -> Dict[str, str]:
    weights = normalize_weights(get_current_weights())

    return {
        "q": st.session_state.query_text,
        "top": str(int(st.session_state.top_k)),
        "cand": str(int(st.session_state.candidate_k)),
        "country": st.session_state.filter_country,
        "budget": st.session_state.filter_budget,
        "season": st.session_state.filter_season,
        "div": "1" if st.session_state.diversity_mode else "0",
        "div_l": f"{float(st.session_state.diversity_lambda):.2f}",
        "w_act": f"{weights['activities']:.4f}",
        "w_sce": f"{weights['scenery']:.4f}",
        "w_ame": f"{weights['amenities']:.4f}",
        "w_loc": f"{weights['location']:.4f}",
    }


def parse_query_param_payload(params: Mapping[str, object]) -> Dict[str, object]:
    payload: Dict[str, object] = {}
    query = _first_value(params.get("q"))
    if query:
        payload["query_text"] = query

    top_value = _first_value(params.get("top"))
    if top_value:
        try:
            payload["top_k"] = max(1, min(20, int(top_value)))
        except ValueError:
            pass
    candidate_value = _first_value(params.get("cand"))
    if candidate_value:
        try:
            payload["candidate_k"] = max(5, min(500, int(candidate_value)))
        except ValueError:
            pass

    for state_key, raw_value in {
        "activities_weight": _first_value(params.get("w_act")),
        "scenery_weight": _first_value(params.get("w_sce")),
        "amenities_weight": _first_value(params.get("w_ame")),
        "location_weight": _first_value(params.get("w_loc")),
    }.items():
        if not raw_value:
            continue
        try:
            payload[state_key] = max(0.0, min(1.0, float(raw_value)))
        except ValueError:
            continue

    country = _first_value(params.get("country"))
    budget = _first_value(params.get("budget"))
    season = _first_value(params.get("season"))
    if country:
        payload["filter_country"] = country
    if budget:
        payload["filter_budget"] = budget
    if season:
        payload["filter_season"] = season

    payload["diversity_mode"] = _first_value(params.get("div"), "0") == "1"

    diversity_lambda = _first_value(params.get("div_l"))
    if diversity_lambda:
        try:
            payload["diversity_lambda"] = max(0.0, min(1.0, float(diversity_lambda)))
        except ValueError:
            pass

    return payload


def save_state_to_query_params() -> None:
    params = serialize_state_for_query_params()
    st.query_params.clear()
    for key, value in params.items():
        if value:
            st.query_params[key] = value


def load_state_from_query_params() -> None:
    if st.session_state.get("_query_params_loaded", False):
        return

    params = dict(st.query_params)
    if not params:
        st.session_state._query_params_loaded = True
        return

    payload = parse_query_param_payload(params)
    for key, value in payload.items():
        st.session_state[key] = value

    st.session_state._query_params_loaded = True


def init_session_state() -> None:
    defaults: Dict[str, object] = {
        "query_text": DEFAULT_PROMPT,
        "activities_weight": MATCH_WEIGHTS["activities"],
        "scenery_weight": MATCH_WEIGHTS["scenery"],
        "amenities_weight": MATCH_WEIGHTS["amenities"],
        "location_weight": MATCH_WEIGHTS["location"],
        "filter_country": "All Countries",
        "filter_budget": "Any Budget",
        "filter_season": "Any Season",
        "top_k": 5,
        "candidate_k": 124,
        "diversity_mode": False,
        "diversity_lambda": 0.75,
        "last_results": [],
        "last_candidates": [],
        "last_query": "",
        "comparison_list": [],
        "result_cache_by_name": {},
        "selected_dest_for_trip": None,
        "_pending_query_text": None,
        "_last_suggestion_pick": None,
        "_query_params_loaded": False,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

    load_state_from_query_params()


def upsert_results_cache(results: Iterable[dict]) -> None:
    cache = st.session_state.result_cache_by_name
    for result in results:
        name = result.get("destination")
        if name:
            cache[name] = result


def get_cached_result(destination_name: str) -> dict | None:
    return st.session_state.result_cache_by_name.get(destination_name)
