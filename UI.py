import streamlit as st

from src.app.services.search_service import SearchService
from src.app.state import get_current_weights, init_session_state, normalize_weights
from src.app.theme import inject_theme
from src.app.views.compare import render_compare_tab
from src.app.views.explore import render_explore_tab
from src.app.views.itinerary import render_itinerary_tab
from src.app.views.planner import render_planner_tab


@st.cache_resource
def get_search_service() -> SearchService:
    return SearchService()


def _render_sidebar() -> None:
    st.sidebar.header("Road Trip Planner")
    st.sidebar.caption("Professional discovery workspace for scenic travel planning.")

    normalized = normalize_weights(get_current_weights())
    st.sidebar.subheader("Current Weight Mix")
    for label, value in normalized.items():
        st.sidebar.progress(value, text=f"{label.title()} {value:.0%}")

    st.sidebar.subheader("Workflow")
    st.sidebar.markdown(
        """
        1. Write a prompt in **Planner** and run search.
        2. Browse destinations in **Explore**.
        3. Shortlist in **Compare Studio**.
        4. Build a loop route in **Itinerary**.
        """
    )


def main() -> None:
    st.set_page_config(page_title="Road Trip Planner 3.0", layout="wide")
    inject_theme()
    init_session_state()

    search_service = get_search_service()

    planner_tab, explore_tab, compare_tab, itinerary_tab = st.tabs(
        ["Planner", "Explore", "Compare Studio", "Itinerary"]
    )

    with planner_tab:
        render_planner_tab(search_service)

    with explore_tab:
        render_explore_tab(search_service)

    with compare_tab:
        render_compare_tab()

    with itinerary_tab:
        render_itinerary_tab(search_service)

    _render_sidebar()


if __name__ == "__main__":
    main()
