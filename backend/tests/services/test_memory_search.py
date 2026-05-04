from backend.app.core.config import Settings
from backend.app.models import Agent, PersonaCore, Subject, User
from backend.app.repositories.memory_repository import MemoryRepository
from backend.app.services.memory.search import MemorySearchService
from backend.app.services.vector.qdrant_client import QdrantMemoryIndex, build_memory_index


class CountingEmbeddingProvider:
    cache_key = "counting-test-embedding"

    def __init__(self) -> None:
        self.calls = 0

    def embed(self, text: str) -> list[float]:
        self.calls += 1
        if "最近" in text or "安慰" in text:
            return [1.0, 0.0]
        return [0.0, 1.0]


def test_build_memory_index_keeps_local_fallback_without_qdrant_url() -> None:
    settings = Settings(vector_backend="qdrant", qdrant_url=None)

    index = build_memory_index(settings)

    assert isinstance(index, QdrantMemoryIndex)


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


def test_memory_index_merges_duplicate_summary_and_appends_evidence(db_session) -> None:
    user = User(email="dedupe@example.com")
    db_session.add(user)
    db_session.flush()

    subject = Subject(user_id=user.id, name="她")
    db_session.add(subject)
    db_session.flush()

    persona = PersonaCore(user_id=user.id, subject_id=subject.id, name="关于她-基座")
    db_session.add(persona)
    db_session.commit()

    repo = MemoryRepository(db_session)
    service = MemorySearchService(
        repo=repo,
        vector_index=QdrantMemoryIndex(),
    )

    first = service.index(
        user_id=user.id,
        subject_id=subject.id,
        persona_core_id=persona.id,
        agent_id=None,
        memory_type="fact",
        summary="她喜欢海边",
        importance=0.6,
        confidence=0.7,
        evidence_refs=[
            {
                "evidence_type": "import_file",
                "source_id": "job-1",
                "label": "chat-1.txt",
                "excerpt": "她: 我最喜欢海边",
            }
        ],
    )
    second = service.index(
        user_id=user.id,
        subject_id=subject.id,
        persona_core_id=persona.id,
        agent_id=None,
        memory_type="fact",
        summary="她喜欢海边",
        importance=0.9,
        confidence=0.8,
        evidence_refs=[
            {
                "evidence_type": "import_file",
                "source_id": "job-2",
                "label": "chat-2.txt",
                "excerpt": "她: 还是喜欢海边",
            }
        ],
    )

    memories = repo.list_catalog(persona_core_id=persona.id, memory_type="fact")
    evidences = repo.list_evidences(memory_id=first.id)
    revisions = repo.list_revisions(memory_id=first.id)

    assert second.id == first.id
    assert len(memories) == 1
    assert memories[0].importance == 0.9
    assert memories[0].confidence == 0.8
    assert [evidence.source_id for evidence in evidences] == ["job-1", "job-2"]
    assert len(revisions) == 1
    assert revisions[0].editor == "system_merge"


def test_memory_search_context_includes_evidence_snippets(db_session) -> None:
    user = User(email="rag-context@example.com")
    db_session.add(user)
    db_session.flush()

    subject = Subject(user_id=user.id, name="她")
    db_session.add(subject)
    db_session.flush()

    persona = PersonaCore(user_id=user.id, subject_id=subject.id, name="关于她-基座")
    db_session.add(persona)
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
        importance=0.8,
        evidence_refs=[
            {
                "evidence_type": "import_file",
                "source_id": "job-1",
                "label": "chat.txt · 她",
                "excerpt": "我最喜欢海边",
            }
        ],
    )

    context = service.search_context(
        query="海边",
        persona_core_id=persona.id,
        agent_id=None,
    )

    assert context[0]["summary"] == "她喜欢海边"
    assert context[0]["evidences"][0]["excerpt"] == "我最喜欢海边"


def test_memory_search_context_uses_configured_retrieval_limits(db_session) -> None:
    user = User(email="rag-limit@example.com")
    db_session.add(user)
    db_session.flush()

    subject = Subject(user_id=user.id, name="她")
    db_session.add(subject)
    db_session.flush()

    persona = PersonaCore(user_id=user.id, subject_id=subject.id, name="关于她-基座")
    db_session.add(persona)
    db_session.commit()

    service = MemorySearchService(
        repo=MemoryRepository(db_session),
        vector_index=QdrantMemoryIndex(),
        default_limit=1,
        evidence_limit_per_memory=1,
    )
    service.index(
        user_id=user.id,
        subject_id=subject.id,
        persona_core_id=persona.id,
        agent_id=None,
        memory_type="fact",
        summary="她喜欢海边",
        importance=0.8,
        evidence_refs=[
            {"evidence_type": "import_file", "label": "chat-1.txt", "excerpt": "第一次说喜欢海边"},
            {"evidence_type": "import_file", "label": "chat-2.txt", "excerpt": "第二次说喜欢海边"},
        ],
    )
    service.index(
        user_id=user.id,
        subject_id=subject.id,
        persona_core_id=persona.id,
        agent_id=None,
        memory_type="fact",
        summary="她喜欢旧照片",
        importance=0.7,
    )

    context = service.search_context(
        query="喜欢",
        persona_core_id=persona.id,
        agent_id=None,
    )

    assert len(context) == 1
    assert len(context[0]["evidences"]) == 1


def test_memory_search_reuses_persisted_embeddings_after_index_rebuild(db_session) -> None:
    user = User(email="embedding-cache@example.com")
    db_session.add(user)
    db_session.flush()

    subject = Subject(user_id=user.id, name="她")
    db_session.add(subject)
    db_session.flush()

    persona = PersonaCore(user_id=user.id, subject_id=subject.id, name="关于她-基座")
    db_session.add(persona)
    db_session.commit()

    first_provider = CountingEmbeddingProvider()
    repo = MemoryRepository(db_session)
    first_service = MemorySearchService(
        repo=repo,
        vector_index=QdrantMemoryIndex(embedding_provider=first_provider),
    )
    first_service.index(
        user_id=user.id,
        subject_id=subject.id,
        persona_core_id=persona.id,
        agent_id=None,
        memory_type="reflection",
        summary="最近更愿意安慰用户",
        importance=0.9,
    )
    assert first_provider.calls == 1

    second_provider = CountingEmbeddingProvider()
    second_service = MemorySearchService(
        repo=repo,
        vector_index=QdrantMemoryIndex(embedding_provider=second_provider),
    )
    results = second_service.search(
        query="最近怎么安慰我",
        persona_core_id=persona.id,
        agent_id=None,
    )

    assert results[0].summary == "最近更愿意安慰用户"
    assert second_provider.calls == 1
