"""Data models for the structured quiz returned by Gemini."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field, model_validator


class Difficulty(str, Enum):
    EASY = "Easy"
    MEDIUM = "Medium"
    HARD = "Hard"


class Question(BaseModel):
    question: str = Field(description="The question text.")
    options: list[str] = Field(description="Exactly four answer options, without letter prefixes.")
    answer_index: int = Field(description="Zero-based index of the correct option.")
    explanation: str = Field(description="One or two sentences explaining the correct answer.")

    @model_validator(mode="after")
    def _check_answer_index(self) -> Question:
        if len(self.options) < 2:
            raise ValueError("a question needs at least two options")
        if not 0 <= self.answer_index < len(self.options):
            raise ValueError("answer_index is out of range")
        return self

    @property
    def correct_option(self) -> str:
        return self.options[self.answer_index]


class Quiz(BaseModel):
    questions: list[Question]

    def score(self, chosen: list[int | None]) -> int:
        """Count correct answers; `chosen[i]` is the picked option index or None."""
        return sum(1 for q, pick in zip(self.questions, chosen, strict=False) if pick == q.answer_index)
