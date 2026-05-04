from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    session_id: str
    assistant_message: str


class ChatSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    agent_id: str
    user_id: str
    title: str
    created_at: datetime
    message_count: int = 0
    last_message_preview: Optional[str] = None
    last_message_at: Optional[datetime] = None


class ChatMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    role: str
    content: str
    created_at: datetime


class ChatGraphCheckpointResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    node: str
    phase: Optional[str] = None
    status: str
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    duration_ms: Optional[int] = None


class ChatGraphWarningResponse(BaseModel):
    code: str
    message: str
    level: str = "warning"
    node: Optional[str] = None


class ChatGraphTraceResponse(BaseModel):
    status: str
    latest_node: Optional[str] = None
    stages: dict[str, ChatGraphCheckpointResponse] = Field(default_factory=dict)
    timeline: list[ChatGraphCheckpointResponse] = Field(default_factory=list)
    warnings: list[ChatGraphWarningResponse] = Field(default_factory=list)
    reflection_enqueued: Optional[bool] = None
    reflection_status: Optional[str] = None


class ChatGraphHistoryCheckpointResponse(BaseModel):
    thread_id: str
    checkpoint_id: Optional[str] = None
    created_at: Optional[str] = None
    next_nodes: list[str] = Field(default_factory=list)
    status: str
    latest_node: Optional[str] = None
    trace: ChatGraphTraceResponse
    values: dict[str, Any] = Field(default_factory=dict)


class ChatGraphHistoryResponse(BaseModel):
    session_id: str
    thread_id: str
    current: ChatGraphHistoryCheckpointResponse
    history: list[ChatGraphHistoryCheckpointResponse] = Field(default_factory=list)
