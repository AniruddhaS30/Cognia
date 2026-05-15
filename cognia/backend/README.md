# Cognia Backend

Day 1 backend foundation for the Zynex hackathon build.

## Run Locally

```bash
cd cognia/backend
python -m pip install -r requirements.txt
copy .env.example .env
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000/docs`.

## Current API

- `GET /health` checks server status.
- `POST /api/patients` creates a patient profile.
- `POST /api/sessions/start` starts a daily companion session.
- `POST /api/sessions/{session_id}/turn` submits a patient response and scores all 11 markers.
- `GET /api/patients/{patient_id}/summary` returns trend data for the family dashboard.
- `POST /api/synthetic/seed` loads demo patients.

## Day 1 Notes

The marker engine currently uses deterministic local heuristics so the backend works without API keys during development. Gemini, Whisper, ChromaDB, email alerts, and PDF exports have service stubs ready for Day 2+ integration.
