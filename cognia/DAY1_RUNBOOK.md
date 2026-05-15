# Cognia Day 1 Runbook

## What Works

- FastAPI backend starts locally.
- SQLite tables are created automatically on startup.
- Patient creation works.
- Session start works.
- Patient turn submission stores a transcript.
- All 11 cognitive markers are scored.
- Overall status is calculated from weighted marker scores.
- Synthetic/demo endpoints exist for fast judging demos.

## Run Backend

```powershell
cd "C:\Users\HP\Desktop\Zynex\cognia\backend"
uvicorn main:app --host 127.0.0.1 --port 8000
```

Open:

```text
http://127.0.0.1:8000/docs
```

## Manual Rajan Flow

1. `POST /api/patients`

```json
{
  "name": "Rajan",
  "age": 71,
  "preferred_language": "Hindi",
  "family_email": "rajan.family@example.com"
}
```

2. `POST /api/sessions/start`

```json
{
  "patient_id": 2
}
```

3. `POST /api/sessions/{session_id}/turn`

```json
{
  "text": "Haan... theek hoon. Aaj subah maine chai pi... actually nahi, matlab... kya tha... haan chai. Meri beti matlab beta Ravi, woh kal aaya tha. Ya parso? Yaad nahi bilkul.",
  "response_latency_ms": 5200
}
```

## One-Click Demo

Use this endpoint for a fast live demo:

```text
POST /api/synthetic/demo/rajan-live
```

It creates a demo Rajan patient, records the scripted transcript, and returns all 11 marker scores.

## Day 2 Target

- Strengthen 5 core markers.
- Add better demo scoring thresholds.
- Add Gemini service integration for semantic, temporal, tangential, proper noun, and emotional markers.
- Add dashboard-ready synthetic 30-day data.
