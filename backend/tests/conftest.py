import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.db.base import Base
from backend.app.db.session import get_db
from backend.app.main import app
from backend.app.models import Agent, ImportJob, PersonaCore, ProfileSnapshot, RelationshipState, Subject, User  # noqa: F401


@pytest.fixture
def db_engine():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def session_factory(db_engine):
    return sessionmaker(bind=db_engine, autoflush=False, autocommit=False, future=True)


@pytest.fixture
def db_session(session_factory) -> Session:
    session = session_factory()

    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(session_factory):
    def override_get_db():
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    from fastapi.testclient import TestClient

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def seeded_subject(session_factory):
    session = session_factory()
    try:
        user = User(email="seeded@example.com")
        session.add(user)
        session.flush()

        subject = Subject(user_id=user.id, name="她")
        session.add(subject)
        session.commit()
        session.refresh(subject)
        return subject
    finally:
        session.close()


@pytest.fixture
def seeded_agent(session_factory):
    session = session_factory()
    try:
        user = User(email="agent-seeded@example.com")
        session.add(user)
        session.flush()

        subject = Subject(user_id=user.id, name="她")
        session.add(subject)
        session.flush()

        persona = PersonaCore(user_id=user.id, subject_id=subject.id, name="关于她-基座")
        session.add(persona)
        session.flush()

        agent = Agent(
            user_id=user.id,
            subject_id=subject.id,
            persona_core_id=persona.id,
            name="关于她-原貌版",
        )
        session.add(agent)
        session.commit()
        session.refresh(agent)
        return agent
    finally:
        session.close()
