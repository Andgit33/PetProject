from __future__ import annotations

from typing import Dict, List

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.app.components.cards import render_chips, render_score_badge
from src.app.state import clamp_progress_value, get_cached_result, toggle_comparison
from src.ui_utils import infer_budget_level


def _selected_results() -> List[Dict]:
    names = st.session_state.get("comparison_list", [])
    selected = []
    for name in names:
        result = get_cached_result(name)
        if result:
            selected.append(result)
    return selected


def _best_for_label(result: Dict) -> str:
    dimensions = {
        "Activities": float(result.get("activities_score", 0.0)),
        "Scenery": float(result.get("scenery_score", 0.0)),
        "Amenities": float(result.get("amenities_score", 0.0)),
        "Location": float(result.get("location_score", 0.0)),
    }
    best = max(dimensions.items(), key=lambda item: item[1])[0]
    return f"Best for {best}"


def _metric_winners(results: List[Dict]) -> Dict[str, str]:
    metric_map = {
        "Overall": "score",
        "Activities": "activities_score",
        "Scenery": "scenery_score",
        "Amenities": "amenities_score",
        "Location": "location_score",
    }

    winners: Dict[str, str] = {}
    for label, metric_key in metric_map.items():
        winner = max(results, key=lambda item: float(item.get(metric_key, 0.0)))
        winners[label] = winner.get("destination", "-")
    return winners


def _render_radar(results: List[Dict]) -> None:
    dimensions = ["Activities", "Scenery", "Amenities", "Location", "Overall"]
    fig = go.Figure()

    for result in results:
        values = [
            clamp_progress_value(float(result.get("activities_score", 0.0))),
            clamp_progress_value(float(result.get("scenery_score", 0.0))),
            clamp_progress_value(float(result.get("amenities_score", 0.0))),
            clamp_progress_value(float(result.get("location_score", 0.0))),
            clamp_progress_value(float(result.get("score", 0.0))),
        ]
        fig.add_trace(
            go.Scatterpolar(
                r=values,
                theta=dimensions,
                fill="toself",
                name=result.get("destination", "Unknown"),
            )
        )

    fig.update_layout(
        polar={"radialaxis": {"visible": True, "range": [0, 1]}},
        showlegend=True,
        height=420,
        margin={"l": 16, "r": 16, "t": 16, "b": 16},
    )
    st.plotly_chart(fig, use_container_width=True)


def _render_table(results: List[Dict]) -> None:
    rows = []
    for result in results:
        data = result.get("full_data", {})
        rows.append(
            {
                "Destination": result.get("destination", "-"),
                "Overall": f"{float(result.get('score', 0.0)):.1%}",
                "Country": data.get("country", "-"),
                "Budget": infer_budget_level(data),
                "Best Season": ", ".join(data.get("best_season", [])[:2]) or "Any",
                "Best For": _best_for_label(result),
            }
        )

    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


def render_compare_tab() -> None:
    st.subheader("Comparison Studio")
    st.caption("Persistent shortlist with side-by-side scoring and winner badges.")

    results = _selected_results()
    if len(results) < 2:
        st.info("Select at least two destinations from Planner or Explore mode to compare.")
        return

    cols = st.columns(len(results))
    for col, result in zip(cols, results):
        with col, st.container():
            st.markdown(f"### {result.get('destination', '-')}")
            render_score_badge(float(result.get("score", 0.0)))
            render_chips(
                [
                    ("Best For", _best_for_label(result)),
                    ("Location", str(result.get("location", "-"))),
                ]
            )
            if st.button("Remove", key=f"compare_remove_{result.get('destination', '-')}", use_container_width=True):
                toggle_comparison(result.get("destination", ""))
                st.rerun()

    winners = _metric_winners(results)
    winner_chips = [(metric, destination) for metric, destination in winners.items()]
    render_chips(winner_chips)

    _render_radar(results)
    _render_table(results)
