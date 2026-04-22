from backend.app.models import Agent, PersonaCore, ProfileSnapshot, RelationshipState, Subject, User


def test_create_user_subject_persona_and_agent(db_session) -> None:
    user = User(email="demo@example.com")
    db_session.add(user)
    db_session.flush()

    subject = Subject(user_id=user.id, name="她")
    db_session.add(subject)
    db_session.flush()

    persona = PersonaCore(user_id=user.id, subject_id=subject.id, name="关于她-基座")
    db_session.add(persona)
    db_session.flush()

    agent = Agent(
        user_id=user.id,
        subject_id=subject.id,
        persona_core_id=persona.id,
        name="关于她-原貌版",
    )
    db_session.add(agent)
    db_session.flush()

    relationship = RelationshipState(agent_id=agent.id, trust=0.2, intimacy=0.1)
    snapshot = ProfileSnapshot(agent_id=agent.id, summary="最近互动偏陪伴", memory_count=2)
    db_session.add(relationship)
    db_session.add(snapshot)
    db_session.commit()

    assert agent.persona_core_id == persona.id
    assert relationship.agent_id == agent.id
    assert snapshot.agent_id == agent.id
