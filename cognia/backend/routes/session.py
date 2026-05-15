from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, selectinload

from database import get_db
from models.marker import MarkerScore
from models.patient import Patient
from models.session import ConversationSession
from schemas import (
    PatientCreate,
    PatientRead,
    PatientSummary,
    SessionRead,
    SessionStartRequest,
    SessionStartResponse,
    SessionTurnRequest,
    SessionTurnResponse,
)
from services.alert_service import AlertService
from services.gemini_service import GeminiService
from services.marker_service import analyze_markers
from services.scoring_service import overall_score, status_for_score

router = APIRouter(prefix="/api", tags=["sessions"])
gemini = GeminiService()
alert_service = AlertService()


@router.post("/patients", response_model=PatientRead)
def create_patient(payload: PatientCreate, db: Session = Depends(get_db)) -> Patient:
    patient = Patient(**payload.dict())
    db.add(patient)
    db.commit()
    db.refresh(patient)
    return patient


@router.get("/patients/{patient_id}", response_model=PatientRead)
def get_patient(patient_id: int, db: Session = Depends(get_db)) -> Patient:
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient


@router.post("/sessions/start", response_model=SessionStartResponse)
def start_session(payload: SessionStartRequest, db: Session = Depends(get_db)) -> SessionStartResponse:
    patient = db.get(Patient, payload.patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")

    session = ConversationSession(patient_id=patient.id, detected_language=patient.preferred_language)
    db.add(session)
    db.commit()
    db.refresh(session)

    prompt = gemini.next_companion_prompt(patient.name, patient.preferred_language)
    return SessionStartResponse(session_id=session.id, prompt=prompt)


@router.post("/sessions/{session_id}/turn", response_model=SessionTurnResponse)
def submit_turn(session_id: int, payload: SessionTurnRequest, db: Session = Depends(get_db)) -> SessionTurnResponse:
    session = (
        db.query(ConversationSession)
        .options(selectinload(ConversationSession.marker_scores))
        .filter(ConversationSession.id == session_id)
        .first()
    )
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    patient = db.get(Patient, session.patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")

    previous_transcripts = [
        row.transcript
        for row in db.query(ConversationSession)
        .filter(
            ConversationSession.patient_id == patient.id,
            ConversationSession.id != session.id,
            ConversationSession.transcript != "",
        )
        .order_by(ConversationSession.created_at.desc())
        .limit(10)
        .all()
    ]

    session.transcript = _append_turn(session.transcript, payload.text)
    session.detected_language = gemini.detect_language(payload.text, patient.preferred_language)

    marker_results = analyze_markers(session.transcript, previous_transcripts, payload.response_latency_ms)
    marker_map = {result.marker_key: result.score for result in marker_results}
    session.overall_score = overall_score(marker_map)
    session.status = status_for_score(session.overall_score)
    session.metadata_json = {"turn_count": session.transcript.count("Patient:")}

    session.marker_scores.clear()
    db.flush()
    for result in marker_results:
        session.marker_scores.append(
            MarkerScore(
                marker_key=result.marker_key,
                marker_name=result.marker_name,
                score=result.score,
                evidence=result.evidence,
            )
        )

    db.add(session)
    db.commit()
    db.refresh(session)

    next_prompt = gemini.next_companion_prompt(patient.name, session.detected_language, session.transcript)
    alert_triggered = alert_service.maybe_alert(patient, session)
    return SessionTurnResponse(session=session, next_prompt=next_prompt, alert_triggered=alert_triggered)


@router.get("/patients/{patient_id}/sessions", response_model=list[SessionRead])
def list_patient_sessions(patient_id: int, db: Session = Depends(get_db)) -> list[ConversationSession]:
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    return (
        db.query(ConversationSession)
        .options(selectinload(ConversationSession.marker_scores))
        .filter(ConversationSession.patient_id == patient_id)
        .order_by(ConversationSession.created_at.desc())
        .all()
    )


@router.get("/patients/{patient_id}/summary", response_model=PatientSummary)
def patient_summary(patient_id: int, db: Session = Depends(get_db)) -> PatientSummary:
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    sessions = (
        db.query(ConversationSession)
        .filter(ConversationSession.patient_id == patient_id)
        .order_by(ConversationSession.created_at.asc())
        .all()
    )
    average = sum(session.overall_score for session in sessions) / len(sessions) if sessions else 0
    latest_status = sessions[-1].status if sessions else "no_data"
    trend = [
        {
            "session_id": session.id,
            "created_at": session.created_at.isoformat(),
            "score": session.overall_score,
            "status": session.status,
        }
        for session in sessions
    ]
    return PatientSummary(
        patient=patient,
        session_count=len(sessions),
        latest_status=latest_status,
        average_score=round(average, 2),
        trend=trend,
    )


def _append_turn(existing: str, text: str) -> str:
    line = f"Patient: {text.strip()}"
    return line if not existing else f"{existing}\n{line}"
