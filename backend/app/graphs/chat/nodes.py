from __future__ import annotations

from sqlalchemy.orm import Session

from backend.app.graphs.chat.state import ChatState
from backend.app.graphs.reflection.graph import build_reflection_graph
from backend.app.models import Agent, ChatMessage, ChatSession, PersonaCore, ProfileSnapshot, RelationshipState
from backend.app.repositories.memory_repository import MemoryRepository
from backend.app.services.adapters.fake_llm import FakeLLM
from backend.app.services.memory.search import MemorySearchService
from backend.app.services.prompt_builder import PromptBuilder


prompt_builder = PromptBuilder()


def upsert_runtime_state(
    *,
    db: Session,
    agent_id: str,
    session_id: str | None,
    relationship_state: dict,
    profile_snapshot: dict,
) -> None:
    stored_relationship = db.query(RelationshipState).filter(RelationshipState.agent_id == agent_id).one_or_none()
    if stored_relationship is None:
        stored_relationship = RelationshipState(agent_id=agent_id)

    stored_relationship.session_id = session_id
    stored_relationship.trust = float(relationship_state.get("trust", 0.0))
    stored_relationship.intimacy = float(relationship_state.get("intimacy", 0.0))
    db.add(stored_relationship)

    stored_snapshot = db.query(ProfileSnapshot).filter(ProfileSnapshot.agent_id == agent_id).one_or_none()
    if stored_snapshot is None:
        stored_snapshot = ProfileSnapshot(agent_id=agent_id)

    stored_snapshot.session_id = session_id
    stored_snapshot.summary = str(profile_snapshot.get("summary", "最近对话较少"))
    stored_snapshot.memory_count = int(profile_snapshot.get("memory_count", 0))
    db.add(stored_snapshot)
    db.commit()


def derive_session_title(user_message: str) -> str:
    compact = " ".join(user_message.strip().split())
    if not compact:
        return "新对话"
    if len(compact) <= 18:
        return compact
    return "{}...".format(compact[:18])


def load_agent_runtime(state: ChatState) -> ChatState:
    db: Session = state["db"]
    agent = db.get(Agent, state["agent_id"])
    if agent is None:
        raise ValueError("Agent not found")
    persona = db.get(PersonaCore, agent.persona_core_id)
    state["runtime"] = {
        "agent": agent,
        "persona": persona,
        "relationship_state": {"trust": 0.0, "intimacy": 0.0},
    }
    state["graph_meta"] = {"status": "runtime_loaded"}
    return state


def retrieve_relevant_memory(state: ChatState) -> ChatState:
    service: MemorySearchService = state["memory_service"]
    agent = state["runtime"]["agent"]
    hits = service.search(
        query=state["user_message"],
        persona_core_id=agent.persona_core_id,
        agent_id=agent.id,
    )
    state["relevant_memories"] = [hit.model_dump() for hit in hits]
    state["graph_meta"]["status"] = "memory_retrieved"
    return state


def assemble_prompt_context(state: ChatState) -> ChatState:
    persona = state["runtime"]["persona"]
    context = prompt_builder.build(
        persona_name=persona.name if persona else "未知人格",
        persona_summary=persona.summary if persona else None,
        retrieved_memories=state.get("relevant_memories", []),
    )
    state["assembled_context"] = context
    state["graph_meta"]["status"] = "context_assembled"
    return state


def generate_response(state: ChatState) -> ChatState:
    llm = state.get("llm") or FakeLLM()
    state["assistant_message"] = llm.generate(
        system_prompt=state["assembled_context"]["system_prompt"],
        user_message=state["user_message"],
    )
    state["graph_meta"]["status"] = "response_generated"
    return state


def persist_session_turn(state: ChatState) -> ChatState:
    db: Session = state["db"]
    runtime = state["runtime"]
    agent = runtime["agent"]

    session_id = state.get("session_id")
    session = db.get(ChatSession, session_id) if session_id else None
    if session is None:
        session = ChatSession(
            agent_id=agent.id,
            user_id=agent.user_id,
            title=derive_session_title(state["user_message"]),
        )
        db.add(session)
        db.flush()
        state["session_id"] = session.id

    user_record = ChatMessage(session_id=session.id, role="user", content=state["user_message"])
    assistant_record = ChatMessage(session_id=session.id, role="assistant", content=state["assistant_message"])
    db.add(user_record)
    db.add(assistant_record)
    db.commit()
    db.refresh(user_record)
    db.refresh(assistant_record)

    state["persisted_messages"] = [
        {
            "id": user_record.id,
            "session_id": session.id,
            "role": user_record.role,
            "content": user_record.content,
            "created_at": user_record.created_at,
        },
        {
            "id": assistant_record.id,
            "session_id": session.id,
            "role": assistant_record.role,
            "content": assistant_record.content,
            "created_at": assistant_record.created_at,
        },
    ]
    state["graph_meta"]["status"] = "persisted"
    return state


def enqueue_reflection(state: ChatState) -> ChatState:
    runtime = state["runtime"]
    agent = runtime["agent"]
    memory_service: MemorySearchService = state["memory_service"]
    db: Session = state["db"]
    reflection_graph = build_reflection_graph()
    reflection_state = reflection_graph.invoke(
        {
            "agent_id": state.get("agent_id"),
            "session_id": state.get("session_id"),
            "recent_turns": [
                {"role": item["role"], "content": item["content"]}
                for item in state.get("persisted_messages", [])
            ],
        }
    )

    indexed_memories = []
    evidence_refs = [
        {
            "evidence_type": "chat_message",
            "source_id": item["id"],
            "label": "用户消息" if item["role"] == "user" else "分身回复",
            "excerpt": item["content"],
            "created_at": item.get("created_at"),
        }
        for item in state.get("persisted_messages", [])
    ]
    for memory in reflection_state.get("durable_memories", []):
        hit = memory_service.index(
            user_id=agent.user_id,
            subject_id=agent.subject_id,
            persona_core_id=agent.persona_core_id,
            agent_id=agent.id,
            memory_type=memory.get("memory_type", "reflection"),
            summary=memory.get("summary", ""),
            importance=0.72,
            confidence=0.66,
            evidence_refs=evidence_refs,
        )
        indexed_memories.append(hit.model_dump())

    memory_repo = MemoryRepository(db)
    total_memory_count = len(
        memory_repo.list_for_persona(persona_core_id=agent.persona_core_id, agent_id=agent.id)
    )
    profile_snapshot = dict(reflection_state.get("profile_snapshot", {}))
    profile_snapshot["memory_count"] = total_memory_count
    upsert_runtime_state(
        db=db,
        agent_id=agent.id,
        session_id=state.get("session_id"),
        relationship_state=reflection_state.get("relationship_state", {}),
        profile_snapshot=profile_snapshot,
    )

    state["reflection_result"] = {
        "relationship_state": reflection_state.get("relationship_state", {}),
        "profile_snapshot": profile_snapshot,
        "durable_memories": indexed_memories,
    }
    state["graph_meta"]["reflection_enqueued"] = True
    state["graph_meta"]["reflection_status"] = reflection_state.get("graph_meta", {}).get("status")
    state["graph_meta"]["status"] = "completed"
    return state
