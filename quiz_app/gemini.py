"""Calls to the Google Gemini API: note summaries and structured quizzes."""

from __future__ import annotations

from google import genai
from google.genai import types
from PIL import Image
from pydantic import ValidationError

from .config import Settings
from .models import Difficulty, Quiz

SUMMARY_PROMPT = """You are a study assistant. Summarise the notes in these images.

Rules:
- At most {max_words} words.
- Use Markdown: a short title (##), then bullet points grouped under bold sub-headings.
- Keep key terms, definitions and formulas exactly as written.
- Do not invent facts that are not in the notes."""

QUIZ_PROMPT = """Create {count} multiple-choice questions at {difficulty} difficulty
that test understanding of the notes in these images.

Rules:
- Each question has exactly four options, written without "A)", "B)" prefixes.
- Exactly one option is correct; answer_index is its zero-based position.
- Vary the position of the correct option.
- The explanation says why the answer is right, in one or two sentences.
- Only use information from the notes.

Difficulty guide: Easy = recall of facts, Medium = understanding and comparison,
Hard = applying ideas to new situations."""


class GeminiError(RuntimeError):
    """Raised when Gemini can't produce a usable result."""


class GeminiService:
    def __init__(self, settings: Settings, client: genai.Client | None = None) -> None:
        self.model = settings.model
        self.client = client or genai.Client(api_key=settings.api_key)

    def _generate(self, images: list[Image.Image], prompt: str, **config) -> types.GenerateContentResponse:
        try:
            return self.client.models.generate_content(
                model=self.model,
                contents=[*images, prompt],
                config=types.GenerateContentConfig(**config) if config else None,
            )
        except Exception as exc:  # network, quota, invalid key, safety block…
            raise GeminiError(f"Gemini request failed: {exc}") from exc

    def summarize(self, images: list[Image.Image], max_words: int = 150) -> str:
        response = self._generate(images, SUMMARY_PROMPT.format(max_words=max_words), temperature=0.3)
        text = (response.text or "").strip()
        if not text:
            raise GeminiError("Gemini returned an empty summary. Try clearer photos.")
        return text

    def make_quiz(self, images: list[Image.Image], difficulty: Difficulty, count: int = 5) -> Quiz:
        response = self._generate(
            images,
            QUIZ_PROMPT.format(count=count, difficulty=difficulty.value),
            temperature=0.7,
            response_mime_type="application/json",
            response_schema=Quiz,
        )
        if isinstance(response.parsed, Quiz):
            quiz = response.parsed
        else:
            try:
                quiz = Quiz.model_validate_json(response.text or "")
            except ValidationError as exc:
                raise GeminiError(
                    "Gemini returned a quiz in an unexpected format. Please try again."
                ) from exc
        if not quiz.questions:
            raise GeminiError("Gemini didn't return any questions. Try clearer photos.")
        return quiz
