from __future__ import annotations

from datetime import datetime
import uuid

from sqlalchemy import DateTime, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.base import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


class MemoryRevision(Base):
    __tablename__ = "memory_revisions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    memory_id: Mapped[str] = mapped_column(ForeignKey("memory_items.id"), nullable=False, index=True)
    editor: Mapped[str] = mapped_column(String(50), nullable=False, default="manual")
    before_summary: Mapped[str] = mapped_column(Text, nullable=False)
    after_summary: Mapped[str] = mapped_column(Text, nullable=False)
    before_importance: Mapped[float] = mapped_column(Float, nullable=False)
    after_importance: Mapped[float] = mapped_column(Float, nullable=False)
    before_confidence: Mapped[float] = mapped_column(Float, nullable=False)
    after_confidence: Mapped[float] = mapped_column(Float, nullable=False)
    before_status: Mapped[str] = mapped_column(String(50), nullable=False)
    after_status: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), nullable=False, default=datetime.utcnow)

    memory = relationship("MemoryItem", back_populates="revisions")
