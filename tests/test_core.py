import io
from types import SimpleNamespace

import pytest
from PIL import Image

from quiz_app.config import ConfigError, load_settings
from quiz_app.gemini import GeminiError, GeminiService
from quiz_app.images import ImageValidationError, load_images
from quiz_app.models import Difficulty, Question, Quiz
from quiz_app.text import markdown_to_speech


# ---------- text ----------
def test_markdown_to_speech_keeps_hyphens_and_apostrophes():
    md = "## Cell Biology\n\n- **Mitochondria** is the cell's well-known *powerhouse*\n- Don't forget ATP"
    out = markdown_to_speech(md)
    assert "Cell Biology." in out
    assert "well-known" in out and "cell's" in out and "Don't" in out
    assert "#" not in out and "*" not in out


def test_markdown_to_speech_strips_links_and_code():
    out = markdown_to_speech("See [the docs](https://x.y) and `E = mc^2`\n\n```\ncode\n```")
    assert out == "See the docs and E = mc^2"


# ---------- models ----------
def _quiz() -> Quiz:
    return Quiz(
        questions=[
            Question(question="2+2?", options=["3", "4", "5", "6"], answer_index=1, explanation="Basic sum."),
            Question(question="Capital of BD?", options=["Dhaka", "Khulna"], answer_index=0, explanation="."),
        ]
    )


def test_quiz_score():
    quiz = _quiz()
    assert quiz.score([1, 0]) == 2
    assert quiz.score([0, None]) == 0
    assert quiz.questions[0].correct_option == "4"


def test_question_rejects_bad_answer_index():
    with pytest.raises(ValueError):
        Question(question="?", options=["a", "b"], answer_index=5, explanation="")


# ---------- images ----------
def _png(name="note.png", size=(20, 20)) -> io.BytesIO:
    buf = io.BytesIO()
    Image.new("RGB", size, "white").save(buf, format="PNG")
    buf.name = name
    buf.seek(0)
    return buf


def test_load_images_ok():
    imgs = load_images([_png(), _png()])
    assert len(imgs) == 2 and imgs[0].mode == "RGB"


@pytest.mark.parametrize("files", [[], [_png() for _ in range(4)]])
def test_load_images_count_limits(files):
    with pytest.raises(ImageValidationError):
        load_images(files)


def test_load_images_rejects_non_images():
    bad = io.BytesIO(b"not an image")
    bad.name = "notes.png"
    with pytest.raises(ImageValidationError, match="not a readable image"):
        load_images([bad])


# ---------- config ----------
def test_missing_api_key(monkeypatch):
    monkeypatch.setattr("quiz_app.config.load_dotenv", lambda: None)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(ConfigError):
        load_settings()


def test_user_key_overrides_server_key(monkeypatch):
    monkeypatch.setattr("quiz_app.config.load_dotenv", lambda: None)
    monkeypatch.setenv("GEMINI_API_KEY", "server")
    assert load_settings("  mine  ").api_key == "mine"
    assert load_settings("").api_key == "server"


def test_model_override(monkeypatch):
    monkeypatch.setattr("quiz_app.config.load_dotenv", lambda: None)
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-custom")
    assert load_settings().model == "gemini-custom"


# ---------- gemini service (mocked, no network) ----------
class FakeModels:
    def __init__(self, response=None, error=None):
        self.response, self.error, self.calls = response, error, []

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return self.response


def _service(response=None, error=None):
    from quiz_app.config import Settings

    models = FakeModels(response, error)
    return GeminiService(Settings(api_key="k"), client=SimpleNamespace(models=models)), models


def test_summarize_returns_text():
    svc, models = _service(SimpleNamespace(text="## Notes\n- point", parsed=None))
    assert svc.summarize([Image.new("RGB", (5, 5))]) == "## Notes\n- point"
    assert models.calls[0]["model"] == "gemini-3-flash-preview"


def test_make_quiz_parses_json_fallback():
    quiz_json = _quiz().model_dump_json()
    svc, models = _service(SimpleNamespace(text=quiz_json, parsed=None))
    quiz = svc.make_quiz([Image.new("RGB", (5, 5))], Difficulty.HARD, count=2)
    assert len(quiz.questions) == 2
    cfg = models.calls[0]["config"]
    assert cfg.response_mime_type == "application/json"


def test_make_quiz_bad_json_raises():
    svc, _ = _service(SimpleNamespace(text="oops", parsed=None))
    with pytest.raises(GeminiError):
        svc.make_quiz([Image.new("RGB", (5, 5))], Difficulty.EASY)


def test_api_errors_are_wrapped():
    svc, _ = _service(error=RuntimeError("quota exceeded"))
    with pytest.raises(GeminiError, match="quota exceeded"):
        svc.summarize([Image.new("RGB", (5, 5))])
