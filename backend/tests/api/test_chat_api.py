from sqlalchemy import select

from backend.app.models import ProfileSnapshot, RelationshipState


def test_chat_route_returns_session_and_reply(client, seeded_agent) -> None:
    response = client.post(
        f"/api/chat/{seeded_agent.id}/stream",
        json={"message": "今天有点想去海边"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["session_id"]
    assert body["assistant_message"]


def test_chat_persists_runtime_state(client, seeded_agent, session_factory) -> None:
    response = client.post(
        f"/api/chat/{seeded_agent.id}/stream",
        json={"message": "谢谢你一直陪我"},
    )

    assert response.status_code == 200
    session_id = response.json()["session_id"]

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
    session_id = create_response.json()["session_id"]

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


def test_agent_context_returns_relationship_and_memory(client, seeded_agent) -> None:
    create_response = client.post(
        f"/api/chat/{seeded_agent.id}/stream",
        json={"message": "谢谢你一直陪我"},
    )
    session_id = create_response.json()["session_id"]

    context_response = client.get(f"/api/agents/{seeded_agent.id}/context?session_id={session_id}")

    assert context_response.status_code == 200
    body = context_response.json()
    assert body["session_id"] == session_id
    assert body["relationship_state"]["trust"] > 0
    assert body["profile_snapshot"]["summary"]
    assert body["profile_snapshot"]["memory_count"] >= 1
    assert any(item["memory_type"] == "reflection" for item in body["memory_items"])
