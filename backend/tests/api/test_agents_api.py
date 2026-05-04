from backend.app.models import ImportJob, ImportSourceChunk
from backend.app.repositories.memory_repository import MemoryRepository


def test_clone_agent_keeps_same_persona_core(client, seeded_agent) -> None:
    response = client.post(
        f"/api/agents/{seeded_agent.id}/clone",
        json={"name": "关于她-陪伴版"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["persona_core_id"] == seeded_agent.persona_core_id
    assert body["name"] == "关于她-陪伴版"


def test_rag_preview_returns_memory_evidence_and_source_chunks(
    client,
    session_factory,
    seeded_agent,
) -> None:
    session = session_factory()
    try:
        repo = MemoryRepository(session)
        repo.create(
            user_id=seeded_agent.user_id,
            subject_id=seeded_agent.subject_id,
            persona_core_id=seeded_agent.persona_core_id,
            agent_id=seeded_agent.id,
            memory_type="fact",
            summary="她喜欢海边，也会把重要的旧照片单独收起来。",
            importance=0.9,
            confidence=0.8,
            evidence_refs=[
                {
                    "evidence_type": "import_chunk",
                    "label": "聊天记录",
                    "excerpt": "她：我最喜欢海边，那里让我觉得很安静。",
                }
            ],
        )

        import_job = ImportJob(
            user_id=seeded_agent.user_id,
            subject_id=seeded_agent.subject_id,
            source_type="chat",
        )
        session.add(import_job)
        session.flush()
        session.add(
            ImportSourceChunk(
                import_job_id=import_job.id,
                user_id=seeded_agent.user_id,
                subject_id=seeded_agent.subject_id,
                chunk_index=0,
                content_hash="rag-preview-source-chunk-hash",
                source_name="chat.txt",
                speaker="她",
                content_text="她说最想回到海边散步。",
                raw_timestamp="2026-04-20 10:00",
            )
        )
        session.commit()
    finally:
        session.close()

    response = client.get(
        f"/api/agents/{seeded_agent.id}/rag-preview",
        params={"query": "海边"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["agent_id"] == seeded_agent.id
    assert body["query"] == "海边"
    assert body["retrieval_plan"]["semantic_query"] == "海边"
    assert body["retrieval_plan"]["source"] == "local"
    assert "海边" in body["retrieval_plan"]["keywords"]
    assert body["memory_count"] >= 1
    assert body["source_chunk_count"] >= 1
    assert "海边" in body["memories"][0]["summary"]
    assert body["memories"][0]["evidences"][0]["label"] == "聊天记录"
    assert "最喜欢海边" in body["memories"][0]["evidences"][0]["excerpt"]
    assert "海边散步" in body["source_chunks"][0]["content_text"]


def test_rag_preview_rejects_blank_query(client, seeded_agent) -> None:
    response = client.get(
        f"/api/agents/{seeded_agent.id}/rag-preview",
        params={"query": "   "},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Query must not be empty"
