"""Configurable embedding provider service for InsightEngine.

Supports:
- GeminiEmbeddingProvider: Genuine semantic embeddings via Google Gemini gemini-embedding-2.
- OpenAIEmbeddingProvider: Configurable alternative provider for future multi-provider support.
- MockEmbeddingProvider: TEST/OFFLINE ONLY mock for fast, isolated test execution without API keys.
"""

from __future__ import annotations

import abc
import hashlib
import math
from typing import List, Optional

import httpx

from app.core.config import settings
from app.core.logging import logger


class BaseEmbeddingProvider(abc.ABC):
    """Abstract interface for text embedding providers."""

    @property
    @abc.abstractmethod
    def provider_name(self) -> str:
        """Name of the embedding provider."""
        ...

    @property
    @abc.abstractmethod
    def model_name(self) -> str:
        """Name of the specific embedding model."""
        ...

    @property
    @abc.abstractmethod
    def dimension(self) -> int:
        """Dimension of the generated vector embeddings."""
        ...

    @abc.abstractmethod
    def embed_text(self, text: str) -> List[float]:
        """Generate a single vector embedding for the input text."""
        ...

    @abc.abstractmethod
    def embed_batch(self, texts: List[str], batch_size: Optional[int] = None) -> List[List[float]]:
        """Generate vector embeddings for a batch of input texts."""
        ...


class GeminiEmbeddingProvider(BaseEmbeddingProvider):
    """Genuine semantic embedding provider powered by Google Gemini API (gemini-embedding-2)."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        dimension: Optional[int] = None,
        timeout_seconds: float = 30.0,
        batch_size: Optional[int] = None,
        max_retries: Optional[int] = None,
        retry_delay: Optional[float] = None,
    ):
        if api_key is not None:
            self._api_key = api_key
        else:
            self._api_key = settings.gemini_api_key

        if not self._api_key or not self._api_key.strip():
            raise ValueError(
                "GEMINI_API_KEY is not configured. "
                "Set the GEMINI_API_KEY environment variable or add it to backend/.env "
                "(see .env.example) to use Gemini semantic embeddings."
            )
        self._model_name = model_name or settings.embedding_model or "gemini-embedding-2"

        # Guardrail against using generative models for embedding
        disallowed_generative_keywords = ["gemini-1.5", "gemini-1.0", "gemini-2.0", "gemini-pro", "gemini-flash"]
        model_lower = self._model_name.lower()
        if any(kw in model_lower for kw in disallowed_generative_keywords) and "embedding" not in model_lower:
            raise ValueError(
                f"Generative model '{self._model_name}' cannot be used for embedding. "
                "Configure a dedicated embedding model such as 'gemini-embedding-2' or 'text-embedding-004'."
            )

        self._dimension = dimension or settings.embedding_dimension or 768
        self._timeout = timeout_seconds
        self._batch_size = batch_size or settings.embedding_batch_size or 20
        self._max_retries = max_retries if max_retries is not None else settings.embedding_max_retries
        self._retry_delay = retry_delay if retry_delay is not None else settings.embedding_retry_delay
        self._base_url = "https://generativelanguage.googleapis.com/v1beta"

    @property
    def provider_name(self) -> str:
        return "gemini"

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def dimension(self) -> int:
        return self._dimension

    @property
    def batch_size(self) -> int:
        return self._batch_size

    def _sanitize_error(self, message: str) -> str:
        """Strip any accidental key exposure from error details."""
        if self._api_key and self._api_key in message:
            message = message.replace(self._api_key, "[REDACTED]")
        # Extra safeguard: redact any generic google API key patterns (AIzaSy...)
        import re
        message = re.sub(r"AIzaSy[A-Za-z0-9_-]{10,}", "[REDACTED]", message)
        return message

    def _is_transient_status(self, status_code: int) -> bool:
        """Transient HTTP status codes eligible for retry."""
        return status_code in (429, 500, 502, 503, 504)

    def _post_with_retry(
        self,
        client: httpx.Client,
        endpoint: str,
        payload: dict,
        headers: dict,
    ) -> dict:
        """Post JSON payload to endpoint with exponential backoff for transient failures."""
        attempts = 0
        while True:
            try:
                response = client.post(endpoint, json=payload, headers=headers)
                if response.status_code == 200:
                    return response.json()

                err_detail = self._sanitize_error(response.text)

                # Transient errors (429, 5xx): retry with exponential backoff
                if self._is_transient_status(response.status_code) and attempts < self._max_retries:
                    attempts += 1
                    sleep_time = self._retry_delay * (2 ** (attempts - 1))
                    logger.warning(
                        "Transient error from Gemini API (status %d). Retrying in %.2fs (attempt %d/%d)...",
                        response.status_code,
                        sleep_time,
                        attempts,
                        self._max_retries,
                    )
                    import time
                    time.sleep(sleep_time)
                    continue

                # Non-transient errors (401, 403, 400, 404) or retries exhausted: fail immediately
                raise RuntimeError(
                    f"Gemini API returned status {response.status_code}: {err_detail}"
                )
            except httpx.RequestError as exc:
                safe_err = self._sanitize_error(str(exc))
                if attempts < self._max_retries:
                    attempts += 1
                    sleep_time = self._retry_delay * (2 ** (attempts - 1))
                    logger.warning(
                        "Network error communicating with Gemini API: %s. Retrying in %.2fs (attempt %d/%d)...",
                        safe_err,
                        sleep_time,
                        attempts,
                        self._max_retries,
                    )
                    import time
                    time.sleep(sleep_time)
                    continue
                raise RuntimeError(f"Network error communicating with Gemini API: {safe_err}") from None

    def embed_text(self, text: str) -> List[float]:
        """Embed a single text string using Gemini REST API with x-goog-api-key header."""
        if not text or not text.strip():
            # Return zero vector for blank strings
            return [0.0] * self._dimension

        endpoint = f"{self._base_url}/models/{self._model_name}:embedContent"
        payload = {
            "model": f"models/{self._model_name}",
            "content": {"parts": [{"text": text}]},
        }
        if self._dimension:
            payload["outputDimensionality"] = self._dimension

        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self._api_key,
        }

        with httpx.Client(timeout=self._timeout) as client:
            data = self._post_with_retry(client, endpoint, payload, headers)
            values = data.get("embedding", {}).get("values", [])
            if not values:
                raise RuntimeError("Gemini API response did not contain embedding values")
            if len(values) != self._dimension:
                if len(values) > self._dimension:
                    values = values[: self._dimension]
                else:
                    raise RuntimeError(
                        f"Gemini API returned vector of dimension {len(values)}, expected {self._dimension}"
                    )
            return values

    def embed_batch(self, texts: List[str], batch_size: Optional[int] = None) -> List[List[float]]:
        """Embed a list of text strings in batches using Gemini REST API with x-goog-api-key header."""
        if not texts:
            return []

        effective_batch_size = batch_size or self._batch_size
        endpoint = f"{self._base_url}/models/{self._model_name}:batchEmbedContents"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self._api_key,
        }

        all_embeddings: List[List[float]] = []

        with httpx.Client(timeout=self._timeout) as client:
            for i in range(0, len(texts), effective_batch_size):
                batch = texts[i : i + effective_batch_size]
                requests = [
                    {
                        "model": f"models/{self._model_name}",
                        "content": {"parts": [{"text": t if t.strip() else " "}]},
                        **({"outputDimensionality": self._dimension} if self._dimension else {}),
                    }
                    for t in batch
                ]
                data = self._post_with_retry(client, endpoint, {"requests": requests}, headers)
                embeddings = data.get("embeddings", [])
                for item in embeddings:
                    vals = item.get("values", [])
                    if not vals:
                        raise RuntimeError("Gemini batch API response item did not contain embedding values")
                    if len(vals) != self._dimension:
                        if len(vals) > self._dimension:
                            vals = vals[: self._dimension]
                        else:
                            raise RuntimeError(
                                f"Gemini batch API returned vector of dimension {len(vals)}, expected {self._dimension}"
                            )
                    all_embeddings.append(vals)

        return all_embeddings


class OpenAIEmbeddingProvider(BaseEmbeddingProvider):
    """Configurable OpenAI embedding provider for future multi-provider support."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: str = "text-embedding-3-small",
        dimension: int = 1536,
    ):
        self._api_key = api_key or settings.llm_api_key
        if not self._api_key:
            raise ValueError("LLM_API_KEY is not configured for OpenAI embeddings.")
        self._model_name = model_name
        self._dimension = dimension

    @property
    def provider_name(self) -> str:
        return "openai"

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def dimension(self) -> int:
        return self._dimension

    def embed_text(self, text: str) -> List[float]:
        # Implementation via OpenAI API endpoint
        raise NotImplementedError("OpenAI provider configured for future multi-provider support.")

    def embed_batch(self, texts: List[str], batch_size: Optional[int] = None) -> List[List[float]]:
        raise NotImplementedError("OpenAI provider configured for future multi-provider support.")


class MockEmbeddingProvider(BaseEmbeddingProvider):
    """TEST-ONLY Mock embedding provider.

    Generates deterministic, unit-normalized vector representations from text hashes.
    MUST NEVER be used for production knowledge base retrieval or presented as genuine semantic embeddings.
    Strictly intended for unit tests and offline testing where no API key or network is present.
    """

    def __init__(self, dimension: int = 768, model_name: str = "mock-deterministic-v1"):
        self._dimension = dimension
        self._model_name = model_name

    @property
    def provider_name(self) -> str:
        return "mock_test_only"

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def dimension(self) -> int:
        return self._dimension

    def embed_text(self, text: str) -> List[float]:
        """Generate a deterministic pseudo-vector for testing."""
        vec = []
        for i in range(self._dimension):
            seed = f"{text}:{i}:{self._model_name}"
            h = int(hashlib.md5(seed.encode("utf-8")).hexdigest()[:8], 16)
            # Map into [-1.0, 1.0]
            val = (h / 0xFFFFFFFF) * 2.0 - 1.0
            vec.append(val)

        # Normalize to unit length
        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 0:
            vec = [v / norm for v in vec]
        return vec

    def embed_batch(self, texts: List[str], batch_size: Optional[int] = None) -> List[List[float]]:
        return [self.embed_text(t) for t in texts]


def get_embedding_provider(
    provider_type: Optional[str] = None,
    allow_mock: bool = False,
) -> BaseEmbeddingProvider:
    """Resolve the active embedding provider.

    Parameters
    ----------
    provider_type : Optional[str]
        Explicit provider name ('gemini', 'openai', 'mock'). Defaults to settings.embedding_provider.
    allow_mock : bool
        Must be explicitly set to True in unit tests to allow MockEmbeddingProvider.
        Production code defaults to False and will raise ValueError if 'mock' is requested.
    """
    prov = (provider_type or settings.embedding_provider).lower().strip()

    if prov == "gemini":
        return GeminiEmbeddingProvider()

    if prov == "openai":
        return OpenAIEmbeddingProvider()

    if prov in ("mock", "mock_test_only", "test"):
        if not allow_mock:
            raise ValueError(
                "MockEmbeddingProvider cannot be used for production knowledge base ingestion. "
                "Configure a genuine provider such as EMBEDDING_PROVIDER=gemini with GEMINI_API_KEY."
            )
        return MockEmbeddingProvider(dimension=settings.embedding_dimension)

    raise ValueError(
        f"Unknown embedding provider: '{prov}'. Valid options are 'gemini', 'openai', or 'mock' (tests only)."
    )
