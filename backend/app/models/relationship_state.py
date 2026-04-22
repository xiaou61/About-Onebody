from __future__ import annotations

from datetime import datetime
import uuid
from typing import Optional

from sqlalchemy import DateTime, Float, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.base import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


class RelationshipState(Base):
    __tablename__ = "relationship_states"
    __table_args__ = (UniqueConstraint("agent_id", name="uq_relationship_states_agent_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id"), nullable=False, index=True)
    session_id: Mapped[Optional[str]] = mapped_column(ForeignKey("chat_sessions.id"), nullable=True, index=True)
    trust: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    intimacy: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    agent = relationship("Agent")
    session = relationship("ChatSession")
