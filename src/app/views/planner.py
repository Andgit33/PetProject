from __future__ import annotations

from html import escape
from typing import Dict, List

import streamlit as st

from src.app.components.cards import (
    render_destination_map,
    render_destination_snapshot,
    render_dimension_bars,
    render_score_badge,
)
from src.app.models import SearchFilters, SearchRequest
from src.app.services.search_service import SearchService
from src.app.state import (
    QUERY_SUGGESTIONS,
    WEIGHT_STATE_KEYS,
    clamp_progress_value,
    get_current_weights,
    normalize_weights,
    save_state_to_query_params,
    set_query_from_random,
    toggle_comparison,
    upsert_results_cache,
)
from src.ui_utils import get_country_options


def _enforce_weight_budget() -> None:
    weights = get_current_weights()
    total = sum(weights.values())
    if total <= 1.0001:
        return

    normalized = normalize_weights(weights)
    for aspect, state_key in WEIGHT_STATE_KEYS.items():
        st.session_state[state_key] = float(normalized[aspect])

    st.rerun()


def _build_trip_brief(results: List[Dict], query_text: str) -> str:
    lines = ["# Road Trip Brief", "", f"**Query:** {query_text}", ""]
    for idx, result in enumerate(results, 1):
        data = result.get("full_data", {})
        lines.extend(
            [
                f"## {idx}. {result['destination']}",
                f"- Match score: {float(result['score']):.1%}",
                f"- Location: {result.get('location', '-')}, {data.get('country', '-')}",
                f"- Best season: {', '.join(data.get('best_season', [])) or 'Any'}",
                f"- Highlights: {', '.join(data.get('activities', [])[:4])}",
                "",
            ]
        )
    return "\n".join(lines)


def _apply_pending_query_text() -> None:
    pending = st.session_state.get("_pending_query_text")
    if pending is None:
        return
    st.session_state.query_text = pending
    st.session_state._pending_query_text = None


def _render_hero() -> None:
    st.markdown(
        """
        <div class="hero-wrap">
            <div class="hero-kicker">Road Trip Planner 3.0</div>
            <h1>Design your next unforgettable route</h1>
            <p class="hero-sub">Semantic ranking, score controls, and map-first discovery in one workspace.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_query_controls() -> None:
    st.subheader("Trip Prompt")
    st.caption("Suggestion chips")
    if hasattr(st, "pills"):
        picked = st.pills(
            "Suggestion chips",
            options=QUERY_SUGGESTIONS,
            selection_mode="single",
            label_visibility="collapsed",
        )
        if picked and picked != st.session_state.get("_last_suggestion_pick"):
            st.session_state._last_suggestion_pick = picked
            st.session_state._pending_query_text = picked
            st.rerun()
    else:
        suggestion_cols = st.columns(len(QUERY_SUGGESTIONS))
        for col, suggestion in zip(suggestion_cols, QUERY_SUGGESTIONS):
            with col:
                if st.button(suggestion, key=f"suggestion_{suggestion[:20]}", use_container_width=True):
                    st.session_state._pending_query_text = suggestion
                    st.rerun()

    _apply_pending_query_text()

    col_prompt, col_actions = st.columns([5, 1])

    with col_prompt:
        st.text_area(
            "Describe your ideal trip",
            key="query_text",
            height=120,
            placeholder="Example: coastal drive with cliffs, local seafood, and photogenic stops",
        )

    with col_actions:
        st.button("Surprise", on_click=set_query_from_random, use_container_width=True)


def _render_search_controls() -> None:
    st.subheader("Ranking Controls")
    _enforce_weight_budget()

    col1, col2 = st.columns(2)

    with col1:
        st.slider("Activities", min_value=0.0, max_value=1.0, step=0.01, key="activities_weight")
        st.slider("Scenery", min_value=0.0, max_value=1.0, step=0.01, key="scenery_weight")

    with col2:
        st.slider("Amenities", min_value=0.0, max_value=1.0, step=0.01, key="amenities_weight")
        st.slider("Location", min_value=0.0, max_value=1.0, step=0.01, key="location_weight")

    normalized = normalize_weights(get_current_weights())
    st.caption("Weight budget: 100%")
    st.caption(
        "Normalized mix → "
        f"Activities {normalized['activities']:.0%}, "
        f"Scenery {normalized['scenery']:.0%}, "
        f"Amenities {normalized['amenities']:.0%}, "
        f"Location {normalized['location']:.0%}"
    )


def _render_filters() -> None:
    st.subheader("Filters")
    dynamic_countries = get_country_options()
    country_options = ["All Countries", *dynamic_countries]

    if st.session_state.filter_country not in country_options:
        st.session_state.filter_country = "All Countries"

    valid_budget = {"Any Budget", "Budget-Friendly", "Mid-Range", "Luxury"}
    if st.session_state.filter_budget not in valid_budget:
        st.session_state.filter_budget = "Any Budget"

    valid_season = {"Any Season", "Spring", "Summer", "Fall", "Winter"}
    if st.session_state.filter_season not in valid_season:
        st.session_state.filter_season = "Any Season"

    col1, col2, col3 = st.columns(3)
    with col1:
        current = st.session_state.filter_country
        safe_index = country_options.index(current) if current in country_options else 0
        st.selectbox("Country", country_options, key="filter_country", index=safe_index)
    with col2:
        st.selectbox(
            "Budget",
            ["Any Budget", "Budget-Friendly", "Mid-Range", "Luxury"],
            key="filter_budget",
        )
    with col3:
        st.selectbox(
            "Best Season",
            ["Any Season", "Spring", "Summer", "Fall", "Winter"],
            key="filter_season",
        )

    col4, col5, col6 = st.columns(3)
    with col4:
        st.number_input("Top results", min_value=1, max_value=20, key="top_k")
    with col5:
        st.number_input("Candidate pool", min_value=5, max_value=500, key="candidate_k")
    with col6:
        st.checkbox("Diversity rerank", key="diversity_mode")

    if st.session_state.diversity_mode:
        st.slider("Diversity strength", min_value=0.0, max_value=1.0, step=0.05, key="diversity_lambda")


def _search(search_service: SearchService) -> None:
    query_text = st.session_state.query_text.strip()
    if not query_text:
        st.warning("Add a trip prompt before searching.")
        return

    request = SearchRequest(
        query_text=query_text,
        top_k=int(st.session_state.top_k),
        candidate_k=int(st.session_state.candidate_k),
        weights=get_current_weights(),
        filters=SearchFilters(
            country=st.session_state.filter_country,
            budget=st.session_state.filter_budget,
            season=st.session_state.filter_season,
        ),
        diversity_mode=bool(st.session_state.diversity_mode),
        diversity_lambda=float(st.session_state.diversity_lambda),
    )

    with st.spinner("Searching destinations..."):
        results = search_service.search(request)

    st.session_state.last_results = results
    st.session_state.last_candidates = search_service.last_candidates
    st.session_state.last_query = query_text
    upsert_results_cache(search_service.last_candidates)
    save_state_to_query_params()


def _render_results() -> None:
    results: List[Dict] = st.session_state.get("last_results", [])
    query_text = st.session_state.get("last_query", st.session_state.query_text)

    if not results:
        st.info("No destinations to display yet. Run a search to see ranked recommendations.")
        return

    st.success(f"Showing {len(results)} destinations after filtering.")
    st.caption("Share tip: state is synced in URL query params. Copy your browser URL to share this exact setup.")

    top_score = max(float(result.get("score", 0.0)) for result in results)
    info_cols = st.columns(3)
    with info_cols[0]:
        st.metric("Visible Results", len(results))
    with info_cols[1]:
        st.metric("Best Match", f"{top_score:.1%}")
    with info_cols[2]:
        st.metric("Compare Shortlist", len(st.session_state.comparison_list))

    trip_brief = _build_trip_brief(results, query_text)
    download_cols = st.columns([3, 1])
    with download_cols[1]:
        st.download_button(
            label="Download Trip Brief",
            data=trip_brief,
            file_name="trip_brief.md",
            mime="text/markdown",
            key="download_trip_brief",
            use_container_width=True,
            type="secondary",
        )

    for rank, result in enumerate(results, 1):
        name = result["destination"]
        is_selected = name in st.session_state.comparison_list

        with st.container():
            col_main, col_score = st.columns([4, 1])
            with col_main:
                st.subheader(f"{rank}. {name}")
                location = escape(str(result.get("location", "")), quote=True)
                st.markdown(f"<div class='subtle-caption'>{location}</div>", unsafe_allow_html=True)
            with col_score:
                render_score_badge(float(result.get("score", 0.0)))

            score = float(result.get("score", 0.0))
            st.progress(clamp_progress_value(score), text=f"Overall similarity (raw {score:.3f})")
            render_dimension_bars(result)
            render_destination_snapshot(result)

            action_col1, action_col2, action_col3 = st.columns([1.35, 1.15, 3.0])
            with action_col1:
                toggle_label = "Add Compare" if not is_selected else "Remove Compare"
                if st.button(toggle_label, key=f"toggle_compare_{name}", use_container_width=True):
                    ok, msg = toggle_comparison(name)
                    if not ok:
                        st.warning(msg)
                    st.rerun()

            with action_col2:
                if st.button("Plan Trip", key=f"plan_trip_{name}", use_container_width=True, type="primary"):
                    st.session_state.selected_dest_for_trip = result
                    st.toast("Destination pinned. Open the Itinerary tab.")

            with action_col3:
                if result.get("matching_aspects"):
                    st.caption("Why it matched: " + ", ".join(result["matching_aspects"][:3]))

            with st.expander("Details, Highlights, and Map", expanded=False):
                st.write(result.get("full_data", {}).get("description", "No description available."))
                activities = result.get("full_data", {}).get("activities", [])
                scenery = result.get("full_data", {}).get("scenery", [])
                amenities = result.get("full_data", {}).get("amenities", [])
                if activities:
                    st.write("**Activities:**", ", ".join(activities[:8]))
                if scenery:
                    st.write("**Scenery:**", ", ".join(scenery[:8]))
                if amenities:
                    st.write("**Amenities:**", ", ".join(amenities[:8]))
                render_destination_map(result)


def render_planner_tab(search_service: SearchService) -> None:
    _render_hero()
    _render_query_controls()
    _render_search_controls()
    _render_filters()

    if st.button("Find Destinations", type="primary", use_container_width=True):
        _search(search_service)

    _render_results()
