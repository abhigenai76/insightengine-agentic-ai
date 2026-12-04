"""Global pytest configuration and isolated test database fixtures for InsightEngine.

Guarantees:
1. Every test runs against an isolated in-memory SQLite database.
2. The active development PostgreSQL database is never used as a test persistence target.
3. FastAPI's get_db dependency and session factory are overridden to route to the isolated test database.
4. Repeated test suite runs never accumulate or persist test users in PostgreSQL.
"""

from __future__ import annotations

from collections.abc import Generator
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.db.base import Base
# Import all models to ensure they are registered with Base metadata
import app.models  # noqa: F401
from app.db.session import get_db
from app.main import app


@pytest.fixture(scope="session")
def test_engine():
    """Create a session-scoped SQLite in-memory engine with static pool.
    
    StaticPool ensures all connections within a test share the exact same in-memory DB.
    """
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def db_session(test_engine) -> Generator[Session, None, None]:
    """Provide a pristine isolated database session for a single test.
    
    Clears data between tests so tests remain strictly independent.
    """
    connection = test_engine.connect()
    transaction = connection.begin()
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=connection)
    session = SessionLocal()

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture(autouse=True)
def isolate_database_for_all_tests(test_engine, monkeypatch) -> Generator[None, None, None]:
    """Autouse fixture isolating FastAPI and backend services from live PostgreSQL.
    
    Overrides get_db and patches session factory for every test.
    """
    connection = test_engine.connect()
    transaction = connection.begin()
    TestSessionFactory = sessionmaker(autocommit=False, autoflush=False, bind=connection)

    def override_get_db() -> Generator[Session, None, None]:
        db = TestSessionFactory()
        try:
            yield db
        finally:
            db.close()

    # Override FastAPI dependency
    app.dependency_overrides[get_db] = override_get_db

    # Patch session factory and engine functions in app.db.session so direct calls use test DB
    monkeypatch.setattr("app.db.session._require_engine", lambda: test_engine)
    monkeypatch.setattr("app.db.session._require_session_factory", lambda: TestSessionFactory)

    # Ensure JWT secret meets length requirement
    if not settings.jwt_secret or len(settings.jwt_secret) < 32:
        monkeypatch.setattr(settings, "jwt_secret", "test-secret-at-least-32-chars-long-for-testing-purposes-123456")

    # Enforce MockLLMAdapter for all tests: zero live Gemini calls permitted in pytest
    from app.agents.llm import MockLLMAdapter
    monkeypatch.setattr("app.agents.llm.get_llm_adapter", lambda allow_mock=False: MockLLMAdapter())

    yield

    app.dependency_overrides.pop(get_db, None)
    transaction.rollback()
    connection.close()


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    """Provide a FastAPI TestClient configured for the test suite."""
    with TestClient(app, base_url="http://testserver") as test_client:
        yield test_client
