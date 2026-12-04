import pytest

from app.ingestion.processors.documents import ProcessedChunk
from app.services.embeddings import MockEmbeddingProvider
from app.services.vector_store import VectorStoreService


def test_vector_store_in_memory_lifecycle() -> None:
    provider = MockEmbeddingProvider(dimension=768)
    service = VectorStoreService(
        collection_name="test_walmart_kb",
        embedding_provider=provider,
        in_memory=True,
    )

    # 1. Ensure collection
    service.ensure_collection(dimension=768)

    # 2. Index chunks
    chunks = [
        ProcessedChunk(
            chunk_id="test-doc-chk-0001",
            document_id="test-doc",
            source_id="WMT-SEC-10K-FY2024",
            chunk_index=0,
            page_number=1,
            text_content="Walmart total revenue for fiscal year 2024 reached 648 billion dollars.",
            token_count=12,
            provenance_class="REAL_PUBLIC_DATA",
            domain="finance",
        ),
        ProcessedChunk(
            chunk_id="test-doc-chk-0002",
            document_id="test-doc",
            source_id="WMT-SEC-10K-FY2024",
            chunk_index=1,
            page_number=2,
            text_content="Walmart e-commerce sales grew by 23 percent globally.",
            token_count=10,
            provenance_class="REAL_PUBLIC_DATA",
            domain="company",
        ),
    ]

    embeddings = [provider.embed_text(c.text_content) for c in chunks]
    indexed = service.index_chunks(
        chunks=chunks,
        embeddings=embeddings,
        document_titles={"test-doc": "Walmart Annual Report"},
    )
    assert indexed == 2

    # 3. Query without filter
    query_vec = provider.embed_text("Walmart annual revenue")
    results = service.search(query_vector=query_vec, limit=2)
    assert len(results) == 2
    assert results[0].score > 0
    assert results[0].provenance_class == "REAL_PUBLIC_DATA"

    # 4. Query with domain filter
    finance_results = service.search(query_vector=query_vec, limit=2, domain="finance")
    assert len(finance_results) == 1
    assert finance_results[0].chunk_id == "test-doc-chk-0001"
    assert finance_results[0].domain == "finance"


def test_vector_store_rejects_incompatible_dimension() -> None:
    provider = MockEmbeddingProvider(dimension=768)
    service = VectorStoreService(
        collection_name="test_dim_conflict",
        embedding_provider=provider,
        in_memory=True,
    )

    # Create collection with dimension 768
    service.ensure_collection(dimension=768)

    # Attempting to ensure collection with conflicting dimension (e.g. 1536) must raise ValueError
    with pytest.raises(ValueError, match="Dimension Conflict: Qdrant collection"):
        service.ensure_collection(dimension=1536)
