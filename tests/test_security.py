from src.app.components.cards import escape_text


def test_escape_text_escapes_html_tags():
    payload = "<img src=x onerror=alert(1)>"
    escaped = escape_text(payload)
    assert escaped == "&lt;img src=x onerror=alert(1)&gt;"


def test_escape_text_handles_none():
    assert escape_text(None) == ""
