import src.app.state as state_module
from src.app.state import apply_toggle_selection, clamp_progress_value, normalize_weights


def test_clamp_progress_value_bounds():
    assert clamp_progress_value(-0.5) == 0.0
    assert clamp_progress_value(0.55) == 0.55
    assert clamp_progress_value(3.2) == 1.0


def test_normalize_weights_handles_zero_sum():
    weights = normalize_weights({"activities": 0.0, "scenery": 0.0, "amenities": 0.0, "location": 0.0})
    assert abs(sum(weights.values()) - 1.0) < 1e-8


def test_apply_toggle_selection_enforces_max_items():
    selected = ["A", "B", "C"]
    ok, msg = apply_toggle_selection(selected, "D", max_items=3)
    assert ok is False
    assert msg is not None

    ok_remove, _ = apply_toggle_selection(selected, "B", max_items=3)
    assert ok_remove is True
    assert selected == ["A", "C"]


def test_parse_query_param_payload_roundtrip_basics():
    from src.app.state import parse_query_param_payload

    payload = parse_query_param_payload(
        {
            "q": "coastal drive",
            "top": "7",
            "cand": "70",
            "country": "Italy",
            "budget": "Luxury",
            "season": "Summer",
            "div": "1",
            "div_l": "0.65",
            "w_act": "0.5",
            "w_sce": "0.2",
            "w_ame": "0.2",
            "w_loc": "0.1",
        }
    )

    assert payload["query_text"] == "coastal drive"
    assert payload["top_k"] == 7
    assert payload["candidate_k"] == 70
    assert payload["filter_country"] == "Italy"
    assert payload["diversity_mode"] is True
    assert payload["activities_weight"] == 0.5


def test_set_query_from_random_uses_pending_state(monkeypatch):
    class FakeStreamlit:
        def __init__(self):
            self.session_state = {}

    fake_st = FakeStreamlit()
    monkeypatch.setattr(state_module, "st", fake_st)
    monkeypatch.setattr(state_module, "get_random_query", lambda: "randomized prompt")

    state_module.set_query_from_random()

    assert fake_st.session_state["_pending_query_text"] == "randomized prompt"
    assert fake_st.session_state["_last_suggestion_pick"] is None


def test_parse_query_param_payload_clamps_ranges():
    payload = state_module.parse_query_param_payload(
        {
            "top": "999",
            "cand": "1",
            "w_act": "2",
            "w_sce": "-1",
            "div_l": "5",
        }
    )

    assert payload["top_k"] == 20
    assert payload["candidate_k"] == 5
    assert payload["activities_weight"] == 1.0
    assert payload["scenery_weight"] == 0.0
    assert payload["diversity_lambda"] == 1.0
