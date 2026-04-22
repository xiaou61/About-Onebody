from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db.session import get_db
from backend.app.graphs.reflection.graph import build_reflection_graph
from backend.app.models import Agent, ChatMessage, ChatSession, PersonaCore, ProfileSnapshot, RelationshipState
from backend.app.repositories.memory_repository import MemoryRepository
from backend.app.schemas.agents import (
    AgentCloneRequest,
    AgentContextResponse,
    AgentCreateRequest,
    AgentResponse,
    ProfileSnapshotResponse,
    RelationshipStateResponse,
)
from backend.app.schemas.memory import MemoryHit


router = APIRouter(prefix="/api/agents", tags=["agents"])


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

    recent_messages = []
    if active_session is not None:
        recent_messages = list(
            db.scalars(
                select(ChatMessage)
                .where(ChatMessage.session_id == active_session.id)
                .order_by(ChatMessage.created_at.asc())
            )
        )[-8:]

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
            }
        )
        relationship_payload = reflection_result.get("relationship_state", {})
        profile_payload = reflection_result.get("profile_snapshot", {})

    memory_repo = MemoryRepository(db)
    memory_items = memory_repo.list_for_persona(
        persona_core_id=agent.persona_core_id,
        agent_id=agent.id,
    )
    sorted_memories = sorted(
        memory_items,
        key=lambda item: (item.importance, item.confidence),
        reverse=True,
    )[:6]

    return AgentContextResponse(
        agent_id=agent.id,
        persona_core_id=agent.persona_core_id,
        session_id=active_session.id if active_session else None,
        recent_turn_count=len(recent_messages),
        relationship_state=RelationshipStateResponse(**relationship_payload),
        profile_snapshot=ProfileSnapshotResponse(
            **{
                **profile_payload,
                "memory_count": profile_payload.get("memory_count", len(sorted_memories)),
            }
        ),
        memory_items=[MemoryHit.model_validate(item) for item in sorted_memories],
    )
