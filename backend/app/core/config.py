"""Application configuration for InsightEngine backend.

Uses pydantic-settings to load all values from environment variables and an
optional .env file.  Secrets are never hard-coded.

Environment variable → field name mapping is case-insensitive.  All variables
used here are listed in backend/.env.example with safe placeholder values.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
_ENV_FILES = (
    str(_BACKEND_DIR / ".env"),
    str(_BACKEND_DIR.parent / ".env"),
    ".env",
    "backend/.env",
)


class Settings(BaseSettings):
    """Settings are loaded from the environment and, in development, from a
    .env file placed next to the working directory.

    Required in production
    ─────────────────────
    DATABASE_URL   — PostgreSQL DSN; required before any database-backed route
                     is called.  The application starts without it (health
                     endpoint has no DB dependency) but will raise a clear
                     RuntimeError the first time a route tries to open a session.
    JWT_SECRET     — Required when authentication is implemented (Phase 1+).
    LLM_API_KEY    — Required when AI agent routes are implemented (Phase 4+).

    Optional / have safe defaults
    ─────────────────────────────
    APP_ENV, LOG_LEVEL, QDRANT_URL, QDRANT_API_KEY, REDIS_URL,
    BACKEND_CORS_ORIGINS
    """

    model_config = SettingsConfigDict(
        env_file=_ENV_FILES,
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",  # Silently ignore unknown env vars; do not raise.
    )

    # ── General ─────────────────────────────────────────────────────────
    app_env: str = "development"
    log_level: str = "INFO"

    # ── Database ─────────────────────────────────────────────────────────
    # Optional so the application starts cleanly without PostgreSQL during the
    # foundation phase.  The db/session module raises RuntimeError on first use
    # when this is None, rather than silently applying a placeholder credential.
    database_url: str | None = None

    # ── Qdrant (vector store) ───────────────────────────────────────────
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str | None = None
    qdrant_collection_name: str = "walmart_knowledge_base"
    automotive_qdrant_collection_name: str = "automotive_knowledge_base"

    # ── Embeddings ───────────────────────────────────────────────────────
    embedding_provider: str = "gemini"  # "gemini", "openai", or "mock" (tests only)
    gemini_api_key: str | None = None
    embedding_model: str = "gemini-embedding-2"
    embedding_dimension: int = 768
    embedding_batch_size: int = 20
    embedding_max_retries: int = 3
    embedding_retry_delay: float = 1.0

    # ── Redis (cache / queues — placeholder, not yet implemented) ────────
    redis_url: str = "redis://localhost:6379/0"

    # ── AI provider ──────────────────────────────────────────────────────
    llm_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"

    # ── Authentication ──────────────────────────────────────────────────
    # Must be supplied via environment (JWT_SECRET) with at least 32 characters.
    # No fallback secret is hardcoded; auth fails safely if not configured.
    jwt_secret: str | None = None
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 1440  # 24 hours
    cookie_name: str = "insightengine_access_token"
    cookie_secure: bool = False  # Set to True in production with HTTPS
    cookie_samesite: str = "lax"


    # ── CORS ─────────────────────────────────────────────────────────────
    # Comma-separated list of allowed origins.  The computed cors_origins
    # property is what main.py consumes; the raw string is what the env var
    # carries.
    backend_cors_origins: str = "http://localhost:3000"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def cors_origins(self) -> tuple[str, ...]:
        return tuple(
            o.strip() for o in self.backend_cors_origins.split(",") if o.strip()
        )


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance.

    lru_cache ensures settings are loaded once per process and remain
    consistent.  Call get_settings.cache_clear() in tests that need to
    override environment variables.
    """
    return Settings()


settings = get_settings()
