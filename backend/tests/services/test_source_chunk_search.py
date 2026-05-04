from backend.app.models import ImportJob, ImportSourceChunk, Subject, User
from backend.app.repositories.memory_repository import MemoryRepository
from backend.app.services.memory.source_chunk_search import SourceChunkSearchService
from backend.app.services.vector.source_chunk_index import LocalSourceChunkIndex


class CountingEmbeddingProvider:
    cache_key = "counting-source-chunk-test"

    def __init__(self) -> None:
        self.calls = 0

    def embed(self, text: str) -> list[float]:
        self.calls += 1
        if "海边" in text:
            return [1.0, 0.0]
        return [0.0, 1.0]


class StaticVectorIndex:
    def __init__(self, source_chunk_id: str) -> None:
        self.source_chunk_id = source_chunk_id
        self.upserted_ids: list[str] = []

    def upsert(self, *, source_chunk_id: str, **kwargs) -> list[float]:
        self.upserted_ids.append(source_chunk_id)
        return [0.0, 1.0]

    def search(self, *, query: str, subject_id: str, limit: int, query_vector: list[float] | None = None):
        return [{"source_chunk_id": self.source_chunk_id, "score": 3.0}]


class FailingQueryEmbeddingProvider(CountingEmbeddingProvider):
    cache_key = "failing-source-query-test"

    def embed(self, text: str) -> list[float]:
        if "海边" in text:
            raise RuntimeError("embedding service unavailable")
        return super().embed(text)


def test_source_chunk_search_reuses_persisted_chunk_embeddings(db_session) -> None:
    user = User(email="source-chunk-cache@example.com")
    db_session.add(user)
    db_session.flush()

    subject = Subject(user_id=user.id, name="她")
    db_session.add(subject)
    db_session.flush()

    job = ImportJob(user_id=user.id, subject_id=subject.id, source_type="chat")
    db_session.add(job)
    db_session.flush()

    chunk = ImportSourceChunk(
        import_job_id=job.id,
        user_id=user.id,
        subject_id=subject.id,
        chunk_index=0,
        content_hash="chunk-cache-hash",
        source_name="chat.txt",
        speaker="她",
        content_text="我最喜欢海边",
    )
    db_session.add(chunk)
    db_session.commit()

    first_provider = CountingEmbeddingProvider()
    first_service = SourceChunkSearchService(
        repo=MemoryRepository(db_session),
        embedding_provider=first_provider,
    )
    first_results = first_service.search(query="海边", subject_id=subject.id)
    assert first_results[0]["content_text"] == "我最喜欢海边"
    assert first_provider.calls == 2

    second_provider = CountingEmbeddingProvider()
    second_service = SourceChunkSearchService(
        repo=MemoryRepository(db_session),
        embedding_provider=second_provider,
    )
    second_results = second_service.search(query="海边", subject_id=subject.id)

    assert second_results[0]["content_text"] == "我最喜欢海边"
    assert second_provider.calls == 1


def test_source_chunk_search_uses_configured_default_limit(db_session) -> None:
    user = User(email="source-chunk-limit@example.com")
    db_session.add(user)
    db_session.flush()

    subject = Subject(user_id=user.id, name="她")
    db_session.add(subject)
    db_session.flush()

    job = ImportJob(user_id=user.id, subject_id=subject.id, source_type="chat")
    db_session.add(job)
    db_session.flush()

    for index, content in enumerate(["我最喜欢海边", "海边散步让我安心"]):
        db_session.add(
            ImportSourceChunk(
                import_job_id=job.id,
                user_id=user.id,
                subject_id=subject.id,
                chunk_index=index,
                content_hash=f"chunk-limit-hash-{index}",
                source_name="chat.txt",
                speaker="她",
                content_text=content,
            )
        )
    db_session.commit()

    service = SourceChunkSearchService(
        repo=MemoryRepository(db_session),
        embedding_provider=CountingEmbeddingProvider(),
        default_limit=1,
    )

    results = service.search(query="海边", subject_id=subject.id)

    assert len(results) == 1


def test_source_chunk_search_limits_embedding_work_to_candidates(db_session) -> None:
    user = User(email="source-chunk-candidate@example.com")
    db_session.add(user)
    db_session.flush()

    subject = Subject(user_id=user.id, name="她")
    db_session.add(subject)
    db_session.flush()

    job = ImportJob(user_id=user.id, subject_id=subject.id, source_type="chat")
    db_session.add(job)
    db_session.flush()

    for index in range(30):
        db_session.add(
            ImportSourceChunk(
                import_job_id=job.id,
                user_id=user.id,
                subject_id=subject.id,
                chunk_index=index,
                content_hash=f"chunk-candidate-hash-{index}",
                source_name="chat.txt",
                speaker="她",
                content_text=f"海边候选片段 {index}",
            )
        )
    db_session.commit()

    provider = CountingEmbeddingProvider()
    service = SourceChunkSearchService(
        repo=MemoryRepository(db_session),
        embedding_provider=provider,
        default_limit=2,
        scan_limit=30,
        candidate_multiplier=2,
    )

    results = service.search(query="海边", subject_id=subject.id)

    assert len(results) == 2
    assert provider.calls == 5


def test_source_chunk_search_merges_vector_hits_outside_text_candidates(db_session) -> None:
    user = User(email="source-chunk-vector@example.com")
    db_session.add(user)
    db_session.flush()

    subject = Subject(user_id=user.id, name="她")
    db_session.add(subject)
    db_session.flush()

    job = ImportJob(user_id=user.id, subject_id=subject.id, source_type="chat")
    db_session.add(job)
    db_session.flush()

    text_match = ImportSourceChunk(
        import_job_id=job.id,
        user_id=user.id,
        subject_id=subject.id,
        chunk_index=0,
        content_hash="chunk-vector-text-match",
        source_name="chat.txt",
        speaker="她",
        content_text="她提到海边的时候很安静",
    )
    semantic_match = ImportSourceChunk(
        import_job_id=job.id,
        user_id=user.id,
        subject_id=subject.id,
        chunk_index=1,
        content_hash="chunk-vector-semantic-match",
        source_name="chat.txt",
        speaker="她",
        content_text="她会在潮湿的风里慢慢说话",
    )
    db_session.add_all([text_match, semantic_match])
    db_session.commit()

    vector_index = StaticVectorIndex(source_chunk_id=semantic_match.id)
    service = SourceChunkSearchService(
        repo=MemoryRepository(db_session),
        embedding_provider=CountingEmbeddingProvider(),
        vector_index=vector_index,
        default_limit=2,
        scan_limit=1,
        candidate_multiplier=1,
    )

    results = service.search(query="海边", subject_id=subject.id)

    assert [item["id"] for item in results] == [semantic_match.id, text_match.id]
    assert vector_index.upserted_ids == [text_match.id]


def test_source_chunk_search_can_preindex_imported_chunks(db_session) -> None:
    user = User(email="source-chunk-preindex@example.com")
    db_session.add(user)
    db_session.flush()

    subject = Subject(user_id=user.id, name="她")
    db_session.add(subject)
    db_session.flush()

    job = ImportJob(user_id=user.id, subject_id=subject.id, source_type="chat")
    db_session.add(job)
    db_session.flush()

    chunk = ImportSourceChunk(
        import_job_id=job.id,
        user_id=user.id,
        subject_id=subject.id,
        chunk_index=0,
        content_hash="chunk-preindex-hash",
        source_name="chat.txt",
        speaker="她",
        content_text="我最喜欢海边",
    )
    db_session.add(chunk)
    db_session.commit()

    provider = CountingEmbeddingProvider()
    service = SourceChunkSearchService(
        repo=MemoryRepository(db_session),
        embedding_provider=provider,
        default_limit=1,
    )

    indexed = service.index_chunks([chunk])
    results = service.search(query="海边", subject_id=subject.id)

    assert indexed == 1
    assert results[0]["id"] == chunk.id
    assert provider.calls == 2


def test_source_chunk_search_falls_back_to_lexical_when_query_embedding_fails(db_session) -> None:
    user = User(email="source-chunk-lexical-fallback@example.com")
    db_session.add(user)
    db_session.flush()

    subject = Subject(user_id=user.id, name="她")
    db_session.add(subject)
    db_session.flush()

    job = ImportJob(user_id=user.id, subject_id=subject.id, source_type="chat")
    db_session.add(job)
    db_session.flush()
    chunk = ImportSourceChunk(
        import_job_id=job.id,
        user_id=user.id,
        subject_id=subject.id,
        chunk_index=0,
        content_hash="chunk-lexical-fallback-hash",
        source_name="chat.txt",
        speaker="她",
        content_text="她说海边让她安心",
    )
    db_session.add(chunk)
    db_session.commit()

    service = SourceChunkSearchService(
        repo=MemoryRepository(db_session),
        embedding_provider=FailingQueryEmbeddingProvider(),
        default_limit=1,
    )

    results = service.search(query="海边", subject_id=subject.id)

    assert results[0]["id"] == chunk.id


def test_local_source_chunk_index_returns_subject_scoped_hits() -> None:
    provider = CountingEmbeddingProvider()
    index = LocalSourceChunkIndex(embedding_provider=provider)
    index.upsert(
        source_chunk_id="chunk-1",
        subject_id="subject-1",
        content_text="我最喜欢海边",
        content_hash="hash-1",
    )
    index.upsert(
        source_chunk_id="chunk-2",
        subject_id="subject-2",
        content_text="我最喜欢海边",
        content_hash="hash-2",
    )

    results = index.search(query="海边", subject_id="subject-1", limit=5)

    assert [item["source_chunk_id"] for item in results] == ["chunk-1"]
