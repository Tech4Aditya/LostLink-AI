from app.ai.encoder import normalize_text


def test_normalize_text_strips_punctuation():
    assert normalize_text("logo.") == normalize_text("logo")
    assert normalize_text("  Logo! ") == "logo"
    assert normalize_text("open-source, v2.") == "open source v2"