from sqlalchemy import select

from backend.app.models import ProfileSnapshot, RelationshipState


def parse_sse_events(raw: str) -> list[tuple[str, dict]]:
    events = []
    for block in raw.strip().split("\n\n"):
        if not block.strip():
            continue

        event_name = None
        event_data = None
        for line in block.splitlines():
            if line.startswith("event:"):
                event_name = line.split(":", 1)[1].strip()
            if line.startswith("data:"):
                event_data = line.split(":", 1)[1].strip()

        if event_name and event_data:
            import json

            events.append((event_name, json.loads(event_data)))

    return events


def test_chat_route_returns_session_and_reply(client, seeded_agent) -> None:
    response = client.post(
        f"/api/chat/{seeded_agent.id}/stream",
        json={"message": "今天有点想去海边"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = parse_sse_events(response.text)
    session_event = next(payload for event, payload in events if event == "session")
    done_event = next(payload for event, payload in events if event == "done")

    assert session_event["session_id"]
    assert done_event["session_id"] == session_event["session_id"]
    assert done_event["assistant_message"]


def test_chat_persists_runtime_state(client, seeded_agent, session_factory) -> None:
    response = client.post(
        f"/api/chat/{seeded_agent.id}/stream",
        json={"message": "谢谢你一直陪我"},
    )

    assert response.status_code == 200
    session_id = next(payload for event, payload in parse_sse_events(response.text) if event == "done")["session_id"]

    session = session_factory()
    try:
        relationship = session.scalars(
            select(RelationshipState).where(RelationshipState.agent_id == seeded_agent.id)
        ).one()
        snapshot = session.scalars(
            select(ProfileSnapshot).where(ProfileSnapshot.agent_id == seeded_agent.id)
        ).one()
    finally:
        session.close()

    assert relationship.session_id == session_id
    assert relationship.trust > 0
    assert snapshot.session_id == session_id
    assert snapshot.summary


def test_chat_session_routes_return_history(client, seeded_agent) -> None:
    create_response = client.post(
        f"/api/chat/{seeded_agent.id}/stream",
        json={"message": "你还记得海边吗"},
    )
    session_id = next(payload for event, payload in parse_sse_events(create_response.text) if event == "done")["session_id"]

    sessions_response = client.get(f"/api/chat/{seeded_agent.id}/sessions")
    assert sessions_response.status_code == 200
    sessions = sessions_response.json()
    assert len(sessions) == 1
    assert sessions[0]["id"] == session_id
    assert sessions[0]["message_count"] == 2
    assert sessions[0]["last_message_preview"]

    messages_response = client.get(f"/api/chat/sessions/{session_id}/messages")
    assert messages_response.status_code == 200
    messages = messages_response.json()
    assert [message["role"] for message in messages] == ["user", "assistant"]

    graph_response = client.get(f"/api/chat/sessions/{session_id}/graph")
    assert graph_response.status_code == 200
    graph_payload = graph_response.json()
    assert graph_payload["session_id"] == session_id
    assert graph_payload["thread_id"].endswith(session_id)
    assert graph_payload["current"]["values"]["session_id"] == session_id
    assert len(graph_payload["history"]) >= 1
    assert graph_payload["current"]["status"] == "completed"
    assert graph_payload["current"]["latest_node"] == "enqueue_reflection"
    assert graph_payload["current"]["trace"]["status"] == "completed"
    assert graph_payload["current"]["trace"]["stages"]["persist_session_turn"]["persisted_messages"] == 2
    assert any(
        warning["code"] == "empty_reflection_memories"
        for warning in graph_payload["current"]["trace"]["warnings"]
    )
    graph_meta = graph_payload["current"]["values"]["graph_meta"]
    assert graph_meta["latest_node"] == "enqueue_reflection"
    assert graph_meta["stages"]["persist_session_turn"]["persisted_messages"] == 2
    assert graph_meta["stages"]["enqueue_reflection"]["reflection_status"] == "completed"


def test_agent_context_returns_relationship_and_memory(client, seeded_agent) -> None:
    create_response = client.post(
        f"/api/chat/{seeded_agent.id}/stream",
        json={"message": "谢谢你一直陪我"},
    )
    session_id = next(payload for event, payload in parse_sse_events(create_response.text) if event == "done")["session_id"]

    context_response = client.get(f"/api/agents/{seeded_agent.id}/context?session_id={session_id}")

    assert context_response.status_code == 200
    body = context_response.json()
    assert body["session_id"] == session_id
    assert body["relationship_state"]["trust"] > 0
    assert body["profile_snapshot"]["summary"]
    assert body["profile_snapshot"]["memory_count"] >= 1
    assert any(item["memory_type"] == "reflection" for item in body["memory_items"])


def test_agent_reflection_graph_returns_trace_history(client, seeded_agent) -> None:
    create_response = client.post(
        f"/api/chat/{seeded_agent.id}/stream",
        json={"message": "谢谢你一直陪我"},
    )
    session_id = next(payload for event, payload in parse_sse_events(create_response.text) if event == "done")["session_id"]

    graph_response = client.get(f"/api/agents/{seeded_agent.id}/reflection-graph?session_id={session_id}")

    assert graph_response.status_code == 200
    body = graph_response.json()
    assert body["session_id"] == session_id
    assert body["thread_id"].endswith(session_id)
    assert body["current"]["status"] == "completed"
    assert body["current"]["trace"]["stages"]["store_reflection"]["summary_chars"] >= 1
    assert len(body["history"]) >= 1
