# AI Notes Summary & Quiz Generator

Upload up to 3 photos of your notes and get an instant summary, an audio version, and a quiz, powered by Google Gemini.

<!-- Add a screenshot: ![App screenshot](screenshot.png) -->

## ✨ Features
- 📝 **Summary**: short, well-formatted notes from your images
- 🔊 **Audio**: listen to the summary (text-to-speech via gTTS)
- ❓ **Quiz**: questions at easy, medium or hard difficulty, with answers and explanations

## 🛠️ Tech stack
Python · Streamlit · Google Gemini (`google-genai`) · gTTS · Pillow

## 🚀 Run it locally
```bash
git clone https://github.com/Jyoti391/ai-notes-quiz-generator.git
cd ai-notes-quiz-generator
pip install -r requirments.txt
```
Create a `.env` file:
```
GEMINI_API_KEY=your_key_here
```
Then start the app:
```bash
streamlit run app.py
```
