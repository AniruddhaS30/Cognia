"""
Updated analysis.py — replaces your existing routes/analysis.py
Adds proper trend endpoints for the React dashboard.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models.patient import Patient
from models.session import ConversationSession
from models.marker import MarkerScore
from schemas import SessionTurnRequest
from services.marker_service import analyze_markers
from services.scoring_service import overall_score, status_for_score

router = APIRouter(prefix="/api/analysis", tags=["analysis"])

STATUS_COLORS = {
    "healthy":          "#22c55e",
    "mild_concern":     "#eab308",
    "moderate_concern": "#f97316",
    "acute_concern":    "#ef4444",
}


@router.post("/preview")
def preview_analysis(payload: SessionTurnRequest) -> dict:
    """Quick marker preview without saving — used for testing."""
    markers      = analyze_markers(payload.text, response_latency_ms=payload.response_latency_ms)
    marker_scores = {m.marker_key: m.score for m in markers}
    score        = overall_score(marker_scores)
    return {
        "overall_score": score,
        "status":        status_for_score(score),
        "markers":       [m.__dict__ for m in markers],
    }


@router.get("/trend/{patient_id}")
def get_trend(patient_id: int, days: int = 30, db: Session = Depends(get_db)) -> dict:
    """
    30-day score trend for a patient.
    Primary endpoint for the React dashboard LineChart.
    Returns data points ready to plug into Recharts.
    """
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")

    sessions = (
        db.query(ConversationSession)
        .filter(ConversationSession.patient_id == patient_id)
        .order_by(ConversationSession.created_at.asc())
        .limit(days)
        .all()
    )

    if not sessions:
        raise HTTPException(status_code=404, detail="No sessions found")

    scores = [s.overall_score for s in sessions]
    avg    = round(sum(scores) / len(scores), 2)

    # Compute trend direction
    trend_direction = "insufficient_data"
    if len(scores) >= 6:
        early  = sum(scores[:3]) / 3
        recent = sum(scores[-3:]) / 3
        delta  = recent - early
        if delta > 5:
            trend_direction = "improving"
        elif delta < -5:
            trend_direction = "declining"
        else:
            trend_direction = "stable"

    data_points = [
        {
            "day":     i + 1,
            "date":    s.created_at.strftime("%b %d") if s.created_at else f"Day {i+1}",
            "score":   round(s.overall_score, 1),
            "status":  s.status,
            "color":   STATUS_COLORS.get(s.status, "#6b7280"),
            "session_id": s.id,
        }
        for i, s in enumerate(sessions)
    ]

    return {
        "patient_id":      patient_id,
        "patient_name":    patient.name,
        "trend_direction": trend_direction,
        "average_score":   avg,
        "latest_score":    round(scores[-1], 1) if scores else None,
        "latest_status":   sessions[-1].status if sessions else None,
        "session_count":   len(sessions),
        "data_points":     data_points,
    }


@router.get("/markers/{patient_id}")
def get_marker_breakdown(patient_id: int, db: Session = Depends(get_db)) -> dict:
    """
    Per-marker averages across all sessions.
    Used for the RadarChart in the React dashboard.
    """
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")

    sessions = (
        db.query(ConversationSession)
        .filter(ConversationSession.patient_id == patient_id)
        .order_by(ConversationSession.created_at.desc())
        .limit(30)
        .all()
    )

    if not sessions:
        raise HTTPException(status_code=404, detail="No sessions found")

    session_ids = [s.id for s in sessions]
    markers     = db.query(MarkerScore).filter(MarkerScore.session_id.in_(session_ids)).all()

    marker_map: dict = {}
    for m in markers:
        marker_map.setdefault(m.marker_key, []).append(m.score)

    breakdown = {
        key: {
            "marker_name": scores_list[0] if scores_list else key,
            "avg_score":   round(sum(scores_list) / len(scores_list), 1),
            "latest":      round(scores_list[-1], 1),
            "count":       len(scores_list),
        }
        for key, scores_list in marker_map.items()
    }

    # Fix: get actual marker names from DB
    for m in markers:
        if m.marker_key in breakdown:
            breakdown[m.marker_key]["marker_name"] = m.marker_name

    return {
        "patient_id":   patient_id,
        "patient_name": patient.name,
        "breakdown":    breakdown,
    }


@router.get("/session/{session_id}")
def get_session_detail(session_id: int, db: Session = Depends(get_db)) -> dict:
    """
    Full detail for a single session — used when clicking a day on the dashboard.
    """
    session = db.query(ConversationSession).filter(ConversationSession.id == session_id).first()
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    markers = db.query(MarkerScore).filter(MarkerScore.session_id == session_id).all()

    return {
        "session_id":   session.id,
        "patient_id":   session.patient_id,
        "date":         session.created_at.isoformat() if session.created_at else None,
        "overall_score": session.overall_score,
        "status":       session.status,
        "color":        STATUS_COLORS.get(session.status, "#6b7280"),
        "transcript":   session.transcript,
        "markers": [
            {
                "key":      m.marker_key,
                "name":     m.marker_name,
                "score":    round(m.score, 1),
                "evidence": m.evidence,
                "color":    "#ef4444" if m.score < 50 else "#eab308" if m.score < 70 else "#22c55e",
            }
            for m in markers
        ],
    }


@router.get("/all-patients")
def get_all_patients_summary(db: Session = Depends(get_db)) -> list:
    """
    Summary for all patients — used for the dashboard patient list.
    """
    patients = db.query(Patient).all()
    result   = []

    for patient in patients:
        latest = (
            db.query(ConversationSession)
            .filter(ConversationSession.patient_id == patient.id)
            .order_by(ConversationSession.created_at.desc())
            .first()
        )
        count = db.query(ConversationSession).filter(
            ConversationSession.patient_id == patient.id
        ).count()

        result.append({
            "patient_id":    patient.id,
            "name":          patient.name,
            "age":           patient.age,
            "session_count": count,
            "latest_score":  round(latest.overall_score, 1) if latest else None,
            "latest_status": latest.status if latest else "no_data",
            "color":         STATUS_COLORS.get(latest.status, "#6b7280") if latest else "#6b7280",
        })

    return result
