from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.api.graph_trace import build_graph_history_checkpoint_response
from backend.app.core.config import get_settings
from backend.app.db.session import get_db
from backend.app.graphs.reflection.graph import build_reflection_graph
from backend.app.graphs.runtime import build_graph_config, build_reflection_thread_id
from backend.app.models import Agent, ChatMessage, ChatSession, PersonaCore, ProfileSnapshot, RelationshipState
from backend.app.repositories.memory_repository import MemoryRepository
from backend.app.schemas.agents import (
    AgentCloneRequest,
    AgentContextResponse,
    AgentCreateRequest,
    AgentRagPreviewResponse,
    AgentResponse,
    ProfileSnapshotResponse,
    RelationshipStateResponse,
)
from backend.app.schemas.chat import ChatGraphHistoryResponse
from backend.app.schemas.memory import MemoryHit
from backend.app.services.memory.search import MemorySearchService
from backend.app.services.memory.source_chunk_search import SourceChunkSearchService
from backend.app.services.adapters.factory import build_retrieval_query_planner
from backend.app.services.vector.embeddings import build_embedding_provider
from backend.app.services.vector.source_chunk_index import build_source_chunk_index
from backend.app.services.vector.qdrant_client import build_memory_index


router = APIRouter(prefix="/api/agents", tags=["agents"])


def resolve_active_session(agent_id: str, session_id: Optional[str], db: Session) -> Optional[ChatSession]:
    active_session = None
    if session_id:
        active_session = db.get(ChatSession, session_id)
        if active_session is None or active_session.agent_id != agent_id:
            raise HTTPException(status_code=404, detail="Chat session not found")
    else:
        active_session = db.scalars(
            select(ChatSession)
            .where(ChatSession.agent_id == agent_id)
            .order_by(ChatSession.created_at.desc())
        ).first()
    return active_session


def load_recent_messages(session_id: Optional[str], db: Session, limit: int = 8) -> list[ChatMessage]:
    if not session_id:
        return []

    messages = list(
        db.scalars(
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.desc())
            .limit(limit)
        )
    )
    return list(reversed(messages))


@router.post("", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
def create_agent(payload: AgentCreateRequest, db: Session = Depends(get_db)) -> AgentResponse:
    persona_core = db.get(PersonaCore, payload.persona_core_id)
    if persona_core is None:
        raise HTTPException(status_code=404, detail="Persona core not found")

    agent = Agent(
        user_id=payload.user_id,
        subject_id=payload.subject_id,
        persona_core_id=payload.persona_core_id,
        name=payload.name,
        mode=payload.mode,
    )
    db.add(agent)
    db.commit()
    db.refresh(agent)
    return AgentResponse.model_validate(agent)


@router.get("", response_model=list[AgentResponse])
def list_agents(db: Session = Depends(get_db)) -> list[AgentResponse]:
    agents = list(db.scalars(select(Agent)))
    return [AgentResponse.model_validate(agent) for agent in agents]


@router.get("/{agent_id}", response_model=AgentResponse)
def get_agent(agent_id: str, db: Session = Depends(get_db)) -> AgentResponse:
    agent = db.get(Agent, agent_id)
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")
    return AgentResponse.model_validate(agent)


@router.post("/{agent_id}/clone", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
def clone_agent(
    agent_id: str,
    payload: AgentCloneRequest,
    db: Session = Depends(get_db),
) -> AgentResponse:
    source = db.get(Agent, agent_id)
    if source is None:
        raise HTTPException(status_code=404, detail="Agent not found")

    cloned = Agent(
        user_id=source.user_id,
        subject_id=source.subject_id,
        persona_core_id=source.persona_core_id,
        name=payload.name,
        mode=source.mode,
        status=source.status,
    )
    db.add(cloned)
    db.commit()
    db.refresh(cloned)
    return AgentResponse.model_validate(cloned)


@router.get("/{agent_id}/context", response_model=AgentContextResponse)
def get_agent_context(
    agent_id: str,
    session_id: Optional[str] = None,
    db: Session = Depends(get_db),
) -> AgentContextResponse:
    agent = db.get(Agent, agent_id)
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")

    active_session = resolve_active_session(agent_id, session_id, db)
    recent_messages = load_recent_messages(active_session.id if active_session else None, db)

    stored_relationship = db.scalars(
        select(RelationshipState).where(RelationshipState.agent_id == agent.id)
    ).one_or_none()
    stored_snapshot = db.scalars(
        select(ProfileSnapshot).where(ProfileSnapshot.agent_id == agent.id)
    ).one_or_none()

    relationship_payload = None
    profile_payload = None
    if stored_relationship is not None and stored_snapshot is not None:
        relationship_payload = {
            "trust": stored_relationship.trust,
            "intimacy": stored_relationship.intimacy,
        }
        profile_payload = {
            "summary": stored_snapshot.summary,
            "memory_count": stored_snapshot.memory_count,
        }
    else:
        reflection_result = build_reflection_graph().invoke(
            {
                "agent_id": agent.id,
                "session_id": active_session.id if active_session else None,
                "recent_turns": [
                    {"role": message.role, "content": message.content}
                    for message in recent_messages
                ],
            },
            config=build_graph_config(
                thread_id=build_reflection_thread_id(
                    agent_id=agent.id,
                    session_id=active_session.id if active_session else None,
                )
            ),
        )
        relationship_payload = reflection_result.get("relationship_state", {})
        profile_payload = reflection_result.get("profile_snapshot", {})

    memory_repo = MemoryRepository(db)
    memory_count = memory_repo.count_for_persona(
        persona_core_id=agent.persona_core_id,
        agent_id=agent.id,
    )
    sorted_memories = memory_repo.list_top_for_persona(
        persona_core_id=agent.persona_core_id,
        agent_id=agent.id,
        limit=6,
    )

    return AgentContextResponse(
        agent_id=agent.id,
        persona_core_id=agent.persona_core_id,
        session_id=active_session.id if active_session else None,
        recent_turn_count=len(recent_messages),
        relationship_state=RelationshipStateResponse(**relationship_payload),
        profile_snapshot=ProfileSnapshotResponse(
            **{
                **profile_payload,
                "memory_count": profile_payload.get("memory_count", memory_count),
            }
        ),
        memory_items=[MemoryHit.model_validate(item) for item in sorted_memories],
    )


@router.get("/{agent_id}/rag-preview", response_model=AgentRagPreviewResponse)
def get_agent_rag_preview(
    agent_id: str,
    query: str,
    db: Session = Depends(get_db),
) -> AgentRagPreviewResponse:
    agent = db.get(Agent, agent_id)
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")

    normalized_query = query.strip()
    if not normalized_query:
        raise HTTPException(status_code=400, detail="Query must not be empty")

    settings = get_settings()
    embedding_provider = build_embedding_provider(settings)
    memory_repo = MemoryRepository(db)
    memory_service = MemorySearchService(
        repo=memory_repo,
        vector_index=build_memory_index(settings, embedding_provider=embedding_provider),
        default_limit=settings.rag_memory_limit,
        evidence_limit_per_memory=settings.rag_evidence_limit_per_memory,
    )
    source_chunk_service = SourceChunkSearchService(
        repo=memory_repo,
        embedding_provider=embedding_provider,
        vector_index=build_source_chunk_index(settings, embedding_provider=embedding_provider),
        default_limit=settings.rag_source_chunk_limit,
        scan_limit=settings.rag_source_chunk_scan_limit,
        candidate_multiplier=settings.rag_source_chunk_candidate_multiplier,
    )
    persona = db.get(PersonaCore, agent.persona_core_id)
    retrieval_plan = build_retrieval_query_planner(settings).plan(
        normalized_query,
        persona_summary=persona.summary if persona else None,
    )
    retrieval_query = retrieval_plan.as_search_text()

    memories = memory_service.search_context(
        query=retrieval_query,
        persona_core_id=agent.persona_core_id,
        agent_id=agent.id,
    )
    source_chunks = source_chunk_service.search(
        query=retrieval_query,
        subject_id=agent.subject_id,
    )

    return AgentRagPreviewResponse(
        agent_id=agent.id,
        query=normalized_query,
        retrieval_plan=retrieval_plan.model_dump(),
        memory_count=len(memories),
        source_chunk_count=len(source_chunks),
        memories=memories,
        source_chunks=source_chunks,
    )


@router.get("/{agent_id}/reflection-graph", response_model=ChatGraphHistoryResponse)
def get_agent_reflection_graph(
    agent_id: str,
    session_id: Optional[str] = None,
    db: Session = Depends(get_db),
) -> ChatGraphHistoryResponse:
    agent = db.get(Agent, agent_id)
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")

    active_session = resolve_active_session(agent_id, session_id, db)
    resolved_session_id = active_session.id if active_session is not None else None
    recent_messages = load_recent_messages(resolved_session_id, db)
    graph = build_reflection_graph()
    thread_id = build_reflection_thread_id(agent_id=agent.id, session_id=resolved_session_id)
    config = build_graph_config(thread_id=thread_id)
    history = list(graph.get_state_history(config))

    if not history:
        graph.invoke(
            {
                "agent_id": agent.id,
                "session_id": resolved_session_id,
                "recent_turns": [
                    {"role": message.role, "content": message.content}
                    for message in recent_messages
                ],
            },
            config=config,
        )

    current = graph.get_state(config)
    history = list(graph.get_state_history(config))

    return ChatGraphHistoryResponse(
        session_id=resolved_session_id or f"reflection:{agent.id}",
        thread_id=thread_id,
        current=build_graph_history_checkpoint_response(current),
        history=[build_graph_history_checkpoint_response(item) for item in history],
    )
