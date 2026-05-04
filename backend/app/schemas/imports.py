from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class CreateImportJobRequest(BaseModel):
    subject_id: str = Field(..., min_length=1)
    source_type: Literal["chat", "image", "video", "audio", "archive"] = "chat"
    original_filename: Optional[str] = None


class ImportJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    subject_id: str
    source_type: str
    status: str
    storage_type: str
    source_path: Optional[str] = None
    original_filename: Optional[str] = None
    created_at: datetime


class UploadImportAssetResponse(BaseModel):
    relative_path: str
    mime_type: str
    size_bytes: int


class ImportJobMemoryPreviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    memory_type: str
    summary: str
    importance: float
    confidence: float
    created_at: datetime


class ImportJobEvidencePreviewResponse(BaseModel):
    id: str
    memory_id: str
    memory_type: str
    memory_summary: str
    label: str
    excerpt: str
    created_at: datetime


class ImportJobInsightsResponse(BaseModel):
    job_id: str
    persona_core_id: Optional[str] = None
    persona_core_name: Optional[str] = None
    memory_count: int = 0
    evidence_count: int = 0
    source_chunk_count: int = 0
    source_label: Optional[str] = None
    latest_excerpt: Optional[str] = None
    memory_type_counts: dict[str, int] = Field(default_factory=dict)
    recent_memories: list[ImportJobMemoryPreviewResponse] = Field(default_factory=list)
    recent_evidences: list[ImportJobEvidencePreviewResponse] = Field(default_factory=list)
