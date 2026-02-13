from __future__ import annotations

from html import escape
from typing import Dict, Iterable, Tuple

import pandas as pd
import streamlit as st

from src.app.state import clamp_progress_value
from src.ui_utils import infer_budget_level


def escape_text(value: object) -> str:
    """Escape dynamic text before injecting into HTML-enabled markdown blocks."""
    if value is None:
        return ""
    return escape(str(value), quote=True)


def score_tier(score: float) -> Tuple[str, str, str]:
    if score >= 0.75:
        return "Excellent", "#166534", "#e8f7ee"
    if score >= 0.55:
        return "Great", "#15803d", "#edf9f1"
    if score >= 0.35:
        return "Good", "#b45309", "#fff7e8"
    return "Niche", "#475569", "#f1f5f9"


def render_score_badge(score: float) -> None:
    tier, color, bg = score_tier(score)
    st.markdown(
        (
            "<div class='score-pill' style='background:{bg}; color:{color}; border-color:{color}55;'>"
            "{tier} · {score:.1%}"
            "</div>"
        ).format(bg=bg, color=color, tier=tier, score=score),
        unsafe_allow_html=True,
    )


def render_chip(label: str, value: str) -> None:
    safe_label = escape_text(label)
    safe_value = escape_text(value)
    st.markdown(
        f"<span class='chip'><strong>{safe_label}:</strong> {safe_value}</span>",
        unsafe_allow_html=True,
    )


def render_chips(items: Iterable[Tuple[str, str]]) -> None:
    chips = []
    for label, value in items:
        if not value:
            continue
        safe_label = escape_text(label)
        safe_value = escape_text(value)
        chips.append(f"<span class='chip'><strong>{safe_label}:</strong> {safe_value}</span>")
    if chips:
        st.markdown("".join(chips), unsafe_allow_html=True)


def render_dimension_bars(result: Dict[str, object]) -> None:
    cols = st.columns(4)
    rows = [
        ("Activities", float(result.get("activities_score", 0.0)), "#15803d"),
        ("Scenery", float(result.get("scenery_score", 0.0)), "#b45309"),
        ("Amenities", float(result.get("amenities_score", 0.0)), "#7c3aed"),
        ("Location", float(result.get("location_score", 0.0)), "#475569"),
    ]
    for col, (label, raw_value, color) in zip(cols, rows):
        with col:
            pct = clamp_progress_value(raw_value) * 100
            st.markdown(
                (
                    "<div class='dim-label'>{label}</div>"
                    "<div class='dim-track'><div class='dim-fill' style='width:{pct:.1f}%; background:{color};'></div></div>"
                    "<div class='dim-meta'>{pct:.0f}% · raw {raw:.2f}</div>"
                ).format(label=label, pct=pct, color=color, raw=raw_value),
                unsafe_allow_html=True,
            )


def render_destination_snapshot(result: Dict[str, object]) -> None:
    data = result.get("full_data", {})
    budget = infer_budget_level(data)

    render_chips(
        [
            ("Budget", budget),
            ("Country", str(data.get("country", "-"))),
            (
                "Best Season",
                ", ".join(data.get("best_season", [])[:2]) if data.get("best_season") else "Any",
            ),
        ]
    )


def render_destination_map(result: Dict[str, object]) -> None:
    data = result.get("full_data", {})
    lat = data.get("latitude")
    lon = data.get("longitude")
    if lat is None or lon is None:
        st.info("Map unavailable for this destination.")
        return

    st.map(pd.DataFrame({"lat": [lat], "lon": [lon]}), zoom=6)
