from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


MEMORY_STATUSES = {"active", "archived", "corrected"}


class MemoryCreate(BaseModel):
    user_id: str
    subject_id: str
    persona_core_id: str
    agent_id: Optional[str] = None
    memory_type: str
    summary: str = Field(..., min_length=1, max_length=500)
    importance: float = Field(0.5, ge=0.0, le=1.0)
    confidence: float = Field(0.5, ge=0.0, le=1.0)
    happened_at: Optional[datetime] = None
    valid_from: Optional[datetime] = None
    valid_to: Optional[datetime] = None


class MemoryUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: Optional[str] = Field(None, min_length=1, max_length=500)
    importance: Optional[float] = Field(None, ge=0.0, le=1.0)
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    status: Optional[str] = None

    @field_validator("summary")
    @classmethod
    def normalize_summary(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value

        normalized = value.strip()
        if not normalized:
            raise ValueError("Summary must not be empty")
        return normalized

    @field_validator("status")
    @classmethod
    def normalize_status(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value

        normalized = value.strip().lower()
        if normalized not in MEMORY_STATUSES:
            raise ValueError("Unsupported memory status")
        return normalized


class MemoryHit(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    memory_type: str
    summary: str
    importance: float
    confidence: float
    agent_id: Optional[str] = None
    created_at: Optional[datetime] = None


class MemoryRevisionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    memory_id: str
    editor: str
    before_summary: str
    after_summary: str
    before_importance: float
    after_importance: float
    before_confidence: float
    after_confidence: float
    before_status: str
    after_status: str
    created_at: datetime


class MemoryEvidenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    memory_id: str
    evidence_type: str
    source_id: Optional[str] = None
    label: str
    excerpt: str
    created_at: datetime


class MemoryImportSourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    subject_id: str
    source_type: str
    status: str
    source_path: Optional[str] = None
    original_filename: Optional[str] = None
    created_at: datetime


class MemoryHistoryResponse(BaseModel):
    memory_id: str
    origin_summary: str
    evidences: list[MemoryEvidenceResponse]
    revisions: list[MemoryRevisionResponse]
    import_jobs: list[MemoryImportSourceResponse] = []


class MemoryRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    subject_id: str
    persona_core_id: str
    agent_id: Optional[str] = None
    memory_type: str
    summary: str
    importance: float
    confidence: float
    happened_at: Optional[datetime] = None
    valid_from: Optional[datetime] = None
    valid_to: Optional[datetime] = None
    status: str
    created_at: Optional[datetime] = None
