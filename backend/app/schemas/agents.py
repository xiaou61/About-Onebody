from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from backend.app.schemas.memory import MemoryHit


class AgentCreateRequest(BaseModel):
    user_id: str = Field(..., min_length=1)
    subject_id: str = Field(..., min_length=1)
    persona_core_id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1, max_length=120)
    mode: str = "default"


class AgentCloneRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)


class AgentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    subject_id: str
    persona_core_id: str
    name: str
    mode: str
    status: str


class PersonaCoreBuildRequest(BaseModel):
    user_id: str = Field(..., min_length=1)
    subject_id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1, max_length=120)
    summary: Optional[str] = None


class PersonaCoreResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    subject_id: str
    name: str
    summary: Optional[str] = None
    is_active: bool


class RelationshipStateResponse(BaseModel):
    trust: float = 0.0
    intimacy: float = 0.0


class ProfileSnapshotResponse(BaseModel):
    summary: str = "最近对话较少"
    memory_count: int = 0


class AgentContextResponse(BaseModel):
    agent_id: str
    persona_core_id: str
    session_id: Optional[str] = None
    recent_turn_count: int = 0
    relationship_state: RelationshipStateResponse
    profile_snapshot: ProfileSnapshotResponse
    memory_items: list[MemoryHit]


class AgentRagPreviewMemoryEvidenceResponse(BaseModel):
    label: str
    excerpt: str
    evidence_type: str
    created_at: Optional[datetime] = None


class AgentRagPreviewMemoryResponse(MemoryHit):
    evidences: list[AgentRagPreviewMemoryEvidenceResponse] = Field(default_factory=list)


class AgentRagPreviewSourceChunkResponse(BaseModel):
    id: str
    source_name: str
    speaker: str
    content_text: str
    raw_timestamp: Optional[str] = None
    score: float


class AgentRagPreviewPlanResponse(BaseModel):
    original_query: str
    semantic_query: str
    keywords: list[str]
    expanded_queries: list[str]
    source: str


class AgentRagPreviewResponse(BaseModel):
    agent_id: str
    query: str
    retrieval_plan: AgentRagPreviewPlanResponse
    memory_count: int
    source_chunk_count: int
    memories: list[AgentRagPreviewMemoryResponse]
    source_chunks: list[AgentRagPreviewSourceChunkResponse]
