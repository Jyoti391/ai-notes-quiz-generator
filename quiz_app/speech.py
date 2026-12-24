"""Text-to-speech for summaries."""

from __future__ import annotations

import io

from gtts import gTTS

from .text import markdown_to_speech

LANGUAGES = {"English": "en", "Bengali": "bn", "Hindi": "hi"}


def synthesize(markdown: str, lang: str = "en") -> bytes:
    """Return MP3 bytes of the summary read aloud."""
    text = markdown_to_speech(markdown)
    if not text:
        raise ValueError("There is no text to read aloud.")
    buffer = io.BytesIO()
    gTTS(text=text, lang=lang, slow=False).write_to_fp(buffer)
    return buffer.getvalue()
