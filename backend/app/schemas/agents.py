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
