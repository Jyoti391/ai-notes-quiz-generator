# 📝 AI Notes Summary & Quiz Generator

[![CI](https://github.com/Jyoti391/ai-notes-quiz-generator/actions/workflows/ci.yml/badge.svg)](https://github.com/Jyoti391/ai-notes-quiz-generator/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.56-FF4B4B?logo=streamlit&logoColor=white)
![Gemini](https://img.shields.io/badge/Google_Gemini-API-8E75B2?logo=googlegemini&logoColor=white)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

Turn photos of your class notes into a **study pack** in seconds: a clean summary, an audio version you can listen to, and an **interactive quiz** that checks your answers and explains each one.

![App screenshot](docs/screenshot.png)

## ✨ Features

- **Multimodal summaries**: upload up to 3 photos of handwritten or printed notes and get a structured Markdown summary.
- **Interactive quiz**: 3–10 multiple-choice questions at Easy, Medium or Hard difficulty. Answer in the app, get your score, and see an explanation for every question.
- **Structured AI output**: the quiz is generated as JSON that matches a Pydantic schema, so it can be validated and rendered reliably instead of parsed from free text.
- **Audio summary**: listen to the summary in English, Bengali or Hindi (gTTS), and download it as MP3.
- **Downloads**: save the summary as Markdown and the audio as MP3.
- **Friendly errors**: clear messages for a missing API key, bad images or API failures, with no raw tracebacks.

## 🧠 How it works

```mermaid
flowchart LR
    A[Photos of notes] --> B[Validate & load<br/>Pillow]
    B --> C[Gemini: summary<br/>Markdown]
    B --> D[Gemini: quiz<br/>JSON schema]
    C --> E[gTTS: audio]
    D --> F[Pydantic Quiz model]
    C & E & F --> G[Streamlit UI<br/>summary · audio · quiz + score]
```

## 🗂️ Project structure

```
├── app.py                 # Streamlit UI
├── quiz_app/
│   ├── config.py          # settings from environment / .env
│   ├── gemini.py          # Gemini API calls and prompts
│   ├── models.py          # Pydantic Quiz / Question models
│   ├── images.py          # upload validation
│   ├── speech.py          # text-to-speech
│   └── text.py            # Markdown → speakable text
├── tests/                 # pytest unit tests + Streamlit AppTest UI tests
└── .github/workflows/     # CI: lint + tests on Python 3.11–3.13
```

## 🚀 Getting started

**Requirements:** Python 3.11+ and a free [Gemini API key](https://aistudio.google.com/apikey).

```bash
git clone https://github.com/Jyoti391/ai-notes-quiz-generator.git
cd ai-notes-quiz-generator
python -m venv .venv
# Windows: .venv\Scripts\activate   macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and add your key:

```env
GEMINI_API_KEY=your_key_here
# GEMINI_MODEL=gemini-3-flash-preview   # optional
```

Run the app:

```bash
streamlit run app.py
```

## 🧪 Development

```bash
pip install -r requirements-dev.txt
pytest              # unit + UI tests (Gemini is mocked; no API key needed)
ruff check .        # lint
ruff format .       # format
```

## 🛣️ Roadmap

- [ ] PDF upload support
- [ ] Export the quiz as a printable PDF
- [ ] Flashcard mode with spaced repetition
- [ ] Deploy to Streamlit Community Cloud

## 📄 License

[MIT](LICENSE) © Jyoti Pal
