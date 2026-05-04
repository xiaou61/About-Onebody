from __future__ import annotations

from datetime import datetime
import uuid

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.base import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


class ImportSourceChunkEmbedding(Base):
    __tablename__ = "import_source_chunk_embeddings"
    __table_args__ = (
        UniqueConstraint("source_chunk_id", "embedding_model", name="uq_import_source_chunk_embeddings_chunk_model"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    source_chunk_id: Mapped[str] = mapped_column(ForeignKey("import_source_chunks.id"), nullable=False, index=True)
    embedding_model: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    dimensions: Mapped[int] = mapped_column(Integer, nullable=False)
    vector_json: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    source_chunk = relationship("ImportSourceChunk", back_populates="embeddings")
