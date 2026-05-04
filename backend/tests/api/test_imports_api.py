from pathlib import Path

from sqlalchemy import select

from backend.app.models import ImportSourceChunk


def test_create_import_job_returns_job_payload(client, seeded_subject) -> None:
    payload = {"subject_id": seeded_subject.id, "source_type": "chat"}
    response = client.post("/api/imports", json=payload)

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "pending"
    assert body["subject_id"] == seeded_subject.id
    assert body["storage_type"] == "local_fs"


def test_upload_import_asset_saves_file(client, seeded_subject) -> None:
    create_response = client.post(
        "/api/imports",
        json={"subject_id": seeded_subject.id, "source_type": "chat"},
    )
    job_id = create_response.json()["id"]

    upload_response = client.post(
        f"/api/imports/{job_id}/upload",
        files={"file": ("chat.txt", b"hello from chat history", "text/plain")},
    )

    assert upload_response.status_code == 201
    body = upload_response.json()
    assert body["relative_path"].startswith(f"imports/{job_id}/")
    assert body["mime_type"] == "text/plain"
    assert body["size_bytes"] == len(b"hello from chat history")
    assert Path("storage", body["relative_path"]).exists()

    job_response = client.get(f"/api/imports/{job_id}")
    assert job_response.status_code == 200
    assert job_response.json()["status"] == "uploaded"


def test_list_import_jobs_returns_jobs_for_subject(client, seeded_subject) -> None:
    client.post(
        "/api/imports",
        json={"subject_id": seeded_subject.id, "source_type": "chat"},
    )

    response = client.get(f"/api/imports?subject_id={seeded_subject.id}")

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["subject_id"] == seeded_subject.id


def test_run_import_job_persists_memories_with_evidence(client, seeded_subject) -> None:
    create_response = client.post(
        "/api/imports",
        json={"subject_id": seeded_subject.id, "source_type": "chat"},
    )
    job_id = create_response.json()["id"]

    upload_response = client.post(
        f"/api/imports/{job_id}/upload",
        files={
            "file": (
                "chat.txt",
                "她: 我最喜欢海边\n我: 我记得你也会把旧照片收好\n她: 说慢一点也没关系",
                "text/plain",
            )
        },
    )
    assert upload_response.status_code == 201

    run_response = client.post(f"/api/imports/{job_id}/run")

    assert run_response.status_code == 200
    assert run_response.json()["status"] == "completed"

    memories_response = client.get("/api/memories")
    assert memories_response.status_code == 200
    memories = memories_response.json()
    assert len(memories) >= 3

    fact_memory = next((item for item in memories if item["memory_type"] == "fact"), None)
    assert fact_memory is not None
    assert fact_memory["summary"] == "她喜欢海边"
    assert any(item["summary"] == "她会把旧照片收好" for item in memories)

    history_response = client.get(f"/api/memories/{fact_memory['id']}/history")
    assert history_response.status_code == 200
    history_body = history_response.json()
    assert len(history_body["evidences"]) >= 1
    assert history_body["evidences"][0]["evidence_type"] == "import_file"
    assert "chat.txt" in history_body["evidences"][0]["label"]
    assert "我最喜欢海边" in history_body["evidences"][0]["excerpt"]


def test_run_import_job_persists_source_chunks(client, seeded_subject, session_factory) -> None:
    create_response = client.post(
        "/api/imports",
        json={"subject_id": seeded_subject.id, "source_type": "chat"},
    )
    job_id = create_response.json()["id"]

    upload_response = client.post(
        f"/api/imports/{job_id}/upload",
        files={
            "file": (
                "chat.txt",
                "她: 我最喜欢海边\n她: 我最喜欢海边\n我: 我记得你也会把旧照片收好",
                "text/plain",
            )
        },
    )
    assert upload_response.status_code == 201

    run_response = client.post(f"/api/imports/{job_id}/run")
    assert run_response.status_code == 200

    session = session_factory()
    try:
        chunks = list(
            session.scalars(
                select(ImportSourceChunk)
                .where(ImportSourceChunk.import_job_id == job_id)
                .order_by(ImportSourceChunk.chunk_index.asc())
            )
        )
    finally:
        session.close()

    assert len(chunks) == 2
    assert chunks[0].speaker == "她"
    assert chunks[0].content_text == "我最喜欢海边"
    assert chunks[1].speaker == "我"
    assert chunks[1].content_text == "我记得你也会把旧照片收好"

    insights_response = client.get(f"/api/imports/{job_id}/insights")
    assert insights_response.status_code == 200
    assert insights_response.json()["source_chunk_count"] == 2


def test_run_import_job_cannot_be_replayed_after_completion(client, seeded_subject) -> None:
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

    first_run = client.post(f"/api/imports/{job_id}/run")
    assert first_run.status_code == 200

    second_run = client.post(f"/api/imports/{job_id}/run")
    assert second_run.status_code == 409


def test_repeated_import_evidence_merges_into_existing_memory(client, seeded_subject) -> None:
    job_ids = []
    for filename, content in [
        ("chat-1.txt", "她: 我最喜欢海边"),
        ("chat-2.txt", "她: 我还是喜欢海边"),
    ]:
        create_response = client.post(
            "/api/imports",
            json={"subject_id": seeded_subject.id, "source_type": "chat"},
        )
        job_id = create_response.json()["id"]
        job_ids.append(job_id)

        upload_response = client.post(
            f"/api/imports/{job_id}/upload",
            files={"file": (filename, content, "text/plain")},
        )
        assert upload_response.status_code == 201

        run_response = client.post(f"/api/imports/{job_id}/run")
        assert run_response.status_code == 200

    memories_response = client.get("/api/memories?memory_type=fact&query=海边")
    assert memories_response.status_code == 200
    fact_memories = [
        item
        for item in memories_response.json()
        if item["summary"] == "她喜欢海边"
    ]
    assert len(fact_memories) == 1

    history_response = client.get(f"/api/memories/{fact_memories[0]['id']}/history")
    assert history_response.status_code == 200
    history = history_response.json()
    assert sorted(item["id"] for item in history["import_jobs"]) == sorted(job_ids)
    assert len(history["evidences"]) == 2


def test_get_import_job_insights_returns_memory_receipt(client, seeded_subject) -> None:
    create_response = client.post(
        "/api/imports",
        json={"subject_id": seeded_subject.id, "source_type": "chat"},
    )
    job_id = create_response.json()["id"]

    upload_response = client.post(
        f"/api/imports/{job_id}/upload",
        files={"file": ("chat.txt", "她: 我最喜欢海边\n她: 说慢一点也没关系", "text/plain")},
    )
    assert upload_response.status_code == 201

    run_response = client.post(f"/api/imports/{job_id}/run")
    assert run_response.status_code == 200

    insights_response = client.get(f"/api/imports/{job_id}/insights")

    assert insights_response.status_code == 200
    body = insights_response.json()
    assert body["job_id"] == job_id
    assert body["persona_core_name"] == "她 · 基座"
    assert body["memory_count"] >= 2
    assert body["evidence_count"] >= 2
    assert body["memory_type_counts"]["fact"] >= 1
    assert body["memory_type_counts"]["style_sample"] >= 1
    assert len(body["recent_memories"]) >= 2
    assert len(body["recent_evidences"]) >= 2
    assert body["recent_evidences"][0]["memory_type"] in {"fact", "style_sample"}
    assert body["recent_evidences"][0]["memory_id"]
    assert "说慢一点也没关系" in body["latest_excerpt"]


def test_get_import_job_graph_returns_trace_history(client, seeded_subject) -> None:
    create_response = client.post(
        "/api/imports",
        json={"subject_id": seeded_subject.id, "source_type": "chat"},
    )
    job_id = create_response.json()["id"]

    upload_response = client.post(
        f"/api/imports/{job_id}/upload",
        files={"file": ("chat.txt", "她: 我最喜欢海边\n她: 说慢一点也没关系", "text/plain")},
    )
    assert upload_response.status_code == 201

    run_response = client.post(f"/api/imports/{job_id}/run")
    assert run_response.status_code == 200

    graph_response = client.get(f"/api/imports/{job_id}/graph")
    assert graph_response.status_code == 200
    body = graph_response.json()
    assert body["session_id"] == job_id
    assert body["thread_id"].endswith(job_id)
    assert body["current"]["status"] == "completed"
    assert body["current"]["trace"]["stages"]["persist_results"]["memory_items"] >= 1
    assert body["current"]["trace"]["stages"]["persist_results"]["phase"] == "persistence"
    assert len(body["history"]) >= 1
