from backend.app.models import Agent, PersonaCore, Subject, User
from backend.app.repositories.memory_repository import MemoryRepository
from backend.app.services.memory.search import MemorySearchService
from backend.app.services.vector.qdrant_client import QdrantMemoryIndex


def test_memory_search_filters_by_agent_and_persona(db_session) -> None:
    user = User(email="memory@example.com")
    db_session.add(user)
    db_session.flush()

    subject = Subject(user_id=user.id, name="她")
    db_session.add(subject)
    db_session.flush()

    persona = PersonaCore(user_id=user.id, subject_id=subject.id, name="关于她-基座")
    db_session.add(persona)
    db_session.flush()

    agent = Agent(user_id=user.id, subject_id=subject.id, persona_core_id=persona.id, name="关于她-成长版")
    db_session.add(agent)
    db_session.commit()

    service = MemorySearchService(
        repo=MemoryRepository(db_session),
        vector_index=QdrantMemoryIndex(),
    )

    service.index(
        user_id=user.id,
        subject_id=subject.id,
        persona_core_id=persona.id,
        agent_id=None,
        memory_type="fact",
        summary="她喜欢海边",
        importance=0.6,
    )
    service.index(
        user_id=user.id,
        subject_id=subject.id,
        persona_core_id=persona.id,
        agent_id=agent.id,
        memory_type="reflection",
        summary="最近更愿意安慰用户",
        importance=0.9,
    )

    results = service.search(
        query="她最近怎么说话",
        persona_core_id=persona.id,
        agent_id=agent.id,
    )

    assert len(results) == 2
    assert results[0].summary == "最近更愿意安慰用户"
