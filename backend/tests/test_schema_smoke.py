from backend.app.models import Agent, PersonaCore, Subject, User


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
    db_session.commit()

    assert agent.persona_core_id == persona.id
