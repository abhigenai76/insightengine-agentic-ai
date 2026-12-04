import math
import pytest

from app.services.embeddings import (
    GeminiEmbeddingProvider,
    MockEmbeddingProvider,
    get_embedding_provider,
)


def test_mock_embedding_provider_properties() -> None:
    provider = MockEmbeddingProvider(dimension=768)
    assert provider.provider_name == "mock_test_only"
    assert provider.dimension == 768

    # Single text embedding
    vec = provider.embed_text("Walmart customer satisfaction in omnichannel retail")
    assert len(vec) == 768

    # Check unit norm (length == 1.0)
    norm = math.sqrt(sum(x * x for x in vec))
    assert abs(norm - 1.0) < 1e-4

    # Check determinism: identical text yields identical vector
    vec2 = provider.embed_text("Walmart customer satisfaction in omnichannel retail")
    assert vec == vec2

    # Different text yields different vector
    vec3 = provider.embed_text("Completely unrelated topic on aerospace engineering")
    assert vec != vec3


def test_gemini_provider_requires_api_key_when_empty() -> None:
    # Attempting to initialize Gemini provider without API key raises informative error
    with pytest.raises(ValueError, match="GEMINI_API_KEY is not configured"):
        GeminiEmbeddingProvider(api_key="")


def test_get_embedding_provider_guardrail() -> None:
    # By default, allow_mock is False; asking for mock in production mode raises ValueError
    with pytest.raises(ValueError, match="MockEmbeddingProvider cannot be used for production"):
        get_embedding_provider(provider_type="mock", allow_mock=False)

    # With allow_mock=True, test mock is allowed
    provider = get_embedding_provider(provider_type="mock", allow_mock=True)
    assert isinstance(provider, MockEmbeddingProvider)

    # Unknown provider raises ValueError
    with pytest.raises(ValueError, match="Unknown embedding provider"):
        get_embedding_provider(provider_type="invalid_provider")


def test_gemini_provider_defaults_to_gemini_embedding_2() -> None:
    provider = GeminiEmbeddingProvider(api_key="test-mock-key-for-init")
    assert provider.provider_name == "gemini"
    assert provider.model_name == "gemini-embedding-2"
    assert provider.dimension == 768


def test_gemini_provider_enforces_768_dimension_and_payload_format(monkeypatch: pytest.MonkeyPatch) -> None:
    captured_payloads = []

    class MockResponse:
        status_code = 200

        def json(self) -> dict:
            # Simulate Gemini returning exactly 768 dimensions
            return {"embedding": {"values": [0.1] * 768}}

    class MockClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def post(self, url: str, json: dict, headers: dict):
            captured_payloads.append((url, json, headers))
            return MockResponse()

    monkeypatch.setattr("httpx.Client", MockClient)

    provider = GeminiEmbeddingProvider(api_key="test-key")
    vec = provider.embed_text("Walmart supply chain resilience")

    assert len(vec) == 768
    assert len(captured_payloads) == 1
    url, payload, headers = captured_payloads[0]
    assert "gemini-embedding-2:embedContent" in url
    assert payload["outputDimensionality"] == 768
    assert payload["model"] == "models/gemini-embedding-2"
    assert payload["content"]["parts"][0]["text"] == "Walmart supply chain resilience"
    assert headers["x-goog-api-key"] == "test-key"


def test_gemini_provider_slices_surplus_dimension(monkeypatch: pytest.MonkeyPatch) -> None:
    class MockSurplusResponse:
        status_code = 200

        def json(self) -> dict:
            # Simulate API returning full 1536/3072 dimensions
            return {"embedding": {"values": [0.05] * 1536}}

    class MockClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def post(self, url: str, json: dict, headers: dict):
            return MockSurplusResponse()

    monkeypatch.setattr("httpx.Client", MockClient)

    provider = GeminiEmbeddingProvider(api_key="test-key", dimension=768)
    vec = provider.embed_text("Testing dimensionality slicing")
    assert len(vec) == 768


def test_gemini_provider_rejects_insufficient_dimension(monkeypatch: pytest.MonkeyPatch) -> None:
    class MockDeficientResponse:
        status_code = 200

        def json(self) -> dict:
            return {"embedding": {"values": [0.05] * 512}}

    class MockClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def post(self, url: str, json: dict, headers: dict):
            return MockDeficientResponse()

    monkeypatch.setattr("httpx.Client", MockClient)

    provider = GeminiEmbeddingProvider(api_key="test-key", dimension=768)
    with pytest.raises(RuntimeError, match="returned vector of dimension 512, expected 768"):
        provider.embed_text("Testing error on insufficient dimension")

