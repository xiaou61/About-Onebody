from __future__ import annotations

from datetime import datetime
import uuid
from typing import Optional

from sqlalchemy import DateTime, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.base import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


class MemoryItem(Base):
    __tablename__ = "memory_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    subject_id: Mapped[str] = mapped_column(ForeignKey("subjects.id"), nullable=False, index=True)
    persona_core_id: Mapped[str] = mapped_column(ForeignKey("persona_cores.id"), nullable=False, index=True)
    agent_id: Mapped[Optional[str]] = mapped_column(ForeignKey("agents.id"), nullable=True, index=True)
    memory_type: Mapped[str] = mapped_column(String(50), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    importance: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    happened_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=False), nullable=True)
    valid_from: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=False), nullable=True)
    valid_to: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=False), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), nullable=False, default=datetime.utcnow)

    user = relationship("User")
    subject = relationship("Subject")
    persona_core = relationship("PersonaCore")
    agent = relationship("Agent")
    embeddings = relationship("MemoryEmbedding", back_populates="memory", cascade="all, delete-orphan")
    evidences = relationship("MemoryEvidence", back_populates="memory", cascade="all, delete-orphan")
    revisions = relationship("MemoryRevision", back_populates="memory", cascade="all, delete-orphan")
