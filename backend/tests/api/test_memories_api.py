from backend.app.repositories.memory_repository import MemoryRepository


def test_list_memories_supports_agent_type_and_query_filters(client, session_factory, seeded_agent) -> None:
    session = session_factory()
    try:
        repo = MemoryRepository(session)
        repo.create(
            user_id=seeded_agent.user_id,
            subject_id=seeded_agent.subject_id,
            persona_core_id=seeded_agent.persona_core_id,
            agent_id=None,
            memory_type="fact",
            summary="她喜欢海边",
            importance=0.7,
            confidence=0.9,
        )
        repo.create(
            user_id=seeded_agent.user_id,
            subject_id=seeded_agent.subject_id,
            persona_core_id=seeded_agent.persona_core_id,
            agent_id=seeded_agent.id,
            memory_type="reflection",
            summary="最近这版更愿意安慰用户，也会陪他说完情绪",
            importance=0.9,
            confidence=0.8,
        )
    finally:
        session.close()

    response = client.get(
        f"/api/memories?agent_id={seeded_agent.id}&memory_type=reflection&query=陪",
    )

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["memory_type"] == "reflection"
    assert "陪" in body[0]["summary"]


def test_get_memory_returns_single_record(client, session_factory, seeded_agent) -> None:
    session = session_factory()
    try:
        repo = MemoryRepository(session)
        memory = repo.create(
            user_id=seeded_agent.user_id,
            subject_id=seeded_agent.subject_id,
            persona_core_id=seeded_agent.persona_core_id,
            agent_id=seeded_agent.id,
            memory_type="fact",
            summary="她会把重要的旧照片单独收起来。",
            importance=0.64,
            confidence=0.72,
        )
        memory_id = memory.id
    finally:
        session.close()

    response = client.get(f"/api/memories/{memory_id}")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == memory_id
    assert body["summary"] == "她会把重要的旧照片单独收起来。"
    assert body["status"] == "active"


def test_patch_memory_updates_summary_scores_and_status(client, session_factory, seeded_agent) -> None:
    session = session_factory()
    try:
        repo = MemoryRepository(session)
        memory = repo.create(
            user_id=seeded_agent.user_id,
            subject_id=seeded_agent.subject_id,
            persona_core_id=seeded_agent.persona_core_id,
            agent_id=None,
            memory_type="reflection",
            summary="最近这版更容易把海边话题直接判成高优先。",
            importance=0.58,
            confidence=0.67,
        )
        memory_id = memory.id
    finally:
        session.close()

    response = client.patch(
        f"/api/memories/{memory_id}",
        json={
            "summary": "修正后：只有在明确提到旧照片或海边场景时，才提升优先级。",
            "importance": 0.81,
            "confidence": 0.88,
            "status": "corrected",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == memory_id
    assert body["summary"] == "修正后：只有在明确提到旧照片或海边场景时，才提升优先级。"
    assert body["importance"] == 0.81
    assert body["confidence"] == 0.88
    assert body["status"] == "corrected"

    history_response = client.get(f"/api/memories/{memory_id}/history")

    assert history_response.status_code == 200
    history_body = history_response.json()
    assert history_body["memory_id"] == memory_id
    assert "共享基座" in history_body["origin_summary"]
    assert len(history_body["revisions"]) == 1
    assert history_body["revisions"][0]["before_summary"] == "最近这版更容易把海边话题直接判成高优先。"
    assert history_body["revisions"][0]["after_status"] == "corrected"
    assert history_body["evidences"] == []


def test_memory_history_returns_chat_evidence_for_reflection_memory(client, seeded_agent) -> None:
    chat_response = client.post(
        f"/api/chat/{seeded_agent.id}/stream",
        json={"message": "谢谢你一直陪我"},
    )
    assert chat_response.status_code == 200

    list_response = client.get(f"/api/memories?agent_id={seeded_agent.id}&memory_type=reflection")
    assert list_response.status_code == 200
    memories = list_response.json()
    assert len(memories) >= 1
    memory_id = memories[0]["id"]

    history_response = client.get(f"/api/memories/{memory_id}/history")

    assert history_response.status_code == 200
    history_body = history_response.json()
    assert len(history_body["evidences"]) == 2
    assert history_body["evidences"][0]["evidence_type"] == "chat_message"
    assert history_body["evidences"][0]["label"] == "用户消息"
    assert "谢谢你一直陪我" in history_body["evidences"][0]["excerpt"]
    assert history_body["import_jobs"] == []


def test_memory_history_returns_import_job_links_for_imported_memory(client, seeded_subject) -> None:
    create_response = client.post(
        "/api/imports",
        json={"subject_id": seeded_subject.id, "source_type": "chat"},
    )
    job_id = create_response.json()["id"]

    upload_response = client.post(
        f"/api/imports/{job_id}/upload",
        files={"file": ("chat.txt", "她: 我最喜欢海边", "text/plain")},
    )
    assert upload_response.status_code == 201

    run_response = client.post(f"/api/imports/{job_id}/run")
    assert run_response.status_code == 200

    memories_response = client.get("/api/memories?memory_type=fact")
    assert memories_response.status_code == 200
    memories = memories_response.json()
    assert len(memories) >= 1

    history_response = client.get(f"/api/memories/{memories[0]['id']}/history")

    assert history_response.status_code == 200
    history_body = history_response.json()
    assert len(history_body["import_jobs"]) == 1
    assert history_body["import_jobs"][0]["id"] == job_id
    assert history_body["import_jobs"][0]["source_type"] == "chat"
    assert history_body["import_jobs"][0]["original_filename"] == "chat.txt"
