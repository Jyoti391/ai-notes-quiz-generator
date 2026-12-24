"""Run the Streamlit app headlessly with Gemini and text-to-speech mocked."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def test_app_starts_with_instructions():
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    assert "Upload up to three photos" in at.info[0].value


def test_generate_without_images_warns(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.button[0].click().run()
    assert not at.exception
    assert any("at least one image" in w.value for w in at.warning)


def test_quiz_flow_with_mocked_result(monkeypatch):
    from quiz_app.models import Question, Quiz

    quiz = Quiz(
        questions=[
            Question(question="2+2?", options=["3", "4", "5", "6"], answer_index=1, explanation="Sum."),
            Question(
                question="Sky?", options=["Blue", "Green", "Red", "Black"], answer_index=0, explanation="."
            ),
        ]
    )
    at = AppTest.from_file(APP, default_timeout=30)
    at.session_state["result"] = {
        "key": "x",
        "summary": "## Notes\n- **Point** one",
        "quiz": quiz.model_dump(),
        "audio": None,
        "difficulty": "Medium",
    }
    at.run()
    assert not at.exception
    assert len(at.radio) == 2
    at.radio[0].set_value(1)
    at.radio[1].set_value(2)
    at.button(key="FormSubmitter:quiz-Check answers").click().run()
    assert at.metric[0].value == "1 / 2"
    assert len(at.success) == 1 and len(at.error) == 1


@pytest.fixture(autouse=True)
def _no_dotenv(monkeypatch):
    monkeypatch.setattr("dotenv.load_dotenv", lambda *a, **k: None)
