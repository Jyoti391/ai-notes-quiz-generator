"""Streamlit UI for the AI Notes Summary & Quiz Generator."""

from __future__ import annotations

import hashlib
import os

import streamlit as st

from quiz_app import ui
from quiz_app.config import ConfigError, load_settings, server_api_key
from quiz_app.gemini import GeminiError, GeminiService
from quiz_app.images import ALLOWED_TYPES, MAX_IMAGES, ImageValidationError, load_images
from quiz_app.models import Difficulty, Quiz
from quiz_app.sample import SAMPLE_IMAGE, SAMPLE_QUIZ, SAMPLE_SUMMARY
from quiz_app.speech import LANGUAGES, synthesize

st.set_page_config(
    page_title="Notes → Quiz · AI study assistant",
    page_icon="📝",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={"About": "Turn photos of notes into summaries, audio and quizzes with Google Gemini."},
)


def use_hosted_secret() -> None:
    """On Streamlit Community Cloud the key lives in st.secrets; expose it like a local .env."""
    try:
        key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:  # no secrets file configured
        key = ""
    if key and not os.getenv("GEMINI_API_KEY"):
        os.environ["GEMINI_API_KEY"] = key


def inputs_key(files, difficulty: Difficulty, count: int, lang: str) -> str:
    """Fingerprint the inputs so we can tell when the results are out of date."""
    h = hashlib.sha256()
    for f in files:
        h.update(f.getvalue())
    h.update(f"{difficulty.value}|{count}|{lang}".encode())
    return h.hexdigest()


@st.cache_data(show_spinner=False, ttl=3600, max_entries=50)
def cached_audio(markdown: str, lang: str) -> bytes | None:
    try:
        return synthesize(markdown, lang)
    except Exception:  # audio is a bonus; never lose the rest because of it
        return None


# ---------------------------------------------------------------- sidebar
def render_sidebar():
    with st.sidebar:
        ui.brand()
        st.divider()

        st.subheader("1 · Upload notes")
        files = st.file_uploader(
            f"Up to {MAX_IMAGES} photos (JPG, PNG, WEBP)",
            type=list(ALLOWED_TYPES),
            accept_multiple_files=True,
        )
        if files:
            cols = st.columns(min(len(files), MAX_IMAGES))
            for col, f in zip(cols, files[:MAX_IMAGES], strict=False):
                col.image(f, width="stretch")
            if len(files) > MAX_IMAGES:
                st.warning(f"Only {MAX_IMAGES} images can be used. Remove the extra ones.")

        st.subheader("2 · Quiz settings")
        difficulty = Difficulty(
            st.segmented_control("Difficulty", [d.value for d in Difficulty], default=Difficulty.MEDIUM.value)
            or Difficulty.MEDIUM.value
        )
        count = st.slider("Number of questions", min_value=3, max_value=10, value=5)
        lang_name = st.selectbox("Audio language", list(LANGUAGES), index=0)

        user_key = ""
        if not server_api_key():
            st.subheader("3 · Gemini API key")
            user_key = st.text_input(
                "Your Gemini API key",
                type="password",
                placeholder="AIza…",
                help="Used only for this session and never stored.",
            )
            st.caption("[Get a free key ↗](https://aistudio.google.com/apikey) · Kept only in this session.")

        generate = st.button("✨ Generate study pack", type="primary", width="stretch")
    return files or [], difficulty, count, LANGUAGES[lang_name], user_key, generate


# ---------------------------------------------------------------- actions
def reset_quiz() -> None:
    st.session_state.checked = False
    for k in [k for k in st.session_state if str(k).startswith("q_")]:
        del st.session_state[k]


def generate_all(files, difficulty: Difficulty, count: int, lang: str, user_key: str) -> None:
    service = GeminiService(load_settings(user_key))
    images = load_images(files)
    with st.status("Working on your notes…", expanded=True) as status:
        st.write("📖 Reading your notes and writing a summary…")
        summary = service.summarize(images)
        st.write(f"❓ Writing {count} {difficulty.value.lower()} questions…")
        quiz = service.make_quiz(images, difficulty, count)
        st.write("🔊 Recording the audio summary…")
        audio = cached_audio(summary, lang)
        status.update(label="Your study pack is ready", state="complete", expanded=False)

    st.session_state.result = {
        "key": inputs_key(files, difficulty, count, lang),
        "summary": summary,
        "quiz": quiz.model_dump(),
        "audio": audio,
        "difficulty": difficulty.value,
        "example": False,
    }
    reset_quiz()


def load_example(lang: str) -> None:
    st.session_state.result = {
        "key": "example",
        "summary": SAMPLE_SUMMARY,
        "quiz": SAMPLE_QUIZ.model_dump(),
        "audio": cached_audio(SAMPLE_SUMMARY, lang),
        "difficulty": Difficulty.MEDIUM.value,
        "example": True,
    }
    reset_quiz()


# ---------------------------------------------------------------- views
def render_empty_state(lang: str) -> None:
    ui.steps()
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.markdown("#### No notes to hand?")
        st.markdown(
            "See what the app makes from a page of biology notes. The example works without an API key."
        )
        if st.button("👀 Try the example", type="secondary"):
            with st.spinner("Loading the example…"):
                load_example(lang)
            st.rerun()
    with right:
        st.image(str(SAMPLE_IMAGE), caption="Example notes: photosynthesis", width="stretch")


def render_summary_tab(result: dict) -> None:
    with st.container(border=True):
        st.markdown(result["summary"])
    st.download_button(
        "⬇️ Download summary (.md)", result["summary"], file_name="summary.md", mime="text/markdown"
    )


def render_audio_tab(result: dict) -> None:
    if result["audio"]:
        st.markdown("Listen to your summary on the go.")
        st.audio(result["audio"], format="audio/mp3")
        st.download_button(
            "⬇️ Download audio (.mp3)", result["audio"], file_name="summary.mp3", mime="audio/mpeg"
        )
    else:
        st.info("Audio couldn't be created this time; the text-to-speech service may be busy.")


def render_quiz_tab(result: dict) -> None:
    quiz = Quiz.model_validate(result["quiz"])
    total = len(quiz.questions)
    checked = st.session_state.get("checked", False)

    with st.form("quiz", border=False):
        for i, q in enumerate(quiz.questions):
            with st.container(border=True):
                st.radio(
                    f"**Question {i + 1} of {total}**  \n{q.question}",
                    options=range(len(q.options)),
                    format_func=lambda j, q=q: q.options[j],
                    index=None,
                    key=f"q_{i}",
                    disabled=checked,
                )
        submitted = st.form_submit_button("Check answers", type="primary", disabled=checked)
    if submitted:
        st.session_state.checked = True
        st.rerun()

    if not checked:
        return

    picks = [st.session_state.get(f"q_{i}") for i in range(total)]
    score = quiz.score(picks)
    ui.score_card(score, total)

    st.markdown("##### Review")
    for i, (q, pick) in enumerate(zip(quiz.questions, picks, strict=True)):
        correct = pick == q.answer_index
        icon = "✅" if correct else "❌"
        with st.expander(f"{icon} Question {i + 1}: {q.question}", expanded=not correct):
            if not correct:
                yours = q.options[pick] if pick is not None else "No answer"
                st.markdown(f"**Your answer:** {yours}")
            st.markdown(f"**Correct answer:** {q.correct_option}")
            st.caption(q.explanation)

    if st.button("🔁 Retake quiz"):
        reset_quiz()
        st.rerun()


def render_results(result: dict, stale: bool) -> None:
    quiz = Quiz.model_validate(result["quiz"])
    ui.stats(
        questions=len(quiz.questions),
        difficulty=result["difficulty"],
        words=len(result["summary"].split()),
        example=result["example"],
    )
    if result["example"]:
        st.caption("This is an example. Upload your own notes in the sidebar to generate a real study pack.")
    elif stale:
        st.caption("Your inputs have changed. Press **Generate study pack** to update the results.")

    summary_tab, quiz_tab, audio_tab = st.tabs(["📝 Summary", "❓ Quiz", "🔊 Audio"])
    with summary_tab:
        render_summary_tab(result)
    with quiz_tab:
        render_quiz_tab(result)
    with audio_tab:
        render_audio_tab(result)

    if st.button("Start over", type="tertiary"):
        st.session_state.pop("result", None)
        reset_quiz()
        st.rerun()


def main() -> None:
    use_hosted_secret()
    ui.inject_css()
    files, difficulty, count, lang, user_key, generate = render_sidebar()
    ui.hero()

    if generate:
        try:
            generate_all(files, difficulty, count, lang, user_key)
        except ConfigError as exc:
            st.warning(str(exc))
        except ImageValidationError as exc:
            st.warning(str(exc))
        except GeminiError as exc:
            st.error(f"Sorry, Gemini couldn't process your notes. {exc}")

    result = st.session_state.get("result")
    if result:
        stale = bool(files) and result["key"] != inputs_key(files, difficulty, count, lang)
        render_results(result, stale)
    else:
        render_empty_state(lang)

    ui.footer()


main()
