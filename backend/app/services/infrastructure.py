from dataclasses import dataclass

from app.core.config import settings


@dataclass(frozen=True)
class QdrantConfiguration:
    """Configuration placeholder only; no Qdrant client or indexing exists yet."""

    url: str
    api_key_configured: bool


@dataclass(frozen=True)
class RedisConfiguration:
    """Configuration placeholder only; no Redis connection or caching exists yet."""

    url: str


def get_qdrant_configuration() -> QdrantConfiguration:
    return QdrantConfiguration(url=settings.qdrant_url, api_key_configured=bool(settings.qdrant_api_key))


def get_redis_configuration() -> RedisConfiguration:
    return RedisConfiguration(url=settings.redis_url)
