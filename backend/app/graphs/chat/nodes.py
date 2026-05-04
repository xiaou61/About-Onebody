from __future__ import annotations

from sqlalchemy.orm import Session
from langgraph.runtime import Runtime

from backend.app.graphs.chat.state import ChatRuntimeContext, ChatState
from backend.app.graphs.reflection.graph import build_reflection_graph
from backend.app.graphs.runtime import build_graph_config, build_reflection_thread_id
from backend.app.models import Agent, ChatMessage, ChatSession, PersonaCore, ProfileSnapshot, RelationshipState
from backend.app.repositories.memory_repository import MemoryRepository
from backend.app.services.adapters.fake_llm import FakeLLM
from backend.app.services.memory.search import MemorySearchService
from backend.app.services.memory.query_planner import RetrievalQueryPlanner
from backend.app.services.prompt_builder import PromptBuilder


prompt_builder = PromptBuilder()


def update_graph_meta(state: ChatState, **changes: object) -> dict[str, object]:
    return {
        **state.get("graph_meta", {}),
        **changes,
    }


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


def load_agent_runtime(state: ChatState, runtime: Runtime[ChatRuntimeContext]) -> ChatState:
    db: Session = runtime.context["db"]
    agent = db.get(Agent, state["agent_id"])
    if agent is None:
        raise ValueError("Agent not found")
    persona = db.get(PersonaCore, agent.persona_core_id)
    return {
        "runtime": {
            "agent": {
                "id": agent.id,
                "user_id": agent.user_id,
                "subject_id": agent.subject_id,
                "persona_core_id": agent.persona_core_id,
                "name": agent.name,
            },
            "persona": {
                "id": persona.id,
                "name": persona.name,
                "summary": persona.summary,
            }
            if persona is not None
            else None,
            "relationship_state": {"trust": 0.0, "intimacy": 0.0},
        },
        "graph_meta": {
            "status": "runtime_loaded",
            "stage_details": {
                "agent_id": agent.id,
                "persona_loaded": persona is not None,
            },
        },
    }


def retrieve_relevant_memory(state: ChatState, runtime: Runtime[ChatRuntimeContext]) -> ChatState:
    service: MemorySearchService = runtime.context["memory_service"]
    source_chunk_service = runtime.context.get("source_chunk_service")
    retrieval_query_planner = runtime.context.get("retrieval_query_planner")
    agent = state["runtime"]["agent"]
    persona = state["runtime"].get("persona") or {}
    if retrieval_query_planner is not None:
        retrieval_plan = retrieval_query_planner.plan(
            state["user_message"],
            persona_summary=persona.get("summary"),
        )
    else:
        retrieval_plan = RetrievalQueryPlanner().plan(state["user_message"])

    retrieval_query = retrieval_plan.as_search_text()
    hits = service.search_context(
        query=retrieval_query,
        persona_core_id=agent["persona_core_id"],
        agent_id=agent["id"],
    )
    source_chunks = []
    if source_chunk_service is not None:
        source_chunks = source_chunk_service.search(
            query=retrieval_query,
            subject_id=agent["subject_id"],
        )
    return {
        "retrieval_plan": retrieval_plan.model_dump(),
        "relevant_memories": hits,
        "source_chunks": source_chunks,
        "graph_meta": update_graph_meta(
            state,
            status="memory_retrieved",
            stage_details={
                "memory_hits": len(hits),
                "source_chunk_hits": len(source_chunks),
                "retrieval_plan_source": retrieval_plan.source,
                "retrieval_keywords": retrieval_plan.keywords,
            },
        ),
    }


def assemble_prompt_context(state: ChatState) -> ChatState:
    persona = state["runtime"]["persona"]
    context = prompt_builder.build(
        persona_name=persona["name"] if persona else "未知人格",
        persona_summary=persona.get("summary") if persona else None,
        retrieved_memories=state.get("relevant_memories", []),
        source_chunks=state.get("source_chunks", []),
    )
    return {
        "assembled_context": context,
        "graph_meta": update_graph_meta(
            state,
            status="context_assembled",
            stage_details={
                "memory_hits": len(state.get("relevant_memories", [])),
            },
        ),
    }


def generate_response(state: ChatState, runtime: Runtime[ChatRuntimeContext]) -> ChatState:
    llm = runtime.context.get("llm") or FakeLLM()
    assistant_message = llm.generate(
        system_prompt=state["assembled_context"]["system_prompt"],
        user_message=state["user_message"],
    )
    return {
        "assistant_message": assistant_message,
        "graph_meta": update_graph_meta(
            state,
            status="response_generated",
            stage_details={
                "assistant_chars": len(assistant_message),
            },
        ),
    }


def persist_session_turn(state: ChatState, runtime: Runtime[ChatRuntimeContext]) -> ChatState:
    db: Session = runtime.context["db"]
    runtime = state["runtime"]
    agent = runtime["agent"]

    session_id = state.get("session_id")
    session = db.get(ChatSession, session_id) if session_id else None
    created_session = session is None
    if session is None:
        session = ChatSession(
            id=session_id,
            agent_id=agent["id"],
            user_id=agent["user_id"],
            title=derive_session_title(state["user_message"]),
        )
        db.add(session)
        db.flush()

    user_record = ChatMessage(session_id=session.id, role="user", content=state["user_message"])
    assistant_record = ChatMessage(session_id=session.id, role="assistant", content=state["assistant_message"])
    db.add(user_record)
    db.add(assistant_record)
    db.commit()
    db.refresh(user_record)
    db.refresh(assistant_record)

    return {
        "session_id": session.id,
        "persisted_messages": [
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
        ],
        "graph_meta": update_graph_meta(
            state,
            status="persisted",
            stage_details={
                "persisted_messages": 2,
                "created_session": created_session,
            },
        ),
    }


def enqueue_reflection(state: ChatState, runtime: Runtime[ChatRuntimeContext]) -> ChatState:
    chat_runtime = state["runtime"]
    agent = chat_runtime["agent"]
    memory_service: MemorySearchService = runtime.context["memory_service"]
    db: Session = runtime.context["db"]
    reflection_graph = build_reflection_graph()
    reflection_state = reflection_graph.invoke(
        {
            "agent_id": state.get("agent_id"),
            "session_id": state.get("session_id"),
            "recent_turns": [
                {"role": item["role"], "content": item["content"]}
                for item in state.get("persisted_messages", [])
            ],
        },
        config=build_graph_config(
            thread_id=build_reflection_thread_id(
                agent_id=agent["id"],
                session_id=state.get("session_id"),
            )
        ),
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
            user_id=agent["user_id"],
            subject_id=agent["subject_id"],
            persona_core_id=agent["persona_core_id"],
            agent_id=agent["id"],
            memory_type=memory.get("memory_type", "reflection"),
            summary=memory.get("summary", ""),
            importance=0.72,
            confidence=0.66,
            evidence_refs=evidence_refs,
        )
        indexed_memories.append(hit.model_dump())

    memory_repo = MemoryRepository(db)
    total_memory_count = memory_repo.count_for_persona(
        persona_core_id=agent["persona_core_id"],
        agent_id=agent["id"],
    )
    profile_snapshot = dict(reflection_state.get("profile_snapshot", {}))
    profile_snapshot["memory_count"] = total_memory_count
    upsert_runtime_state(
        db=db,
        agent_id=agent["id"],
        session_id=state.get("session_id"),
        relationship_state=reflection_state.get("relationship_state", {}),
        profile_snapshot=profile_snapshot,
    )

    return {
        "reflection_result": {
            "relationship_state": reflection_state.get("relationship_state", {}),
            "profile_snapshot": profile_snapshot,
            "durable_memories": indexed_memories,
        },
        "graph_meta": update_graph_meta(
            state,
            reflection_enqueued=True,
            reflection_status=reflection_state.get("graph_meta", {}).get("status"),
            status="completed",
            stage_details={
                "reflection_status": reflection_state.get("graph_meta", {}).get("status"),
                "durable_memories": len(indexed_memories),
                "trust": reflection_state.get("relationship_state", {}).get("trust"),
                "intimacy": reflection_state.get("relationship_state", {}).get("intimacy"),
            },
        ),
    }
