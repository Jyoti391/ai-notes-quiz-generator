"""Streamlit UI for the AI Notes Summary & Quiz Generator."""

from __future__ import annotations

import hashlib

import streamlit as st

from quiz_app.config import ConfigError, load_settings
from quiz_app.gemini import GeminiError, GeminiService
from quiz_app.images import ALLOWED_TYPES, MAX_IMAGES, ImageValidationError, load_images
from quiz_app.models import Difficulty, Quiz
from quiz_app.speech import LANGUAGES, synthesize

st.set_page_config(page_title="AI Notes & Quiz Generator", page_icon="📝", layout="wide")


@st.cache_resource(show_spinner=False)
def get_service() -> GeminiService:
    return GeminiService(load_settings())


def uploads_key(files, difficulty: Difficulty, count: int, lang: str) -> str:
    """Fingerprint the inputs so results are only regenerated when something changes."""
    h = hashlib.sha256()
    for f in files:
        h.update(f.getvalue())
    h.update(f"{difficulty.value}|{count}|{lang}".encode())
    return h.hexdigest()


def render_sidebar():
    with st.sidebar:
        st.header("1 · Upload your notes")
        files = st.file_uploader(
            f"Photos of your notes (up to {MAX_IMAGES})",
            type=list(ALLOWED_TYPES),
            accept_multiple_files=True,
        )
        if files:
            cols = st.columns(min(len(files), MAX_IMAGES))
            for col, f in zip(cols, files[:MAX_IMAGES], strict=False):
                col.image(f, width="stretch")
            if len(files) > MAX_IMAGES:
                st.warning(f"Only the first {MAX_IMAGES} images can be used. Remove the extra ones.")

        st.header("2 · Choose quiz settings")
        difficulty = Difficulty(
            st.segmented_control("Difficulty", [d.value for d in Difficulty], default=Difficulty.MEDIUM.value)
            or Difficulty.MEDIUM.value
        )
        count = st.slider("Number of questions", min_value=3, max_value=10, value=5)
        lang_name = st.selectbox("Audio language", list(LANGUAGES), index=0)

        generate = st.button("✨ Generate", type="primary", width="stretch")
    return files or [], difficulty, count, LANGUAGES[lang_name], generate


def generate_all(files, difficulty: Difficulty, count: int, lang: str) -> None:
    service = get_service()
    images = load_images(files)
    with st.status("Working on your notes…", expanded=True) as status:
        st.write("Reading your notes and writing a summary…")
        summary = service.summarize(images)
        st.write("Creating your quiz…")
        quiz = service.make_quiz(images, difficulty, count)
        st.write("Recording the audio summary…")
        try:
            audio = synthesize(summary, lang)
        except Exception:  # audio is a bonus; don't lose the rest if it fails
            audio = None
        status.update(label="Done!", state="complete", expanded=False)

    st.session_state.result = {
        "key": uploads_key(files, difficulty, count, lang),
        "summary": summary,
        "quiz": quiz.model_dump(),
        "audio": audio,
        "difficulty": difficulty.value,
    }
    st.session_state.checked = False
    for k in [k for k in st.session_state if str(k).startswith("q_")]:
        del st.session_state[k]


def render_summary(result: dict) -> None:
    with st.container(border=True):
        st.subheader("📝 Summary")
        st.markdown(result["summary"])
        st.download_button(
            "Download summary (.md)", result["summary"], file_name="summary.md", mime="text/markdown"
        )

    with st.container(border=True):
        st.subheader("🔊 Listen")
        if result["audio"]:
            st.audio(result["audio"], format="audio/mp3")
            st.download_button(
                "Download audio (.mp3)", result["audio"], file_name="summary.mp3", mime="audio/mpeg"
            )
        else:
            st.info("Audio couldn't be created this time (the text-to-speech service may be busy).")


def render_quiz(result: dict) -> None:
    quiz = Quiz.model_validate(result["quiz"])
    with st.container(border=True):
        st.subheader(f"❓ Quiz · {result['difficulty']}")
        with st.form("quiz"):
            for i, q in enumerate(quiz.questions):
                st.radio(
                    f"**{i + 1}. {q.question}**",
                    options=range(len(q.options)),
                    format_func=lambda j, q=q: q.options[j],
                    index=None,
                    key=f"q_{i}",
                )
            if st.form_submit_button("Check answers", type="primary"):
                st.session_state.checked = True

        if st.session_state.get("checked"):
            picks = [st.session_state.get(f"q_{i}") for i in range(len(quiz.questions))]
            score = quiz.score(picks)
            total = len(quiz.questions)
            st.metric("Your score", f"{score} / {total}")
            st.progress(score / total)
            for i, (q, pick) in enumerate(zip(quiz.questions, picks, strict=True)):
                if pick == q.answer_index:
                    st.success(f"**{i + 1}.** Correct: {q.correct_option}\n\n{q.explanation}")
                else:
                    yours = q.options[pick] if pick is not None else "no answer"
                    st.error(
                        f"**{i + 1}.** You chose {yours}. Correct answer: **{q.correct_option}**"
                        f"\n\n{q.explanation}"
                    )


def main() -> None:
    st.title("📝 AI Notes Summary & Quiz Generator")
    st.caption(
        "Upload photos of your notes to get a summary, an audio version and a quiz, powered by Google Gemini."
    )

    files, difficulty, count, lang, generate = render_sidebar()

    if generate:
        try:
            generate_all(files, difficulty, count, lang)
        except ConfigError as exc:
            st.error(str(exc))
        except ImageValidationError as exc:
            st.warning(str(exc))
        except GeminiError as exc:
            st.error(f"Sorry, something went wrong with Gemini. {exc}")

    result = st.session_state.get("result")
    if not result:
        st.info(
            "👈 Upload up to three photos of your notes, choose your quiz settings and press **Generate**."
        )
        return

    if files and result["key"] != uploads_key(files, difficulty, count, lang):
        st.caption("Your inputs have changed. Press **Generate** to update the results.")

    left, right = st.columns([1, 1], gap="large")
    with left:
        render_summary(result)
    with right:
        render_quiz(result)


main()
