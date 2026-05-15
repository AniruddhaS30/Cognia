"""
AlertService — Real Gmail SMTP email alerts.
Replaces the stub that detected but never actually sent anything.
Fires when a session hits acute_concern (RED) status.
"""

from __future__ import annotations
import smtplib
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from config import get_settings
from models.patient import Patient
from models.session import ConversationSession

settings = get_settings()

STATUS_COLORS = {
    "healthy":          "#22c55e",
    "mild_concern":     "#eab308",
    "moderate_concern": "#f97316",
    "acute_concern":    "#ef4444",
}


class AlertService:

    def maybe_alert(self, patient: Patient, session: ConversationSession) -> bool:
        """
        Send alert email if session is acute_concern AND patient has a family email.
        Returns True if alert was sent.
        """
        if session.status != "acute_concern":
            return False
        if not patient.family_email:
            return False

        return self._send_email(patient, session)

    def _send_email(self, patient: Patient, session: ConversationSession) -> bool:
        if not settings.gmail_sender or not settings.gmail_password:
            print("⚠️  Gmail not configured — alert not sent. Set GMAIL_SENDER and GMAIL_PASSWORD in .env")
            return False

        subject = f"🔴 Cognia Alert: {patient.name} needs your attention"

        # Build marker table rows
        marker_rows = ""
        for marker in session.marker_scores:
            color = "#ef4444" if marker.score < 50 else "#eab308" if marker.score < 70 else "#22c55e"
            marker_rows += (
                f"<tr>"
                f"<td style='padding:6px 12px;border-bottom:1px solid #f0f0f0'>{marker.marker_name}</td>"
                f"<td style='padding:6px 12px;border-bottom:1px solid #f0f0f0;"
                f"color:{color};font-weight:bold'>{marker.score:.0f}/100</td>"
                f"<td style='padding:6px 12px;border-bottom:1px solid #f0f0f0;"
                f"font-size:12px;color:#6b7280'>{marker.evidence}</td>"
                f"</tr>"
            )

        session_date = session.created_at.strftime("%B %d, %Y at %I:%M %p") if session.created_at else "today"

        html = f"""
<html><body style="font-family:Arial,sans-serif;max-width:620px;margin:auto;color:#1f2937">

  <div style="background:#ef4444;padding:20px 24px;border-radius:10px 10px 0 0">
    <h2 style="color:white;margin:0;font-size:20px">🔴 Cognia Cognitive Health Alert</h2>
    <p style="color:#fecaca;margin:4px 0 0 0;font-size:14px">Immediate attention recommended</p>
  </div>

  <div style="background:white;padding:24px;border:1px solid #e5e7eb;border-top:none;border-radius:0 0 10px 10px">

    <p style="font-size:15px">
      A Cognia session for <strong>{patient.name}</strong> (age {patient.age})
      on <strong>{session_date}</strong> has been flagged.
    </p>

    <div style="background:#fef2f2;border:1px solid #fecaca;border-radius:8px;padding:16px;margin:16px 0">
      <p style="margin:0;font-size:20px;font-weight:bold;color:#ef4444">
        Overall Score: {session.overall_score:.0f} / 100
      </p>
      <p style="margin:4px 0 0 0;color:#6b7280;font-size:13px">
        Status: Acute Concern — consistent decline detected
      </p>
    </div>

    <h3 style="font-size:15px;margin-bottom:8px">Cognitive Marker Breakdown</h3>
    <table style="width:100%;border-collapse:collapse;font-size:13px">
      <thead>
        <tr style="background:#f9fafb">
          <th style="padding:8px 12px;text-align:left;border-bottom:2px solid #e5e7eb">Marker</th>
          <th style="padding:8px 12px;text-align:left;border-bottom:2px solid #e5e7eb">Score</th>
          <th style="padding:8px 12px;text-align:left;border-bottom:2px solid #e5e7eb">Evidence</th>
        </tr>
      </thead>
      <tbody>{marker_rows}</tbody>
    </table>

    <div style="background:#fffbeb;border:1px solid #fde68a;border-radius:8px;padding:14px;margin-top:20px">
      <p style="margin:0;font-size:13px;color:#92400e">
        <strong>Important:</strong> This is not a medical diagnosis. Cognia detects
        speech-pattern trends — it cannot confirm or diagnose cognitive decline.
        Please consult a qualified healthcare professional for a clinical assessment.
      </p>
    </div>

    <p style="margin-top:20px;font-size:13px;color:#6b7280">
      — The Cognia Team<br>
      <em>Early detection. Peace of mind.</em>
    </p>
  </div>

</body></html>
"""

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"]    = settings.gmail_sender
        msg["To"]      = patient.family_email
        msg.attach(MIMEText(html, "html"))

        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
                server.login(settings.gmail_sender, settings.gmail_password)
                server.sendmail(settings.gmail_sender, patient.family_email, msg.as_string())
            print(f"✅ Alert sent to {patient.family_email}")
            return True
        except Exception as e:
            print(f"❌ Alert email failed: {e}")
            return False
