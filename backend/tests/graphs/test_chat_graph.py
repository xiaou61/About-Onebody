from backend.app.graphs.chat.graph import build_chat_graph
from backend.app.models import Agent, PersonaCore, Subject, User
from backend.app.repositories.memory_repository import MemoryRepository
from backend.app.services.adapters.fake_llm import FakeLLM
from backend.app.services.memory.search import MemorySearchService
from backend.app.services.vector.qdrant_client import QdrantMemoryIndex


def test_chat_graph_assembles_memory_and_persists_turn(db_session) -> None:
    user = User(email="chat@example.com")
    db_session.add(user)
    db_session.flush()

    subject = Subject(user_id=user.id, name="她")
    db_session.add(subject)
    db_session.flush()

    persona = PersonaCore(
        user_id=user.id,
        subject_id=subject.id,
        name="关于她-基座",
        summary="喜欢海边，语气温柔",
    )
    db_session.add(persona)
    db_session.flush()

    agent = Agent(user_id=user.id, subject_id=subject.id, persona_core_id=persona.id, name="关于她-原貌版")
    db_session.add(agent)
    db_session.commit()

    memory_service = MemorySearchService(
        repo=MemoryRepository(db_session),
        vector_index=QdrantMemoryIndex(),
    )
    memory_service.index(
        user_id=user.id,
        subject_id=subject.id,
        persona_core_id=persona.id,
        agent_id=None,
        memory_type="fact",
        summary="她喜欢海边",
        importance=0.8,
    )

    graph = build_chat_graph()
    result = graph.invoke(
        {
            "agent_id": agent.id,
            "session_id": None,
            "user_message": "你还记得我吗？我今天又想去海边。",
            "db": db_session,
            "memory_service": memory_service,
            "llm": FakeLLM(),
        }
    )

    assert result["assistant_message"]
    assert result["persisted_messages"][-1]["role"] == "assistant"
    reflection_memories = MemoryRepository(db_session).list_for_persona(
        persona_core_id=persona.id,
        agent_id=agent.id,
    )
    assert any(item.memory_type == "reflection" for item in reflection_memories) is False
    assert result["graph_meta"]["status"] == "completed"
