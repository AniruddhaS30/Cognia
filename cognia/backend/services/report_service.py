"""
ReportService — Real PDF generation with ReportLab + Gemini weekly summaries.
Replaces the one-liner stub.
"""

from __future__ import annotations
import io
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable,
)

from models.patient import Patient
from models.session import ConversationSession
from services.gemini_service import GeminiService

_gemini = GeminiService()

STATUS_DISPLAY = {
    "healthy":          ("Healthy",          colors.HexColor("#22c55e")),
    "mild_concern":     ("Mild Concern",      colors.HexColor("#eab308")),
    "moderate_concern": ("Moderate Concern",  colors.HexColor("#f97316")),
    "acute_concern":    ("Acute Concern",     colors.HexColor("#ef4444")),
}


class ReportService:

    def weekly_summary(self, patient: Patient, sessions: list[ConversationSession]) -> str:
        """Plain-English weekly summary — used by /api/reports/{patient_id}/weekly."""
        if not sessions:
            return f"No Cognia sessions recorded for {patient.name} yet."

        avg   = sum(s.overall_score for s in sessions) / len(sessions)
        trend = [{"score": s.overall_score, "status": s.status} for s in sessions]
        latest_status = sessions[-1].status

        return _gemini.generate_weekly_report(
            patient_name=patient.name,
            session_count=len(sessions),
            avg_score=avg,
            latest_status=latest_status,
            trend=trend,
        )

    def generate_pdf(self, patient: Patient, sessions: list[ConversationSession]) -> bytes:
        """
        Generate a clinical-grade PDF report.
        Returns raw PDF bytes — FastAPI sends as application/pdf response.
        """
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer, pagesize=A4,
            leftMargin=0.75*inch, rightMargin=0.75*inch,
            topMargin=0.75*inch,  bottomMargin=0.75*inch,
        )

        styles  = getSampleStyleSheet()
        story   = []

        # ── Header ────────────────────────────────────────────────────────────
        title_style = ParagraphStyle(
            "CogniaTitle", parent=styles["Title"],
            fontSize=22, textColor=colors.HexColor("#1e3a5f"), spaceAfter=4,
        )
        story.append(Paragraph("Cognia Cognitive Health Report", title_style))
        story.append(Paragraph(
            f"<font color='#6b7280'>Generated {datetime.now().strftime('%B %d, %Y')}</font>",
            styles["Normal"],
        ))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#e5e7eb"), spaceAfter=12))

        # ── Patient Info ──────────────────────────────────────────────────────
        story.append(Paragraph("Patient Information", styles["Heading2"]))
        patient_data = [
            ["Name",     patient.name],
            ["Age",      str(patient.age)],
            ["Language", patient.preferred_language],
            ["Report Period", f"{sessions[0].created_at.strftime('%b %d')} – {sessions[-1].created_at.strftime('%b %d, %Y')}" if sessions else "N/A"],
        ]
        pt = Table(patient_data, colWidths=[1.5*inch, 4*inch])
        pt.setStyle(TableStyle([
            ("FONTSIZE",    (0,0), (-1,-1), 10),
            ("FONTNAME",    (0,0), (0,-1),  "Helvetica-Bold"),
            ("ROWBACKGROUNDS", (0,0), (-1,-1), [colors.white, colors.HexColor("#f8fafc")]),
            ("GRID",        (0,0), (-1,-1), 0.5, colors.HexColor("#e5e7eb")),
            ("PADDING",     (0,0), (-1,-1), 6),
        ]))
        story.append(pt)
        story.append(Spacer(1, 0.2*inch))

        # ── Summary Stats ─────────────────────────────────────────────────────
        if sessions:
            avg   = sum(s.overall_score for s in sessions) / len(sessions)
            trend = [{"score": s.overall_score, "status": s.status} for s in sessions]
            latest_status = sessions[-1].status
            status_label, status_color = STATUS_DISPLAY.get(latest_status, ("Unknown", colors.grey))

            story.append(Paragraph("Summary", styles["Heading2"]))
            summary_data = [
                ["Total Sessions",    str(len(sessions))],
                ["Average Score",     f"{avg:.1f} / 100"],
                ["Current Status",    status_label],
                ["Latest Score",      f"{sessions[-1].overall_score:.1f} / 100"],
            ]
            st = Table(summary_data, colWidths=[2*inch, 3.5*inch])
            st.setStyle(TableStyle([
                ("FONTSIZE",    (0,0), (-1,-1), 10),
                ("FONTNAME",    (0,0), (0,-1),  "Helvetica-Bold"),
                ("TEXTCOLOR",   (1,2), (1,2),    status_color),
                ("ROWBACKGROUNDS", (0,0), (-1,-1), [colors.white, colors.HexColor("#f8fafc")]),
                ("GRID",        (0,0), (-1,-1), 0.5, colors.HexColor("#e5e7eb")),
                ("PADDING",     (0,0), (-1,-1), 6),
            ]))
            story.append(st)
            story.append(Spacer(1, 0.2*inch))

            # ── AI Weekly Summary ─────────────────────────────────────────────
            story.append(Paragraph("Clinical Observations", styles["Heading2"]))
            summary_text = _gemini.generate_weekly_report(
                patient.name, len(sessions), avg, latest_status, trend
            )
            story.append(Paragraph(summary_text, styles["Normal"]))
            story.append(Spacer(1, 0.2*inch))

            # ── Session History Table ─────────────────────────────────────────
            story.append(Paragraph("Session History (Last 30)", styles["Heading2"]))
            table_data = [["Date", "Score", "Status"]]
            for s in sessions[-30:]:
                label, _ = STATUS_DISPLAY.get(s.status, ("Unknown", colors.grey))
                table_data.append([
                    s.created_at.strftime("%b %d, %Y") if s.created_at else "N/A",
                    f"{s.overall_score:.1f}",
                    label,
                ])
            ht = Table(table_data, colWidths=[2*inch, 1.5*inch, 2*inch])
            ht.setStyle(TableStyle([
                ("BACKGROUND",  (0,0), (-1,0),  colors.HexColor("#1e3a5f")),
                ("TEXTCOLOR",   (0,0), (-1,0),  colors.white),
                ("FONTNAME",    (0,0), (-1,0),  "Helvetica-Bold"),
                ("FONTSIZE",    (0,0), (-1,-1), 9),
                ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f0f4f8")]),
                ("GRID",        (0,0), (-1,-1), 0.5, colors.HexColor("#e5e7eb")),
                ("PADDING",     (0,0), (-1,-1), 6),
            ]))
            story.append(ht)

        # ── Disclaimer ────────────────────────────────────────────────────────
        story.append(Spacer(1, 0.3*inch))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#e5e7eb")))
        disclaimer_style = ParagraphStyle(
            "Disclaimer", parent=styles["Normal"],
            fontSize=8, textColor=colors.HexColor("#9ca3af"), spaceBefore=8,
        )
        story.append(Paragraph(
            "DISCLAIMER: This report is generated by Cognia, an AI-powered speech pattern monitoring system. "
            "It is NOT a medical diagnosis and should not be used as a substitute for professional clinical assessment. "
            "Please consult a qualified neurologist or geriatrician for cognitive evaluation.",
            disclaimer_style,
        ))

        doc.build(story)
        return buffer.getvalue()
