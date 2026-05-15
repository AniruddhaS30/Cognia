# Cognia — Early Cognitive Decline Detection

## 🚀 Live Links
- **Caregiver / Doctor Dashboard:** [https://cognia-mu.vercel.app](https://cognia-mu.vercel.app)
- **FastAPI Backend:** [https://cognia-8r6y.onrender.com](https://cognia-8r6y.onrender.com)
- **GitHub Repository:** [https://github.com/AniruddhaS30/Cognia](https://github.com/AniruddhaS30/Cognia)

---

## One Line Pitch
Cognia gives old age homes a daily cognitive health check for every resident through natural voice conversation — detecting early decline months before it becomes visible.

## Problem
- 8.8 million dementia patients in India
- Diagnosed 4-7 years too late
- Early signs are always in speech — nobody is listening

## Solution
Staff opens tablet app → presses Start Session → Cognia AI has a 2-minute friendly conversation with the elderly resident → analyzes 11 cognitive markers → alerts doctor and family when patterns change.

## Tech Stack
- Backend: FastAPI + SQLite + SQLAlchemy
- AI: Gemini 2.0 Flash + OpenAI Whisper
- TTS: gTTS
- Memory: ChromaDB + LangChain
- Mobile: Flutter (Android)
- Dashboard: React + Vite + Recharts
- PDF: ReportLab

## The 11 Cognitive Markers
1. Within-session repetition
2. Cross-session repetition
3. Response latency
4. Vocabulary richness
5. Semantic coherence
6. Temporal orientation
7. Tangential drift
8. Self-correction rate
9. Proper noun recall
10. Sentence complexity
11. Emotional flatness

## Installation

### Backend
```bash
cd cognia/backend
python -m venv .venv

# On Windows:
.venv\Scripts\activate
# On Mac/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn main:app --reload --port 8080
```

### Dashboard
```bash
cd cognia/cognia-dashboard
npm install
npm run dev
```

### Seed Demo Data
*(Refer to DAY1_RUNBOOK.md for the specific test cases and demo flows).*
