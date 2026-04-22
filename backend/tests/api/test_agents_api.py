def test_clone_agent_keeps_same_persona_core(client, seeded_agent) -> None:
    response = client.post(
        f"/api/agents/{seeded_agent.id}/clone",
        json={"name": "关于她-陪伴版"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["persona_core_id"] == seeded_agent.persona_core_id
    assert body["name"] == "关于她-陪伴版"
