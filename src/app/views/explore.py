from __future__ import annotations

from typing import Dict, List

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.app.components.cards import render_chips, render_score_badge
from src.app.services.search_service import SearchService
from src.app.state import get_cached_result, toggle_comparison, upsert_results_cache


def _candidate_from_destination(dest: Dict) -> Dict:
    return {
        "destination": dest.get("name", "Unknown"),
        "location": dest.get("location", "N/A"),
        "score": 0.0,
        "activities_score": 0.0,
        "scenery_score": 0.0,
        "amenities_score": 0.0,
        "location_score": 0.0,
        "matching_aspects": [],
        "full_data": dest,
    }


def _load_candidates(search_service: SearchService) -> List[Dict]:
    candidates = st.session_state.get("last_candidates", [])
    if candidates:
        return candidates

    all_destinations = search_service.all_destinations()
    synthesized = [_candidate_from_destination(dest) for dest in all_destinations]
    upsert_results_cache(synthesized)
    return synthesized


def render_explore_tab(search_service: SearchService) -> None:
    st.subheader("Explore Mode")
    st.caption("Map-first browsing with fast compare and itinerary actions.")

    candidates = _load_candidates(search_service)
    if not candidates:
        st.info("No destinations available to explore.")
        return

    rows = []
    for item in candidates:
        data = item.get("full_data", {})
        if data.get("latitude") is None or data.get("longitude") is None:
            continue
        rows.append(
            {
                "name": item.get("destination"),
                "country": data.get("country", "-"),
                "lat": data.get("latitude"),
                "lon": data.get("longitude"),
                "score": float(item.get("score", 0.0)),
            }
        )

    if not rows:
        st.info("No geocoded destinations available for map rendering.")
        return

    df = pd.DataFrame(rows)
    fig = go.Figure(
        go.Scattermapbox(
            lat=df["lat"],
            lon=df["lon"],
            mode="markers",
            marker={"size": 10, "color": df["score"], "colorscale": "Reds", "showscale": True},
            text=df.apply(lambda row: f"{row['name']} ({row['country']})", axis=1),
            hovertemplate="%{text}<br>Raw score: %{marker.color:.3f}<extra></extra>",
        )
    )
    fig.update_layout(
        mapbox={"style": "open-street-map", "zoom": 1.2, "center": {"lat": 20, "lon": 0}},
        margin={"l": 0, "r": 0, "t": 0, "b": 0},
        height=460,
    )
    st.plotly_chart(fig, use_container_width=True)

    name_options = sorted(df["name"].tolist())
    selected_name = st.selectbox("Spotlight destination", name_options, key="explore_selected_name")
    selected = get_cached_result(selected_name)

    if not selected:
        st.info("Select a destination to inspect details.")
        return

    data = selected.get("full_data", {})
    with st.container():
        col_left, col_right = st.columns([3, 1])
        with col_left:
            st.markdown(f"### {selected_name}")
            st.caption(f"{selected.get('location', '-')}, {data.get('country', '-')}")
            render_chips(
                [
                    ("Best Season", ", ".join(data.get("best_season", [])[:2]) or "Any"),
                    ("Activities", str(len(data.get("activities", [])))),
                    ("Nearby", str(len(data.get("nearby_attractions", [])))),
                ]
            )
        with col_right:
            render_score_badge(float(selected.get("score", 0.0)))

        action1, action2 = st.columns(2)
        with action1:
            if st.button("Add/Remove Compare", key=f"explore_toggle_{selected_name}", use_container_width=True):
                ok, msg = toggle_comparison(selected_name)
                if not ok:
                    st.warning(msg)
                else:
                    st.toast("Comparison list updated.")
                    st.rerun()
        with action2:
            if st.button("Pin for Itinerary", key=f"explore_pin_{selected_name}", use_container_width=True, type="primary"):
                st.session_state.selected_dest_for_trip = selected
                st.toast("Pinned. Open the Itinerary tab.")

        st.write(data.get("description", "No description available."))
