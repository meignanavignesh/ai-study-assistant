# AI Study Assistant

A full-stack AI/ML portfolio project with a React frontend and FastAPI backend.

The app helps students turn notes into:

- Summaries
- Key concepts
- Flashcards
- Multiple-choice quizzes
- Study plans
- Note-aware chat answers

The first version works locally with a deterministic NLP-style engine, so it does not require an API key. You can later replace the generation layer in `backend/app/study_engine.py` with OpenAI, Gemini, or another LLM.

## Tech Stack

- React + Vite
- FastAPI
- Python
- Optional PDF extraction with `pypdf`

## Run The Project

Install frontend dependencies:

```bash
cd frontend
npm install
npm run dev
```

Install backend dependencies in another terminal:

```bash
pip install -r backend/requirements.txt
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8010
```

Open the React URL shown by Vite, usually:

```text
http://localhost:5173
```

## Project Structure

```text
backend/
  app/
    main.py
    schemas.py
    study_engine.py
  requirements.txt
frontend/
  src/
    App.jsx
    api.js
    main.jsx
    styles.css
  package.json
```

## Suggested Upgrades

- Add user login and saved study sessions
- Store generated quizzes and flashcards in PostgreSQL
- Add OpenAI/Gemini generation
- Add vector search with FAISS or ChromaDB
- Export reports as PDF
