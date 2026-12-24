"""A built-in example so visitors can explore the app without an API key."""

from __future__ import annotations

from pathlib import Path

from .models import Question, Quiz

SAMPLE_IMAGE = Path(__file__).parent / "static" / "sample_notes.png"

SAMPLE_SUMMARY = """## Photosynthesis

**What it is**
- Plants turn light energy into chemical energy stored in glucose.
- It happens in the **chloroplasts**, which contain the green pigment chlorophyll.

**Equation**
- 6CO₂ + 6H₂O + light → C₆H₁₂O₆ + 6O₂

**Two stages**
- *Light-dependent reactions*: make ATP and NADPH and release oxygen.
- *Calvin cycle*: uses ATP and NADPH to fix CO₂ into glucose."""

SAMPLE_QUIZ = Quiz(
    questions=[
        Question(
            question="Where in the plant cell does photosynthesis take place?",
            options=["Mitochondria", "Chloroplasts", "Nucleus", "Ribosomes"],
            answer_index=1,
            explanation="Chloroplasts contain chlorophyll, which captures light energy.",
        ),
        Question(
            question="Which gas is released during the light-dependent reactions?",
            options=["Carbon dioxide", "Nitrogen", "Oxygen", "Hydrogen"],
            answer_index=2,
            explanation="Water is split during the light-dependent reactions, releasing oxygen.",
        ),
        Question(
            question="What does the Calvin cycle produce?",
            options=["Chlorophyll", "Glucose", "Water", "Sunlight"],
            answer_index=1,
            explanation="The Calvin cycle uses ATP and NADPH to fix CO₂ into glucose.",
        ),
        Question(
            question="Which molecules carry energy from the light reactions to the Calvin cycle?",
            options=["ATP and NADPH", "Glucose and oxygen", "DNA and RNA", "CO₂ and water"],
            answer_index=0,
            explanation="ATP and NADPH made in the light reactions power the Calvin cycle.",
        ),
    ]
)
