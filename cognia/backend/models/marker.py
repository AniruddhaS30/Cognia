from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


class MarkerScore(Base):
    __tablename__ = "marker_scores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("conversation_sessions.id"), nullable=False, index=True)
    marker_key: Mapped[str] = mapped_column(String(80), nullable=False)
    marker_name: Mapped[str] = mapped_column(String(120), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    evidence: Mapped[str] = mapped_column(Text, default="")

    session = relationship("ConversationSession", back_populates="marker_scores")
