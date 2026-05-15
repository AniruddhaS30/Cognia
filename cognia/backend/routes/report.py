"""
Updated report.py — replaces your existing routes/report.py
Adds real PDF download endpoint on top of the weekly summary.
"""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from database import get_db
from models.patient import Patient
from models.session import ConversationSession
from services.report_service import ReportService

router = APIRouter(prefix="/api/reports", tags=["reports"])
report_service = ReportService()


@router.get("/patients/{patient_id}/weekly")
def weekly_report(patient_id: int, db: Session = Depends(get_db)) -> dict:
    """Plain-English weekly summary — used by family dashboard."""
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    sessions = (
        db.query(ConversationSession)
        .filter(ConversationSession.patient_id == patient_id)
        .order_by(ConversationSession.created_at.asc())
        .all()
    )
    return {"summary": report_service.weekly_summary(patient, sessions)}


@router.get("/patients/{patient_id}/pdf")
def download_pdf(patient_id: int, db: Session = Depends(get_db)) -> Response:
    """
    Download clinical PDF report — the file the family takes to the doctor.
    Flutter/dashboard opens this URL directly.
    """
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")

    sessions = (
        db.query(ConversationSession)
        .filter(ConversationSession.patient_id == patient_id)
        .order_by(ConversationSession.created_at.asc())
        .all()
    )
    if not sessions:
        raise HTTPException(status_code=404, detail="No sessions found for this patient")

    pdf_bytes = report_service.generate_pdf(patient, sessions)

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="cognia_{patient.name.lower().replace(" ","_")}_report.pdf"'
        },
    )
