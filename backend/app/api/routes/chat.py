from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db.session import get_db
from backend.app.graphs.chat.graph import build_chat_graph
from backend.app.models import Agent, ChatMessage, ChatSession
from backend.app.repositories.memory_repository import MemoryRepository
from backend.app.schemas.chat import (
    ChatMessageResponse,
    ChatRequest,
    ChatResponse,
    ChatSessionResponse,
)
from backend.app.services.adapters.fake_llm import FakeLLM
from backend.app.services.memory.search import MemorySearchService
from backend.app.services.vector.qdrant_client import QdrantMemoryIndex


router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("/{agent_id}/stream", response_model=ChatResponse, status_code=status.HTTP_200_OK)
def chat(agent_id: str, payload: ChatRequest, db: Session = Depends(get_db)) -> ChatResponse:
    graph = build_chat_graph()
    memory_service = MemorySearchService(
        repo=MemoryRepository(db),
        vector_index=QdrantMemoryIndex(),
    )
    result = graph.invoke(
        {
            "agent_id": agent_id,
            "session_id": payload.session_id,
            "user_message": payload.message,
            "db": db,
            "memory_service": memory_service,
            "llm": FakeLLM(),
        }
    )
    return ChatResponse(session_id=result["session_id"], assistant_message=result["assistant_message"])


@router.get("/{agent_id}/sessions", response_model=list[ChatSessionResponse])
def list_chat_sessions(agent_id: str, db: Session = Depends(get_db)) -> list[ChatSessionResponse]:
    agent = db.get(Agent, agent_id)
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")

    sessions = list(
        db.scalars(
            select(ChatSession)
            .where(ChatSession.agent_id == agent_id)
            .order_by(ChatSession.created_at.desc())
        )
    )
    responses = []
    for session in sessions:
        messages = list(
            db.scalars(
                select(ChatMessage)
                .where(ChatMessage.session_id == session.id)
                .order_by(ChatMessage.created_at.asc())
            )
        )
        last_message = messages[-1] if messages else None
        responses.append(
            ChatSessionResponse(
                id=session.id,
                agent_id=session.agent_id,
                user_id=session.user_id,
                title=session.title,
                created_at=session.created_at,
                message_count=len(messages),
                last_message_preview=last_message.content[:80] if last_message else None,
                last_message_at=last_message.created_at if last_message else None,
            )
        )
    return responses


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
