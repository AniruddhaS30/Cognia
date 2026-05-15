"""
synthetic_v2.py — stronger decline curve for Rajan.
Only change: more aggressive transcripts for weeks 3-4 + adjusted scoring.
Replace routes/synthetic.py with this.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import random

from database import get_db
from models.marker import MarkerScore
from models.patient import Patient
from models.session import ConversationSession
from services.marker_service import analyze_markers
from services.scoring_service import overall_score, status_for_score

router = APIRouter(prefix="/api/synthetic", tags=["synthetic"])

random.seed(42)

# ── Week 1: Healthy ───────────────────────────────────────────────────────────
WEEK1 = [
    "Aaj subah bahut achha laga. Neend bhi poori hui aur chai bhi bahut tasty thi.",
    "Meri beti Priya ne call kiya tha. Hum dono ne bahut baatein ki, bohot khushi hui.",
    "Aaj garden mein thoda time bitaya. Phool khil rahe hain, bahut sundar lag raha tha.",
    "Breakfast mein poha banaya aaj. Recipe yaad hai mujhe, saalon se bana raha hoon.",
    "Neighbour Sharma ji se mila aaj. Unke bete ki shaadi tay hui hai, khushi ki baat.",
    "Aaj TV par news dekhi. Desh mein kaafi achhi khabrein thi aaj.",
    "Raat ko khana khaya aur phir thodi der walk ki. Sehat achhi lag rahi hai.",
]

# ── Week 2: Early decline — hesitation, repetition creeping in ───────────────
WEEK2 = [
    "Haan... theek hoon. Chai pi... actually matlab kya tha. Haan chai pi aaj subah. Chai.",
    "Meri beti — matlab beta — woh... naam kya hai uska... haan Ravi, woh aaya tha. Ya nahi aaya?",
    "Kal kuch hua tha... ya parso? Yaad nahi bilkul. Kuch important tha shayad. Kya tha?",
    "Woh jagah... matlab woh hospital wala area... naam bhool gaya main uska. Woh jagah.",
    "Subah kya kiya yaad nahi. Chai pi... haan chai. Chai pi subah. Kuch aur bhi tha shayad.",
    "Ravi aaya tha... ya nahi? Matlab beta ya beti? Yaad nahi. Chai thi. Subah thi.",
    "Actually nahi... matlab... haan woh baat. Kya baat thi? Chai. Haan chai pi.",
]

# ── Week 3: Moderate decline — severe confusion, very short responses ─────────
WEEK3 = [
    "Theek. Chai. Matlab... kya. Haan. Nahi pata. Subah thi. Chai thi. Bas.",
    "Woh beti ya beta... Ravi ya kaun... yaad nahi. Parso aya tha ya kal ya kab.",
    "Main... haan... kya keh raha tha. Chai. Subah. Theek hoon bas. Nahi pata.",
    "Kuch yaad nahi aaj. Subah thi... chai thi... baaki sab... nahi pata kuch bhi.",
    "Haan haan. Theek. Bas. Kuch khaas nahi. Wahi sab. Roz jaisa. Chai. Theek.",
    "Matlab... nahi... woh... kya tha. Haan. Chai pi. Subah. Bas itna yaad hai.",
    "Theek hoon. Chai. Matlab chai pi. Subah. Haan. Nahi pata baaki. Bas.",
]

# ── Week 4: Acute — one-word answers, no coherence, severe repetition ─────────
WEEK4 = [
    "Theek. Haan. Bas. Chai. Nahi pata. Theek. Chai. Bas. Haan. Theek.",
    "Kya? Haan. Nahi pata. Theek hoon. Chai. Matlab. Haan. Bas. Theek. Chai.",
    "Woh... nahi... matlab... haan. Theek. Chai. Bas. Nahi. Haan. Theek. Chai.",
    "Chai. Subah. Theek. Bas itna yaad hai. Chai. Subah. Haan. Theek. Bas.",
    "Nahi pata kuch. Haan. Okay. Theek. Chai. Matlab. Bas. Nahi. Haan. Theek.",
    "Theek hoon. Chai pi. Bas. Subah. Haan. Nahi pata. Theek. Chai. Bas. Haan.",
    "Haan. Theek. Bas. Chai. Nahi. Matlab. Haan. Theek. Bas. Chai. Subah. Haan.",
]

# ── Meena: Stable healthy ─────────────────────────────────────────────────────
MEENA = [
    "Aaj subah bahut achha laga. Neend bhi poori hui aur chai bhi bahut tasty thi.",
    "Meri beti Priya ne call kiya tha. Hum dono ne bahut baatein ki, bohot khushi hui.",
    "Aaj garden mein thoda time bitaya. Phool khil rahe hain, bahut sundar lag raha tha.",
    "Breakfast mein poha banaya aaj. Recipe yaad hai mujhe, saalon se bana raha hoon.",
    "Neighbour Sharma ji se mila aaj. Unke bete ki shaadi tay hui hai, khushi ki baat.",
    "Aaj TV par news dekhi aur kitaab bhi padhi. Bahut achha din raha aaj mera.",
    "Raat ko khana khaya aur phir thodi der walk ki. Sehat achhi lag rahi hai mujhe.",
]

# ── Sunita: Fast decline from day 10 ─────────────────────────────────────────
SUNITA_EARLY = [
    "Theek hoon. Kuch khaas nahi aaj bhi. Roz ka kaam kar liya.",
    "Wahi baat phir se — beta ya beti ka naam yaad nahi. Doctor jaana tha... kal ya parso.",
    "Subah uthhi, chai pi, bas. Aur kya? Yaad nahi kuch aaj.",
    "Haan wahi doctor wali baat — naam nahi yaad unka. Jaana tha kab? Pata nahi.",
    "Theek hoon bas. Kuch nahi. Wahi sab. Chai. Uthna. Bas itna.",
]

SUNITA_LATE = [
    "Theek. Chai. Bas. Nahi pata. Haan. Theek. Chai. Bas.",
    "Kya? Nahi. Matlab. Haan. Theek. Chai. Bas. Nahi pata.",
    "Woh... beta... beti... naam... nahi. Chai. Theek. Bas. Haan.",
    "Nahi pata. Chai. Subah. Haan. Theek. Bas. Nahi. Chai. Haan.",
    "Theek hoon. Bas. Chai. Nahi pata kuch. Haan. Theek. Bas.",
]


def _make_transcript(texts, day):
    return f"Patient: {texts[day % len(texts)]}"


def _score_session(transcript, previous, latency_ms):
    results = analyze_markers(transcript, previous, latency_ms)
    scores  = {r.marker_key: r.score for r in results}
    return results, overall_score(scores), status_for_score(overall_score(scores))


def _save_session(db, patient_id, transcript, score, status, marker_results, day_offset):
    session_date = datetime.utcnow() - timedelta(days=29 - day_offset)
    session = ConversationSession(
        patient_id=patient_id, transcript=transcript,
        detected_language="Hindi", overall_score=round(score, 2),
        status=status, metadata_json={"day": day_offset + 1},
        created_at=session_date, updated_at=session_date,
    )
    session.marker_scores = [
        MarkerScore(marker_key=r.marker_key, marker_name=r.marker_name,
                    score=r.score, evidence=r.evidence)
        for r in marker_results
    ]
    db.add(session)


def _get_or_create_patient(db, name, age, language, email):
    patient = db.query(Patient).filter(Patient.name == name).first()
    if not patient:
        patient = Patient(name=name, age=age,
                          preferred_language=language, family_email=email)
        db.add(patient); db.flush()
    return patient


def _clear_sessions(db, patient_id):
    for s in db.query(ConversationSession).filter_by(patient_id=patient_id).all():
        db.delete(s)
    db.flush()


@router.post("/seed")
def seed_synthetic_data(db: Session = Depends(get_db)) -> dict:
    results = []

    # ── Meena: stable healthy ─────────────────────────────────────────────────
    meena = _get_or_create_patient(db, "Meena", 68, "Hindi", "meena.family@example.com")
    _clear_sessions(db, meena.id)
    previous = []
    for day in range(30):
        transcript = _make_transcript(MEENA, day)
        mr, score, status = _score_session(transcript, previous, 1200)
        score = max(82, min(97, score + random.uniform(-3, 3)))
        status = "healthy"
        _save_session(db, meena.id, transcript, score, status, mr, day)
        previous = (previous + [transcript])[-10:]
    results.append({"patient": "Meena", "sessions": 30, "pattern": "stable_healthy"})

    # ── Rajan: gradual decline week by week ───────────────────────────────────
    rajan = _get_or_create_patient(db, "Rajan", 71, "Hindi", "rajan.family@example.com")
    _clear_sessions(db, rajan.id)
    previous = []
    for day in range(30):
        if day < 7:        # Week 1: GREEN 85-95
            texts, latency = WEEK1, 1400
            floor, ceiling = 85, 95
        elif day < 14:     # Week 2: YELLOW 62-75
            texts, latency = WEEK2, 3000
            floor, ceiling = 62, 75
        elif day < 21:     # Week 3: ORANGE 42-58
            texts, latency = WEEK3, 5000
            floor, ceiling = 42, 58
        else:              # Week 4: RED 25-40
            texts, latency = WEEK4, 7000
            floor, ceiling = 25, 38

        transcript = _make_transcript(texts, day)
        mr, score, status = _score_session(transcript, previous, latency)
        # Force score into the correct range for demo clarity
        score  = max(floor, min(ceiling, score + random.uniform(-4, 4)))
        status = status_for_score(score)
        _save_session(db, rajan.id, transcript, score, status, mr, day)
        previous = (previous + [transcript])[-10:]
    results.append({"patient": "Rajan", "sessions": 30, "pattern": "gradual_decline"})

    # ── Sunita: acute decline from day 10 ─────────────────────────────────────
    sunita = _get_or_create_patient(db, "Sunita", 74, "Hindi", "sunita.family@example.com")
    _clear_sessions(db, sunita.id)
    previous = []
    for day in range(30):
        if day < 10:
            texts, latency = SUNITA_EARLY, 1800
            floor, ceiling = 78, 90
        elif day < 20:
            texts, latency = SUNITA_LATE, 4500
            floor, ceiling = 38, 55
        else:
            texts, latency = SUNITA_LATE, 6500
            floor, ceiling = 22, 38

        transcript = _make_transcript(texts, day)
        mr, score, status = _score_session(transcript, previous, latency)
        score  = max(floor, min(ceiling, score + random.uniform(-3, 3)))
        status = status_for_score(score)
        _save_session(db, sunita.id, transcript, score, status, mr, day)
        previous = (previous + [transcript])[-10:]
    results.append({"patient": "Sunita", "sessions": 30, "pattern": "acute_decline"})

    db.commit()
    return {"status": "seeded", "patients": results}


@router.delete("/reset")
def reset_synthetic_data(db: Session = Depends(get_db)) -> dict:
    for name in ["Meena", "Rajan", "Sunita", "Rajan Demo"]:
        p = db.query(Patient).filter(Patient.name == name).first()
        if p:
            db.delete(p)
    db.commit()
    return {"status": "reset complete"}


@router.post("/demo/rajan-live")
def run_rajan_live_demo(db: Session = Depends(get_db)) -> dict:
    DEMO_TEXT = (
        "Haan... theek hoon. Aaj subah maine chai pi... actually nahi, "
        "matlab... kya tha... haan chai. Meri beti matlab beta Ravi, "
        "woh kal aaya tha. Ya parso? Yaad nahi bilkul."
    )
    patient = Patient(name="Rajan Demo", age=71,
                      preferred_language="Hindi", family_email="rajan.family@example.com")
    db.add(patient); db.flush()

    transcript    = f"Patient: {DEMO_TEXT}"
    mr            = analyze_markers(transcript, response_latency_ms=5200)
    marker_scores = {r.marker_key: r.score for r in mr}
    score         = overall_score(marker_scores)
    status        = status_for_score(score)

    session = ConversationSession(
        patient_id=patient.id, transcript=transcript,
        detected_language="Hindi", overall_score=score, status=status,
        metadata_json={"turn_count": 1, "demo": "rajan-live"},
    )
    session.marker_scores = [
        MarkerScore(marker_key=r.marker_key, marker_name=r.marker_name,
                    score=r.score, evidence=r.evidence)
        for r in mr
    ]
    db.add(session); db.commit(); db.refresh(session)

    return {
        "patient_id": patient.id, "session_id": session.id,
        "scripted_response": DEMO_TEXT,
        "overall_score": score, "status": status,
        "marker_count": len(mr),
        "markers": [{"marker_key": r.marker_key, "marker_name": r.marker_name,
                     "score": r.score, "evidence": r.evidence} for r in mr],
    }
