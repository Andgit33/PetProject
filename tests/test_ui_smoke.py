import UI


def test_ui_entrypoint_exists():
    assert callable(UI.main)
