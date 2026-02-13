from __future__ import annotations

from typing import Dict, List

import plotly.graph_objects as go
import streamlit as st

from src.app.services.search_service import SearchService
from src.ui_utils import find_nearby_destinations, sort_destinations_by_bearing


def _route_map(target: Dict, stops: List[Dict]) -> go.Figure:
    latitudes = [target["full_data"]["latitude"]]
    longitudes = [target["full_data"]["longitude"]]
    labels = [f"Start: {target['destination']}"]

    for stop in stops:
        data = stop["destination"]
        latitudes.append(data["latitude"])
        longitudes.append(data["longitude"])
        labels.append(data["name"])

    # Return to start
    latitudes.append(target["full_data"]["latitude"])
    longitudes.append(target["full_data"]["longitude"])
    labels.append(f"Return: {target['destination']}")

    fig = go.Figure()
    fig.add_trace(
        go.Scattermapbox(
            mode="lines+markers+text",
            lat=latitudes,
            lon=longitudes,
            text=labels,
            textposition="top right",
            marker={"size": 10, "color": ["#9f1239"] + ["#dc2626"] * (len(stops)) + ["#9f1239"]},
            line={"width": 2, "color": "#be123c"},
            hovertemplate="%{text}<extra></extra>",
        )
    )
    fig.update_layout(
        mapbox={
            "style": "open-street-map",
            "zoom": 4,
            "center": {
                "lat": target["full_data"]["latitude"],
                "lon": target["full_data"]["longitude"],
            },
        },
        margin={"l": 0, "r": 0, "t": 0, "b": 0},
        height=480,
    )
    return fig


def render_itinerary_tab(search_service: SearchService) -> None:
    st.subheader("Road Trip Itinerary")
    st.caption("Build a loop route around a selected destination.")

    target = st.session_state.get("selected_dest_for_trip")
    if not target:
        st.info("Pin a destination from Planner or Explore to build an itinerary.")
        return

    if target["full_data"].get("latitude") is None or target["full_data"].get("longitude") is None:
        st.warning("Pinned destination has no coordinates.")
        return

    with st.container():
        st.markdown(f"### Base Destination: {target['destination']}")
        st.caption(target["full_data"].get("description", ""))
        max_distance = st.slider("Max stop distance (km)", min_value=100, max_value=1200, value=500, step=50)
        max_stops = st.slider("Number of stops", min_value=1, max_value=6, value=3, step=1)

    all_destinations = search_service.all_destinations()
    nearby = find_nearby_destinations(
        target_dest=target["full_data"],
        all_destinations=all_destinations,
        max_distance_km=max_distance,
        max_results=max_stops,
    )

    # Use the existing bearing helper to create a cleaner loop order.
    ordered_stops = sort_destinations_by_bearing(target["full_data"], nearby)

    if not ordered_stops:
        st.info("No nearby stops found for this distance range.")
        return

    with st.container():
        st.plotly_chart(_route_map(target, ordered_stops), use_container_width=True)

    with st.container():
        st.markdown("### Stop-by-stop")
        st.write(f"**1.** {target['destination']} (start)")
        for idx, stop in enumerate(ordered_stops, 2):
            stop_data = stop["destination"]
            st.write(f"**{idx}.** {stop_data.get('name', 'Unknown')} · ~{int(stop['distance'])} km")
            st.caption(stop_data.get("description", ""))
        st.write(f"**{len(ordered_stops) + 2}.** Return to {target['destination']}")
