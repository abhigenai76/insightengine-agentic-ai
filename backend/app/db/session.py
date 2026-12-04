"""Database session management for InsightEngine backend.

The SQLAlchemy engine and session factory are created lazily on first use so
that the application can start (and the health endpoint can respond) without a
configured DATABASE_URL.  A clear RuntimeError is raised the first time any
database-dependent code attempts to open a session or check connectivity.

Nothing in this module opens a physical connection at import time.
"""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

# Module-level singletons; populated on first use via _require_engine().
_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def _require_engine() -> Engine:
    """Return the shared Engine, creating it on first call.

    Raises
    ------
    RuntimeError
        When DATABASE_URL has not been configured.  The error message is
        intentionally actionable so the developer knows exactly what to set.
    """
    global _engine
    if _engine is None:
        url = settings.database_url
        if not url:
            raise RuntimeError(
                "DATABASE_URL is not configured.  "
                "Add it to backend/.env (see .env.example) before using "
                "database-dependent features.  "
                "The health endpoint (/api/health) does not require it."
            )
        _engine = create_engine(url, pool_pre_ping=True)
    return _engine


def _require_session_factory() -> sessionmaker[Session]:
    """Return the shared session factory, creating it on first call."""
    global _session_factory
    if _session_factory is None:
        _session_factory = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=_require_engine(),
        )
    return _session_factory


def get_db() -> Generator[Session, None, None]:
    """Yield a request-scoped database session for future API routes.

    Usage (FastAPI dependency injection)::

        @router.get("/example")
        def example(db: Session = Depends(get_db)):
            ...
    """
    db = _require_session_factory()()
    try:
        yield db
    finally:
        db.close()


def check_database_connection() -> bool:
    """Verify database connectivity; intended for health-check or admin routes.

    Returns True on success; propagates any SQLAlchemy or connection error
    to the caller so it can be handled appropriately.
    """
    with _require_engine().connect() as connection:
        connection.execute(text("SELECT 1"))
    return True
