"""Run the Streamlit app headlessly; Gemini is never called."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    monkeypatch.setattr("dotenv.load_dotenv", lambda *a, **k: None)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr("quiz_app.speech.synthesize", lambda md, lang="en": b"ID3fake")


def _app() -> AppTest:
    return AppTest.from_file(APP, default_timeout=30)


def test_app_starts_with_empty_state_and_key_field():
    at = _app().run()
    assert not at.exception
    assert any(b.label == "👀 Try the example" for b in at.button)
    assert at.text_input[0].label == "Your Gemini API key"


def test_key_field_hidden_when_server_key_set(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "server-key")
    at = _app().run()
    assert not at.exception
    assert len(at.text_input) == 0


def test_generate_without_key_asks_for_one():
    at = _app().run()
    next(b for b in at.button if b.label.startswith("✨")).click().run()
    assert not at.exception
    assert any("No Gemini API key" in w.value for w in at.warning)


def test_generate_without_images_warns(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "server-key")
    at = _app().run()
    next(b for b in at.button if b.label.startswith("✨")).click().run()
    assert any("at least one image" in w.value for w in at.warning)


def test_example_quiz_flow():
    at = _app().run()
    next(b for b in at.button if b.label == "👀 Try the example").click().run()
    assert not at.exception
    assert len(at.tabs) == 3
    assert len(at.radio) == 4
    at.radio[0].set_value(1)  # correct
    at.radio[1].set_value(0)  # wrong
    at.radio[2].set_value(1)  # correct
    at.radio[3].set_value(0)  # correct
    at.button(key="FormSubmitter:quiz-Check answers").click().run()
    assert not at.exception
    assert any("3/4" in m.value for m in at.markdown)
    assert len(at.expander) == 4

    next(b for b in at.button if b.label == "🔁 Retake quiz").click().run()
    assert not at.exception
    assert all(r.value is None for r in at.radio)
