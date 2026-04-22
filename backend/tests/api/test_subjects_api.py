def test_list_subjects_returns_seeded_subject(client, seeded_subject) -> None:
    response = client.get("/api/subjects")

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["id"] == seeded_subject.id
    assert body[0]["name"] == "她"
