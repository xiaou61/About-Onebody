import asyncio
import json
from typing import Iterable
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.api.graph_trace import build_graph_history_checkpoint_response
from backend.app.core.config import get_settings
from backend.app.db.session import get_db
from backend.app.graphs.chat.graph import build_chat_graph
from backend.app.graphs.runtime import build_chat_thread_id, build_graph_config
from backend.app.models import Agent, ChatMessage, ChatSession
from backend.app.repositories.memory_repository import MemoryRepository
from backend.app.schemas.chat import (
    ChatGraphHistoryResponse,
    ChatMessageResponse,
    ChatRequest,
    ChatSessionResponse,
)
from backend.app.services.adapters.factory import build_llm, build_retrieval_query_planner
from backend.app.services.memory.search import MemorySearchService
from backend.app.services.memory.source_chunk_search import SourceChunkSearchService
from backend.app.services.vector.embeddings import build_embedding_provider
from backend.app.services.vector.source_chunk_index import build_source_chunk_index
from backend.app.services.vector.qdrant_client import build_memory_index


router = APIRouter(prefix="/api/chat", tags=["chat"])


def chunk_message(content: str, chunk_size: int = 24) -> Iterable[str]:
    text = content.strip()
    if not text:
        return [""]

    return [text[index : index + chunk_size] for index in range(0, len(text), chunk_size)]


def encode_sse(event: str, payload: dict[str, str]) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


@router.post("/{agent_id}/stream", status_code=status.HTTP_200_OK)
def chat(agent_id: str, payload: ChatRequest, db: Session = Depends(get_db)) -> StreamingResponse:
    graph = build_chat_graph()
    settings = get_settings()
    resolved_session_id = payload.session_id or str(uuid4())
    thread_id = build_chat_thread_id(agent_id=agent_id, session_id=resolved_session_id)
    embedding_provider = build_embedding_provider(settings)
    memory_service = MemorySearchService(
        repo=MemoryRepository(db),
        vector_index=build_memory_index(settings, embedding_provider=embedding_provider),
        default_limit=settings.rag_memory_limit,
        evidence_limit_per_memory=settings.rag_evidence_limit_per_memory,
    )
    result = graph.invoke(
        {
            "agent_id": agent_id,
            "session_id": resolved_session_id,
            "user_message": payload.message,
        },
        config=build_graph_config(thread_id=thread_id),
        context={
            "db": db,
            "memory_service": memory_service,
            "source_chunk_service": SourceChunkSearchService(
                repo=MemoryRepository(db),
                embedding_provider=embedding_provider,
                vector_index=build_source_chunk_index(settings, embedding_provider=embedding_provider),
                default_limit=settings.rag_source_chunk_limit,
                scan_limit=settings.rag_source_chunk_scan_limit,
                candidate_multiplier=settings.rag_source_chunk_candidate_multiplier,
            ),
            "llm": build_llm(settings),
            "retrieval_query_planner": build_retrieval_query_planner(settings),
        },
    )

    async def stream_events():
        yield encode_sse("session", {"session_id": result["session_id"]})
        for chunk in chunk_message(result["assistant_message"]):
            if chunk:
                yield encode_sse("delta", {"delta": chunk})
                await asyncio.sleep(0)
        yield encode_sse(
            "done",
            {
                "session_id": result["session_id"],
                "assistant_message": result["assistant_message"],
            },
        )

    return StreamingResponse(
        stream_events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/sessions/{session_id}/graph", response_model=ChatGraphHistoryResponse)
def get_chat_graph_history(session_id: str, db: Session = Depends(get_db)) -> ChatGraphHistoryResponse:
    session = db.get(ChatSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Chat session not found")

    graph = build_chat_graph()
    thread_id = build_chat_thread_id(agent_id=session.agent_id, session_id=session.id)
    config = build_graph_config(thread_id=thread_id)
    current = graph.get_state(config)
    history = list(graph.get_state_history(config))

    return ChatGraphHistoryResponse(
        session_id=session.id,
        thread_id=thread_id,
        current=build_graph_history_checkpoint_response(current),
        history=[build_graph_history_checkpoint_response(item) for item in history],
    )


@router.get("/{agent_id}/sessions", response_model=list[ChatSessionResponse])
def list_chat_sessions(agent_id: str, db: Session = Depends(get_db)) -> list[ChatSessionResponse]:
    agent = db.get(Agent, agent_id)
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")

    message_count = (
        select(func.count(ChatMessage.id))
        .where(ChatMessage.session_id == ChatSession.id)
        .correlate(ChatSession)
        .scalar_subquery()
    )
    last_message_preview = (
        select(ChatMessage.content)
        .where(ChatMessage.session_id == ChatSession.id)
        .order_by(ChatMessage.created_at.desc())
        .limit(1)
        .correlate(ChatSession)
        .scalar_subquery()
    )
    last_message_at = (
        select(ChatMessage.created_at)
        .where(ChatMessage.session_id == ChatSession.id)
        .order_by(ChatMessage.created_at.desc())
        .limit(1)
        .correlate(ChatSession)
        .scalar_subquery()
    )
    rows = db.execute(
        select(
            ChatSession,
            message_count.label("message_count"),
            last_message_preview.label("last_message_preview"),
            last_message_at.label("last_message_at"),
        )
        .where(ChatSession.agent_id == agent_id)
        .order_by(ChatSession.created_at.desc())
    ).all()

    return [
        (
            ChatSessionResponse(
                id=session.id,
                agent_id=session.agent_id,
                user_id=session.user_id,
                title=session.title,
                created_at=session.created_at,
                message_count=count,
                last_message_preview=preview[:80] if preview else None,
                last_message_at=last_seen_at,
            )
        )
        for session, count, preview, last_seen_at in rows
    ]


@router.get("/sessions/{session_id}/messages", response_model=list[ChatMessageResponse])
def list_chat_messages(session_id: str, db: Session = Depends(get_db)) -> list[ChatMessageResponse]:
    session = db.get(ChatSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Chat session not found")

    messages = list(
        db.scalars(
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.asc())
        )
    )
    return [ChatMessageResponse.model_validate(message) for message in messages]
