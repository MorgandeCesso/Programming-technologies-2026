from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.ai import agent
from app.api.main import app
from app.db import seed, session as db_session
from app.db.models import Base


@pytest.fixture
def test_db(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "test.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    TestingSession = sessionmaker(bind=engine, expire_on_commit=False)
    Base.metadata.create_all(engine)
    with TestingSession() as session:
        seed.seed(session)
    monkeypatch.setattr(db_session, "engine", engine)
    monkeypatch.setattr(db_session, "SessionLocal", TestingSession)
    monkeypatch.setattr("app.ai.tools.SessionLocal", TestingSession)
    return TestingSession


@pytest.fixture
def client(test_db, monkeypatch):
    monkeypatch.setattr("app.api.main.init_db", lambda: False)
    monkeypatch.setattr("app.logic.indexing.ensure_index", lambda: None)
    with TestClient(app) as test_client:
        yield test_client
    agent.set_agent(None)
