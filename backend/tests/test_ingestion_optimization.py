"""Unit and integration tests for Phase 2 ingestion optimization.

Proves:
1. Duplicate chunks within a document are not re-embedded (intra-doc deduplication).
2. Already indexed chunks in PostgreSQL/Qdrant are skipped without calling Gemini.
3. Interrupted ingestion can resume without re-embedding completed chunks.
4. Retrieval does not regenerate document embeddings (embeds query once, reads docs from Qdrant).
5. Gemini batch embedding is used and respects configurable EMBEDDING_BATCH_SIZE.
6. Secrets (GEMINI_API_KEY) are redacted and never logged or exposed in exceptions.
7. Transient API errors (429, 503) are retried with backoff, while authentication errors (401, 403) fail immediately.
8. Generative models (e.g. gemini-1.5-pro) are strictly disallowed for embedding.
"""

from __future__ import annotations

from pathlib import Path
from typing import List
from unittest.mock import MagicMock, call, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.db.base import Base
from app.ingestion.pipeline import DocumentIngestionPipeline
from app.ingestion.processors.documents import DocumentProcessor, ExtractedDocument, ExtractedPage, ProcessedChunk, compute_content_hash
from app.ingestion.registry import CatalogSourceEntry, SourceRegistry
from app.models.infrastructure import DocumentChunk, IngestionRun, Source, SourceDocument
from app.services.embeddings import GeminiEmbeddingProvider, MockEmbeddingProvider
from app.services.retrieval import KnowledgeBaseRetrievalService
from app.services.vector_store import VectorStoreService


@pytest.fixture
def in_memory_db() -> Session:
    """Create a temporary SQLite in-memory database with tables initialized."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session_cls = sessionmaker(bind=engine)
    session = session_cls()
    yield session
    session.close()


@pytest.fixture
def mock_source_registry(tmp_path: Path) -> SourceRegistry:
    """Create a mock SourceRegistry with a registered test source."""
    registry = MagicMock(spec=SourceRegistry)
    test_entry = CatalogSourceEntry(
        source_id="TEST-SRC-001",
        source_name="Walmart SEC Filing Test",
        source_type="SEC_FILING",
        company="Walmart Inc.",
        dataset_or_document="Annual 10-K",
        source_url="https://stock.walmart.com/test",
        publisher="U.S. Securities and Exchange Commission",
        publication_date="2024-03-20",
        accessed_date="2024-03-21",
        license_or_usage_notes="Public domain SEC report",
        provenance_class="REAL_PUBLIC_DATA",
        description="Test source for optimization",
        intended_agents="Finance, Market",
        status="APPROVED",
    )
    registry.get_source.return_value = test_entry
    return registry


from datetime import datetime, timezone

# ─────────────────────────────────────────────────────────────────────────────
# 1. Duplicate chunks within a document are not re-embedded
# ─────────────────────────────────────────────────────────────────────────────
def test_duplicate_chunks_are_not_reembedded(tmp_path: Path, in_memory_db: Session) -> None:
    """If a document contains duplicate chunk texts, Gemini is called only once for that distinct text."""
    # Create test text file with repeated large blocks so multiple chunks are formed
    block = ("Walmart Omnichannel Strategy Overview with detailed supply chain capabilities and market expansions. " * 10) + "\n\n"
    p = tmp_path / "test_doc.txt"
    p.write_text(
        block * 4,  # Repeated text blocks
        encoding="utf-8",
    )

    call_counts = {"embed_batch": 0, "texts_received": 0}

    class SpyMockEmbeddingProvider(MockEmbeddingProvider):
        def embed_batch(self, texts: List[str], batch_size: int = 20) -> List[List[float]]:
            call_counts["embed_batch"] += 1
            call_counts["texts_received"] += len(texts)
            return super().embed_batch(texts)

    spy_provider = SpyMockEmbeddingProvider(dimension=768)
    vector_store = VectorStoreService(in_memory=True, embedding_provider=spy_provider)

    pipeline = DocumentIngestionPipeline(
        embedding_provider=spy_provider,
        vector_store=vector_store,
        batch_size=10,
    )

    now = datetime.now(timezone.utc)
    mock_extracted = ExtractedDocument(
        document_id="DOC-TEST-DUP-01",
        source_id="TEST-DUP-01",
        title="Omnichannel Strategy",
        file_format="TXT",
        page_count=3,
        pages=[
            ExtractedPage(page_number=1, text="Walmart Omnichannel Strategy Overview."),
            ExtractedPage(page_number=2, text="Walmart Omnichannel Strategy Overview."),
            ExtractedPage(page_number=3, text="Walmart Omnichannel Strategy Overview."),
        ],
        provenance_class="REAL_PUBLIC_DATA",
        domain="company",
    )

    with patch.object(pipeline.registry, "get_source") as mock_get_source, \
         patch.object(pipeline.registry, "stage_raw_file") as mock_stage, \
         patch.object(DocumentProcessor, "extract_from_text", return_value=mock_extracted):

        mock_get_source.return_value = CatalogSourceEntry(
            source_id="TEST-DUP-01",
            source_name="Test Source",
            source_type="TEST",
            company="Walmart Inc.",
            dataset_or_document="Doc",
            source_url="http://test",
            publisher="TestPub",
            publication_date="2024-01-01",
            accessed_date="2024-01-01",
            license_or_usage_notes="Test",
            provenance_class="REAL_PUBLIC_DATA",
            description="Test",
            intended_agents="CEO",
            status="APPROVED",
        )
        mock_stage.return_value = MagicMock(
            raw_file_path=p,
            raw_file_sha256="abc123sha",
            staged_at=now,
        )

        metrics = pipeline.ingest_document(
            source_id="TEST-DUP-01",
            file_path=p,
            domain="company",
            document_title="Omnichannel Strategy",
            session=in_memory_db,
        )

    # Chunks were generated, but all have identical text
    assert metrics.total_chunks > 1
    # Only 1 unique text was sent to the embedding provider!
    assert metrics.chunks_sent_to_gemini == 1
    assert metrics.duplicate_chunks_in_doc == (metrics.total_chunks - 1)
    assert call_counts["texts_received"] == 1


# ─────────────────────────────────────────────────────────────────────────────
# 2. Already indexed chunks in PostgreSQL are skipped
# ─────────────────────────────────────────────────────────────────────────────
def test_already_indexed_chunks_are_skipped(tmp_path: Path, in_memory_db: Session) -> None:
    """If a chunk with the same content_hash has already been indexed, subsequent ingestion skips the API call."""
    p = tmp_path / "test_doc2.txt"
    p.write_text("Walmart operates more than 10,500 stores and clubs globally.", encoding="utf-8")

    call_counter = {"calls": 0}

    class SpyMockEmbeddingProvider(MockEmbeddingProvider):
        def embed_batch(self, texts: List[str], batch_size: int = 20) -> List[List[float]]:
            call_counter["calls"] += len(texts)
            return super().embed_batch(texts)

    spy_provider = SpyMockEmbeddingProvider(dimension=768)
    vector_store = VectorStoreService(in_memory=True, embedding_provider=spy_provider)

    pipeline = DocumentIngestionPipeline(
        embedding_provider=spy_provider,
        vector_store=vector_store,
    )

    with patch.object(pipeline.registry, "get_source") as mock_get_source, \
         patch.object(pipeline.registry, "stage_raw_file") as mock_stage:

        mock_get_source.return_value = CatalogSourceEntry(
            source_id="TEST-SKIP-01",
            source_name="Test Source",
            source_type="TEST",
            company="Walmart Inc.",
            dataset_or_document="Doc",
            source_url="http://test",
            publisher="TestPub",
            publication_date="2024-01-01",
            accessed_date="2024-01-01",
            license_or_usage_notes="Test",
            provenance_class="REAL_PUBLIC_DATA",
            description="Test",
            intended_agents="CEO",
            status="APPROVED",
        )
        now = datetime.now(timezone.utc)
        mock_stage.return_value = MagicMock(
            raw_file_path=p,
            raw_file_sha256="hash123",
            staged_at=now,
        )

        # First ingestion: should call embedding provider once
        metrics1 = pipeline.ingest_document(
            source_id="TEST-SKIP-01",
            file_path=p,
            domain="company",
            document_title="Stores Count",
            session=in_memory_db,
        )
        assert metrics1.chunks_sent_to_gemini == 1
        assert call_counter["calls"] == 1

        # Second ingestion of the same document: all chunks already exist in DB -> 0 API calls!
        metrics2 = pipeline.ingest_document(
            source_id="TEST-SKIP-01",
            file_path=p,
            domain="company",
            document_title="Stores Count",
            session=in_memory_db,
        )
        assert metrics2.chunks_already_indexed == metrics1.total_chunks
        assert metrics2.chunks_sent_to_gemini == 0
        # Call counter must NOT have increased!
        assert call_counter["calls"] == 1


# ─────────────────────────────────────────────────────────────────────────────
# 3. Interrupted ingestion can resume without re-embedding completed chunks
# ─────────────────────────────────────────────────────────────────────────────
def test_interrupted_ingestion_can_resume(tmp_path: Path, in_memory_db: Session) -> None:
    """Resuming an interrupted ingestion run only embeds the unembedded chunks."""
    # Create text that produces multiple distinct chunks (paragraphs > 500 chars)
    paragraphs = [
        f"Detailed financial performance discussion for section {i}: "
        + ("Walmart recorded substantial e-commerce gross merchandise volume growth across multiple channels and geographies. " * 5)
        for i in range(4)
    ]
    doc_text = "\n\n".join(paragraphs)

    p = tmp_path / "resumable_doc.txt"
    p.write_text(doc_text, encoding="utf-8")

    embedded_texts: List[str] = []

    class TrackingProvider(MockEmbeddingProvider):
        def embed_batch(self, texts: List[str], batch_size: int = 20) -> List[List[float]]:
            embedded_texts.extend(texts)
            return super().embed_batch(texts)

    provider = TrackingProvider(dimension=768)
    vector_store = VectorStoreService(in_memory=True, embedding_provider=provider)

    pipeline = DocumentIngestionPipeline(
        embedding_provider=provider,
        vector_store=vector_store,
        batch_size=2,  # 2 chunks per batch
    )

    doc_id = "DOC-TEST-RESUME"
    extracted_doc = DocumentProcessor.extract_from_text(
        file_path=p,
        document_id=doc_id,
        source_id="TEST-RESUME",
        title="Resume Test",
        provenance_class="REAL_PUBLIC_DATA",
        domain="finance",
    )
    all_chunks = DocumentProcessor.chunk_document(extracted_doc)
    assert len(all_chunks) >= 3

    # Simulate an interrupted run: only the first batch of chunks was persisted to PostgreSQL
    # Create parent records
    source = Source(
        source_id="TEST-RESUME",
        source_name="Resume Test Source",
        source_type="TEST",
        company="Walmart",
        source_url="http://test",
        publisher="SEC",
        provenance_class="REAL_PUBLIC_DATA",
        status="INGESTED",
    )
    in_memory_db.add(source)
    sdoc = SourceDocument(
        document_id=doc_id,
        source_id="TEST-RESUME",
        title="Resume Test",
        document_type="DOCUMENT",
        file_format="TXT",
        raw_file_path=str(p),
        raw_file_sha256="sha-resume",
        provenance_class="REAL_PUBLIC_DATA",
        domain="finance",
    )
    in_memory_db.add(sdoc)

    # Persist first chunk only
    first_chunk = all_chunks[0]
    in_memory_db.add(
        DocumentChunk(
            chunk_id=first_chunk.chunk_id,
            document_id=first_chunk.document_id,
            source_id=first_chunk.source_id,
            chunk_index=first_chunk.chunk_index,
            page_number=first_chunk.page_number,
            text_content=first_chunk.text_content,
            token_count=first_chunk.token_count,
            vector_id=first_chunk.chunk_id,
            content_hash=first_chunk.content_hash,
            provenance_class=first_chunk.provenance_class,
            domain=first_chunk.domain,
        )
    )
    in_memory_db.commit()

    now = datetime.now(timezone.utc)
    # Now run ingestion pipeline: it must detect chunk 0 is already persisted and only embed chunks 1..N
    with patch.object(pipeline.registry, "get_source") as mock_get_source, \
         patch.object(pipeline.registry, "stage_raw_file") as mock_stage:

        mock_get_source.return_value = CatalogSourceEntry(
            source_id="TEST-RESUME",
            source_name="Test Source",
            source_type="TEST",
            company="Walmart Inc.",
            dataset_or_document="Doc",
            source_url="http://test",
            publisher="TestPub",
            publication_date="2024-01-01",
            accessed_date="2024-01-01",
            license_or_usage_notes="Test",
            provenance_class="REAL_PUBLIC_DATA",
            description="Test",
            intended_agents="Finance",
            status="APPROVED",
        )
        mock_stage.return_value = MagicMock(
            raw_file_path=p,
            raw_file_sha256="sha-resume",
            staged_at=now,
        )

        metrics = pipeline.ingest_document(
            source_id="TEST-RESUME",
            file_path=p,
            domain="finance",
            document_title="Resume Test",
            session=in_memory_db,
        )

    assert metrics.is_resumed_run is True
    assert metrics.chunks_already_indexed == 1
    # The first chunk text was NOT sent to embed_batch!
    assert first_chunk.text_content not in embedded_texts
    assert metrics.chunks_sent_to_gemini == (metrics.total_chunks - 1)


# ─────────────────────────────────────────────────────────────────────────────
# 4. Retrieval does not regenerate document embeddings
# ─────────────────────────────────────────────────────────────────────────────
def test_retrieval_does_not_regenerate_document_embeddings() -> None:
    """Retrieval embeds only the single query string; stored documents are retrieved directly from Qdrant."""
    embed_text_calls: List[str] = []
    embed_batch_calls: List[List[str]] = []

    class SpyMockProvider(MockEmbeddingProvider):
        def embed_text(self, text: str) -> List[float]:
            embed_text_calls.append(text)
            return super().embed_text(text)

        def embed_batch(self, texts: List[str], batch_size: int = 20) -> List[List[float]]:
            embed_batch_calls.append(texts)
            return super().embed_batch(texts)

    provider = SpyMockProvider(dimension=768)
    vector_store = VectorStoreService(in_memory=True, embedding_provider=provider)

    # Index sample documents into Qdrant in advance
    chunk = ProcessedChunk(
        chunk_id="chk-sample-01",
        document_id="doc-sample",
        source_id="WMT-SEC",
        chunk_index=0,
        page_number=1,
        text_content="Walmart total consolidated revenue was 648 billion dollars in fiscal 2024.",
        token_count=12,
        provenance_class="REAL_PUBLIC_DATA",
        domain="finance",
        content_hash="hash01",
    )
    vec = provider.embed_text(chunk.text_content)
    vector_store.index_chunks(chunks=[chunk], embeddings=[vec])

    # Reset call trackers
    embed_text_calls.clear()
    embed_batch_calls.clear()

    # Perform retrieval
    retrieval_service = KnowledgeBaseRetrievalService(
        vector_store=vector_store,
        embedding_provider=provider,
    )
    evidence = retrieval_service.retrieve_for_finance("What was Walmart's fiscal 2024 revenue?", limit=5)

    assert len(evidence) > 0
    assert "648 billion" in evidence[0].text
    # Exactly ONE call to embed_text for the query string!
    assert len(embed_text_calls) == 1
    assert embed_text_calls[0] == "What was Walmart's fiscal 2024 revenue?"
    # ZERO batch calls and zero document re-embeddings!
    assert len(embed_batch_calls) == 0


# ─────────────────────────────────────────────────────────────────────────────
# 5. Gemini batch embedding is used and configurable
# ─────────────────────────────────────────────────────────────────────────────
def test_gemini_batch_embedding_is_configurable(monkeypatch: pytest.MonkeyPatch) -> None:
    """embed_batch partitions requests matching the configured batch_size."""
    batch_sizes_sent: List[int] = []

    class MockBatchClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def post(self, url: str, json: dict, headers: dict):
            requests = json.get("requests", [])
            batch_sizes_sent.append(len(requests))
            # Return matching dummy vectors
            return MagicMock(
                status_code=200,
                json=lambda: {"embeddings": [{"values": [0.01] * 768} for _ in requests]},
            )

    monkeypatch.setattr("httpx.Client", MockBatchClient)

    # Instantiate provider with batch_size = 3
    provider = GeminiEmbeddingProvider(
        api_key="mock-api-key",
        batch_size=3,
        dimension=768,
    )
    assert provider.batch_size == 3

    texts = [f"Text chunk {i}" for i in range(8)]
    results = provider.embed_batch(texts)

    assert len(results) == 8
    # 8 items partitioned into batches of 3: [3, 3, 2]
    assert batch_sizes_sent == [3, 3, 2]


# ─────────────────────────────────────────────────────────────────────────────
# 6. Secrets are not logged or exposed in exceptions
# ─────────────────────────────────────────────────────────────────────────────
def test_secrets_are_not_exposed_in_exceptions(monkeypatch: pytest.MonkeyPatch) -> None:
    """When the Gemini API returns an error or fails, the API key is never exposed."""
    secret_key = "AIzaSySecretApiKeyToMask1234567890"

    class MockFailingClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def post(self, url: str, json: dict, headers: dict):
            return MagicMock(
                status_code=400,
                text=f"Error processing request with key {secret_key}: invalid input",
            )

    monkeypatch.setattr("httpx.Client", MockFailingClient)

    provider = GeminiEmbeddingProvider(
        api_key=secret_key,
        dimension=768,
        max_retries=0,
    )

    with pytest.raises(RuntimeError) as exc_info:
        provider.embed_text("Test query")

    error_message = str(exc_info.value)
    # The actual secret key must NOT appear in the exception message
    assert secret_key not in error_message
    # It must be masked
    assert "[REDACTED]" in error_message


# ─────────────────────────────────────────────────────────────────────────────
# 7. Transient vs authentication errors (retry vs fail-fast)
# ─────────────────────────────────────────────────────────────────────────────
def test_authentication_errors_fail_fast_without_retry(monkeypatch: pytest.MonkeyPatch) -> None:
    """HTTP 401/403 errors are non-transient and must NOT be retried."""
    request_attempts = {"count": 0}

    class MockAuthFailClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def post(self, url: str, json: dict, headers: dict):
            request_attempts["count"] += 1
            return MagicMock(
                status_code=401,
                text="API key not valid. Please pass a valid API key.",
            )

    monkeypatch.setattr("httpx.Client", MockAuthFailClient)

    provider = GeminiEmbeddingProvider(
        api_key="invalid-key",
        dimension=768,
        max_retries=5,  # even with 5 max retries configured
    )

    with pytest.raises(RuntimeError, match="status 401"):
        provider.embed_text("Test auth failure")

    # Must have failed immediately after 1 request attempt!
    assert request_attempts["count"] == 1


def test_transient_rate_limit_retries_with_backoff(monkeypatch: pytest.MonkeyPatch) -> None:
    """HTTP 429 rate limit errors are transient and must be retried."""
    attempts = {"count": 0}

    class MockTransientClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def post(self, url: str, json: dict, headers: dict):
            attempts["count"] += 1
            if attempts["count"] < 3:
                return MagicMock(
                    status_code=429,
                    text="Resource has been exhausted (rate limit exceeded).",
                )
            # Succeeds on 3rd attempt
            return MagicMock(
                status_code=200,
                json=lambda: {"embedding": {"values": [0.05] * 768}},
            )

    monkeypatch.setattr("httpx.Client", MockTransientClient)

    provider = GeminiEmbeddingProvider(
        api_key="valid-key",
        dimension=768,
        max_retries=3,
        retry_delay=0.01,  # Fast retry for test
    )

    vec = provider.embed_text("Test transient retry")
    assert len(vec) == 768
    assert attempts["count"] == 3


# ─────────────────────────────────────────────────────────────────────────────
# 8. Generative models strictly disallowed for embedding
# ─────────────────────────────────────────────────────────────────────────────
def test_generative_models_disallowed_for_embedding() -> None:
    """Passing a generative model name (gemini-1.5-pro) to GeminiEmbeddingProvider raises ValueError."""
    with pytest.raises(ValueError, match="Generative model 'gemini-1.5-pro' cannot be used for embedding"):
        GeminiEmbeddingProvider(
            api_key="test-key",
            model_name="gemini-1.5-pro",
        )

    with pytest.raises(ValueError, match="Generative model 'gemini-2.0-flash' cannot be used for embedding"):
        GeminiEmbeddingProvider(
            api_key="test-key",
            model_name="gemini-2.0-flash",
        )


# ─────────────────────────────────────────────────────────────────────────────
# 9. IngestionRun audit row lifecycle (creation at start, failure/completion)
# ─────────────────────────────────────────────────────────────────────────────
def test_ingestion_runs_created_at_start_and_completed(tmp_path: Path, in_memory_db: Session) -> None:
    """An IngestionRun record is created at the start of ingestion and updated on completion."""
    p = tmp_path / "run_lifecycle_doc.txt"
    p.write_text("Walmart omnichannel growth discussion with digital sales acceleration.", encoding="utf-8")

    provider = MockEmbeddingProvider(dimension=768)
    vector_store = VectorStoreService(in_memory=True, embedding_provider=provider)
    pipeline = DocumentIngestionPipeline(
        embedding_provider=provider,
        vector_store=vector_store,
    )

    now = datetime.now(timezone.utc)
    with patch.object(pipeline.registry, "get_source") as mock_get_source, \
         patch.object(pipeline.registry, "stage_raw_file") as mock_stage:

        mock_get_source.return_value = CatalogSourceEntry(
            source_id="TEST-AUDIT-01",
            source_name="Audit Test Source",
            source_type="TEST",
            company="Walmart Inc.",
            dataset_or_document="Doc",
            source_url="http://test",
            publisher="TestPub",
            publication_date="2024-01-01",
            accessed_date="2024-01-01",
            license_or_usage_notes="Test",
            provenance_class="REAL_PUBLIC_DATA",
            description="Test",
            intended_agents="Finance",
            status="APPROVED",
        )
        mock_stage.return_value = MagicMock(
            raw_file_path=p,
            raw_file_sha256="audit-sha-1",
            staged_at=now,
        )

        metrics = pipeline.ingest_document(
            source_id="TEST-AUDIT-01",
            file_path=p,
            domain="finance",
            document_title="Audit Lifecycle Test",
            session=in_memory_db,
        )

    # Verify IngestionRun in database
    run = in_memory_db.query(IngestionRun).filter_by(source_id="TEST-AUDIT-01").first()
    assert run is not None
    assert run.status == "COMPLETED"
    assert run.started_at is not None
    assert run.completed_at is not None
    assert run.completed_at >= run.started_at
    assert run.records_processed == metrics.total_chunks
    assert run.chunks_created == metrics.chunks_persisted_postgres
    assert run.error_message is None


def test_ingestion_runs_failure_updates_audit_row(tmp_path: Path, in_memory_db: Session) -> None:
    """When an error occurs, the IngestionRun row is marked FAILED with sanitized error message."""
    p = tmp_path / "run_fail_doc.txt"
    p.write_text("Walmart international operations review.", encoding="utf-8")

    class FailingProvider(MockEmbeddingProvider):
        def embed_batch(self, texts: List[str], batch_size: int = 20) -> List[List[float]]:
            raise RuntimeError("Gemini API connection failed: AIzaSyFakeSecretKey1234567890")

    provider = FailingProvider(dimension=768)
    vector_store = VectorStoreService(in_memory=True, embedding_provider=provider)
    pipeline = DocumentIngestionPipeline(
        embedding_provider=provider,
        vector_store=vector_store,
    )

    now = datetime.now(timezone.utc)
    with patch.object(pipeline.registry, "get_source") as mock_get_source, \
         patch.object(pipeline.registry, "stage_raw_file") as mock_stage:

        mock_get_source.return_value = CatalogSourceEntry(
            source_id="TEST-FAIL-01",
            source_name="Fail Test Source",
            source_type="TEST",
            company="Walmart Inc.",
            dataset_or_document="Doc",
            source_url="http://test",
            publisher="TestPub",
            publication_date="2024-01-01",
            accessed_date="2024-01-01",
            license_or_usage_notes="Test",
            provenance_class="REAL_PUBLIC_DATA",
            description="Test",
            intended_agents="Finance",
            status="APPROVED",
        )
        mock_stage.return_value = MagicMock(
            raw_file_path=p,
            raw_file_sha256="fail-sha-1",
            staged_at=now,
        )

        with pytest.raises(RuntimeError, match="Gemini API connection failed"):
            pipeline.ingest_document(
                source_id="TEST-FAIL-01",
                file_path=p,
                domain="finance",
                document_title="Fail Test",
                session=in_memory_db,
            )

    # Verify IngestionRun was created AND updated to FAILED
    run = in_memory_db.query(IngestionRun).filter_by(source_id="TEST-FAIL-01").first()
    assert run is not None
    assert run.status == "FAILED"
    assert run.started_at is not None
    assert run.completed_at is not None
    # Secret must be masked!
    assert "AIzaSyFakeSecretKey1234567890" not in run.error_message
    assert "[REDACTED]" in run.error_message


def test_ingestion_runs_interruption_updates_audit_row(tmp_path: Path, in_memory_db: Session) -> None:
    """When a KeyboardInterrupt occurs, the IngestionRun row is marked INTERRUPTED."""
    p = tmp_path / "run_interrupt_doc.txt"
    p.write_text("Walmart supply chain resilience.", encoding="utf-8")

    class InterruptingProvider(MockEmbeddingProvider):
        def embed_batch(self, texts: List[str], batch_size: int = 20) -> List[List[float]]:
            raise KeyboardInterrupt("Simulated user interrupt")

    provider = InterruptingProvider(dimension=768)
    vector_store = VectorStoreService(in_memory=True, embedding_provider=provider)
    pipeline = DocumentIngestionPipeline(
        embedding_provider=provider,
        vector_store=vector_store,
    )

    now = datetime.now(timezone.utc)
    with patch.object(pipeline.registry, "get_source") as mock_get_source, \
         patch.object(pipeline.registry, "stage_raw_file") as mock_stage:

        mock_get_source.return_value = CatalogSourceEntry(
            source_id="TEST-INT-01",
            source_name="Interrupt Test Source",
            source_type="TEST",
            company="Walmart Inc.",
            dataset_or_document="Doc",
            source_url="http://test",
            publisher="TestPub",
            publication_date="2024-01-01",
            accessed_date="2024-01-01",
            license_or_usage_notes="Test",
            provenance_class="REAL_PUBLIC_DATA",
            description="Test",
            intended_agents="Finance",
            status="APPROVED",
        )
        mock_stage.return_value = MagicMock(
            raw_file_path=p,
            raw_file_sha256="int-sha-1",
            staged_at=now,
        )

        with pytest.raises(KeyboardInterrupt):
            pipeline.ingest_document(
                source_id="TEST-INT-01",
                file_path=p,
                domain="finance",
                document_title="Interrupt Test",
                session=in_memory_db,
            )

    run = in_memory_db.query(IngestionRun).filter_by(source_id="TEST-INT-01").first()
    assert run is not None
    assert run.status == "INTERRUPTED"
    assert run.completed_at is not None
