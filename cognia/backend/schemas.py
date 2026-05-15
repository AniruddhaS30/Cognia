from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class PatientCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    age: int = Field(..., ge=1, le=120)
    preferred_language: str = "Hindi"
    family_email: str | None = None


class PatientRead(PatientCreate):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class SessionStartRequest(BaseModel):
    patient_id: int


class SessionStartResponse(BaseModel):
    session_id: int
    prompt: str


class SessionTurnRequest(BaseModel):
    text: str = Field(..., min_length=1)
    response_latency_ms: int | None = Field(default=None, ge=0)


class MarkerScoreRead(BaseModel):
    marker_key: str
    marker_name: str
    score: float
    evidence: str

    class Config:
        from_attributes = True


class SessionRead(BaseModel):
    id: int
    patient_id: int
    transcript: str
    detected_language: str
    overall_score: float
    status: str
    metadata_json: dict[str, Any]
    created_at: datetime
    updated_at: datetime
    marker_scores: list[MarkerScoreRead] = []

    class Config:
        from_attributes = True


class SessionTurnResponse(BaseModel):
    session: SessionRead
    next_prompt: str
    alert_triggered: bool


class PatientSummary(BaseModel):
    patient: PatientRead
    session_count: int
    latest_status: str
    average_score: float
    trend: list[dict[str, Any]]
