"""
Voice Route — ADD THIS to your existing routes/session.py
New endpoint: POST /api/sessions/{session_id}/voice-turn

Accepts raw audio upload from Flutter.
Pipeline: audio bytes → Whisper STT → marker scoring → Gemini response → gTTS audio
Returns: transcript + AI response text + base64 audio + live marker scores
"""

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session, selectinload

from database import get_db
from models.marker import MarkerScore
from models.patient import Patient
from models.session import ConversationSession
from services.alert_service import AlertService
from services.gemini_service import GeminiService
from services.marker_service import analyze_markers
from services.scoring_service import overall_score, status_for_score
from services.tts_service import TTSService
from services.whisper_service import WhisperService

router = APIRouter(prefix="/api", tags=["voice"])

gemini        = GeminiService()
whisper       = WhisperService()
tts           = TTSService()
alert_service = AlertService()


@router.post("/sessions/{session_id}/voice-turn")
async def voice_turn(
    session_id: int,
    audio: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> dict:
    """
    Full voice loop in one endpoint:
    1. Receive audio file from Flutter
    2. Whisper → transcript + latency
    3. Detect language
    4. Score all 11 markers
    5. Gemini → next companion response
    6. gTTS → audio response (base64)
    7. Store everything in DB
    8. Fire alert if acute_concern

    Flutter sends: multipart/form-data with field "audio" (.aac or .webm)
    Flutter receives: JSON with transcript, ai_response, audio_b64, markers, score
    """

    # ── Load session ──────────────────────────────────────────────────────────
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

    # ── Whisper STT ───────────────────────────────────────────────────────────
    audio_bytes = await audio.read()
    suffix      = ".aac" if "aac" in (audio.content_type or "") else ".webm"
    transcription = whisper.transcribe_bytes(
        audio_bytes, suffix=suffix, language=patient.preferred_language
    )

    user_text    = transcription.text
    latency_ms   = transcription.response_latency_ms

    if not user_text.strip():
        raise HTTPException(status_code=422, detail="Could not transcribe audio. Please speak clearly.")

    # ── Language detection ────────────────────────────────────────────────────
    detected_language = gemini.detect_language(user_text, patient.preferred_language)
    session.detected_language = detected_language

    # ── Update transcript ─────────────────────────────────────────────────────
    new_line = f"Patient: {user_text.strip()}"
    session.transcript = new_line if not session.transcript else f"{session.transcript}\n{new_line}"

    # ── Previous session transcripts (for cross-session repetition) ───────────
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

    # ── Score all 11 markers ──────────────────────────────────────────────────
    marker_results = analyze_markers(session.transcript, previous_transcripts, latency_ms)
    marker_map     = {r.marker_key: r.score for r in marker_results}
    session.overall_score = overall_score(marker_map)
    session.status        = status_for_score(session.overall_score)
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

    # ── Gemini next prompt ────────────────────────────────────────────────────
    ai_text = gemini.next_companion_prompt(patient.name, detected_language, session.transcript)

    # ── gTTS audio response ───────────────────────────────────────────────────
    audio_b64 = tts.speak(ai_text, detected_language)

    # ── Save to DB ────────────────────────────────────────────────────────────
    db.add(session)
    db.commit()
    db.refresh(session)

    # ── Alert if RED ──────────────────────────────────────────────────────────
    alert_triggered = alert_service.maybe_alert(patient, session)

    return {
        "session_id":      session_id,
        "transcript":      user_text,
        "detected_language": detected_language,
        "ai_response":     ai_text,
        "audio_b64":       audio_b64,         # Flutter plays this as MP3
        "latency_ms":      latency_ms,
        "overall_score":   session.overall_score,
        "status":          session.status,
        "alert_triggered": alert_triggered,
        "markers": [
            {
                "key":      r.marker_key,
                "name":     r.marker_name,
                "score":    r.score,
                "evidence": r.evidence,
            }
            for r in marker_results
        ],
    }


@router.post("/sessions/start-with-audio")
def start_session_with_audio(patient_id: int, db: Session = Depends(get_db)) -> dict:
    """
    Start a session AND return the opening audio in one call.
    Flutter calls this instead of /sessions/start so it can immediately play
    Cognia's greeting without a second request.
    """
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")

    session = ConversationSession(
        patient_id=patient.id,
        detected_language=patient.preferred_language,
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    opening_text  = gemini.next_companion_prompt(patient.name, patient.preferred_language)
    opening_audio = tts.speak(opening_text, patient.preferred_language)

    return {
        "session_id":    session.id,
        "opening_text":  opening_text,
        "opening_audio": opening_audio,   # base64 MP3
        "patient_name":  patient.name,
        "language":      patient.preferred_language,
    }
