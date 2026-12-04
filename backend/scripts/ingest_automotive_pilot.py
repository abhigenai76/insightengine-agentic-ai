"""Single-Document Automotive Narrative RAG Ingestion Pilot (Phase 1 Step 2D).

Ingests Ford Motor Company FY2023 Form 10-K into the isolated
'automotive_knowledge_base' Qdrant collection and PostgreSQL document_chunks table,
preserving Walmart data and unified architecture intact.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path

# Add backend to sys.path
_BACKEND_DIR = Path(__file__).resolve().parent.parent
_PROJECT_ROOT = _BACKEND_DIR.parent
sys.path.insert(0, str(_BACKEND_DIR))

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from qdrant_client import QdrantClient
from sqlalchemy import func

from app.core.config import settings
from app.core.logging import configure_logging, logger
from app.db.session import _require_session_factory
from app.ingestion.pipeline import DocumentIngestionPipeline
from app.models.infrastructure import DocumentChunk, IngestionRun, Source, SourceDocument
from app.services.embeddings import get_embedding_provider
from app.services.retrieval import KnowledgeBaseRetrievalService
from app.services.vector_store import VectorStoreService

PILOT_SOURCE_ID = "SRC-SEC-FORD-2023-10K"
PILOT_DOC_ID = "DOC-SRC-SEC-FORD-2023-10K"
PILOT_FILE = _PROJECT_ROOT / "data" / "raw" / "automotive" / "sec_ford_2023_10k.htm"
EXPECTED_SHA256 = "b6fbeb353b2f8ea096b6411e1c0fa937b82b0b33889b9d26f97226b1db5d5e39"
TARGET_COLLECTION = "automotive_knowledge_base"
LEGACY_COLLECTION = "walmart_knowledge_base"


def run_pilot():
    configure_logging()
    print("=" * 78)
    print("INSIGHTENGINE -- PHASE 1 STEP 2D: AUTOMOTIVE NARRATIVE PILOT INGESTION")
    print("=" * 78)

    # 1. Preflight verifications
    print("\n--- 1. PREFLIGHT VERIFICATION ---")
    if not PILOT_FILE.exists():
        raise FileNotFoundError(f"Pilot file not found at {PILOT_FILE}")

    raw_bytes = PILOT_FILE.read_bytes()
    actual_sha = hashlib.sha256(raw_bytes).hexdigest()
    if actual_sha != EXPECTED_SHA256:
        raise ValueError(f"Checksum mismatch for {PILOT_FILE.name}: expected {EXPECTED_SHA256}, got {actual_sha}")
    print(f"[OK] Pilot artifact verified: {PILOT_FILE.name} ({len(raw_bytes):,} bytes, SHA-256 match)")

    session_factory = _require_session_factory()
    session = session_factory()

    source = session.query(Source).filter_by(source_id=PILOT_SOURCE_ID).first()
    if not source:
        raise ValueError(f"Registered Source {PILOT_SOURCE_ID} not found in PostgreSQL")
    print(f"[OK] Registered Source verified: {source.source_id} | {source.source_name} | ind={source.industry}")

    source_doc = session.query(SourceDocument).filter_by(document_id=PILOT_DOC_ID).first()
    if not source_doc:
        raise ValueError(f"Registered SourceDocument {PILOT_DOC_ID} not found in PostgreSQL")
    print(f"[OK] Registered SourceDocument verified: {source_doc.document_id} | {source_doc.title} | pub={source_doc.publication_date}")

    # Baseline counts
    pg_chunks_before = session.query(DocumentChunk).count()
    pg_wmt_chunks_before = session.query(DocumentChunk).filter(DocumentChunk.industry == "retail").count()
    pg_auto_chunks_before = session.query(DocumentChunk).filter(DocumentChunk.industry == "automotive").count()

    q_client = QdrantClient(url=settings.qdrant_url)
    wmt_info = q_client.get_collection(LEGACY_COLLECTION)
    q_wmt_before = wmt_info.points_count

    collections = [c.name for c in q_client.get_collections().collections]
    q_auto_before = 0
    if TARGET_COLLECTION in collections:
        q_auto_before = q_client.get_collection(TARGET_COLLECTION).points_count

    print(f"\nBaseline State Before Ingestion:")
    print(f"  PostgreSQL total document chunks:     {pg_chunks_before:,}")
    print(f"  PostgreSQL Walmart (retail) chunks:   {pg_wmt_chunks_before:,}")
    print(f"  PostgreSQL Automotive chunks:         {pg_auto_chunks_before:,}")
    print(f"  Qdrant '{LEGACY_COLLECTION}' points:  {q_wmt_before:,}")
    print(f"  Qdrant '{TARGET_COLLECTION}' points:  {q_auto_before:,}")

    # 2. Run Pilot Ingestion
    print("\n--- 2. EXECUTING CONTROLLED INGESTION ---")
    provider = get_embedding_provider()
    print(f"Active embedding provider: {provider.provider_name} ({provider.model_name}, dim={provider.dimension})")

    vs = VectorStoreService(collection_name=TARGET_COLLECTION, embedding_provider=provider)
    pipeline = DocumentIngestionPipeline(vector_store=vs, embedding_provider=provider, batch_size=25)

    start_t = time.monotonic()
    metrics = pipeline.ingest_document(
        source_id=PILOT_SOURCE_ID,
        file_path=PILOT_FILE,
        domain="finance",
        document_title=source.source_name,
        document_type="SEC_FILING",
        session=session,
        industry="automotive",
        collection_name=TARGET_COLLECTION,
    )
    elapsed = time.monotonic() - start_t

    print(f"\nIngestion Execution Summary:")
    print(f"  Total chunks generated:         {metrics.total_chunks:,}")
    print(f"  Chunks already indexed:         {metrics.chunks_already_indexed:,}")
    print(f"  Chunks reused from DB:          {metrics.chunks_reused_from_db:,}")
    print(f"  Chunks sent to Gemini API:      {metrics.chunks_sent_to_gemini:,}")
    print(f"  Vectors indexed into Qdrant:    {metrics.vectors_indexed_qdrant:,}")
    print(f"  Chunks persisted to PostgreSQL: {metrics.chunks_persisted_postgres:,}")
    print(f"  Duration:                       {elapsed:.2f} seconds")

    # 3. Post-Ingestion Counts & Verification
    print("\n--- 3. POST-INGESTION VERIFICATION ---")
    pg_chunks_after = session.query(DocumentChunk).count()
    pg_wmt_chunks_after = session.query(DocumentChunk).filter(DocumentChunk.industry == "retail").count()
    pg_auto_chunks_after = session.query(DocumentChunk).filter(DocumentChunk.industry == "automotive").count()

    wmt_info_after = q_client.get_collection(LEGACY_COLLECTION)
    q_wmt_after = wmt_info_after.points_count
    auto_info_after = q_client.get_collection(TARGET_COLLECTION)
    q_auto_after = auto_info_after.points_count

    print(f"State After Ingestion:")
    print(f"  PostgreSQL total document chunks:     {pg_chunks_after:,} (delta: +{pg_chunks_after - pg_chunks_before})")
    print(f"  PostgreSQL Walmart (retail) chunks:   {pg_wmt_chunks_after:,} (delta: +{pg_wmt_chunks_after - pg_wmt_chunks_before})")
    print(f"  PostgreSQL Automotive chunks:         {pg_auto_chunks_after:,} (delta: +{pg_auto_chunks_after - pg_auto_chunks_before})")
    print(f"  Qdrant '{LEGACY_COLLECTION}' points:  {q_wmt_after:,} (delta: +{q_wmt_after - q_wmt_before})")
    print(f"  Qdrant '{TARGET_COLLECTION}' points:  {q_auto_after:,} (delta: +{q_auto_after - q_auto_before})")

    # Strict assertion checks
    assert q_wmt_after == q_wmt_before == 14549, f"WALMART PRESERVATION FAILURE: walmart points changed from {q_wmt_before} to {q_wmt_after}"
    assert pg_wmt_chunks_after == pg_wmt_chunks_before == 14549, f"WALMART PRESERVATION FAILURE: walmart DB chunks changed"
    assert q_auto_after == metrics.chunks_persisted_postgres, f"Vector count mismatch: {q_auto_after} vs {metrics.chunks_persisted_postgres}"
    assert pg_auto_chunks_after == metrics.chunks_persisted_postgres, f"DB chunk count mismatch: {pg_auto_chunks_after} vs {metrics.chunks_persisted_postgres}"

    # Sample chunk verification
    sample_chunk = (
        session.query(DocumentChunk)
        .filter(DocumentChunk.source_id == PILOT_SOURCE_ID)
        .order_by(DocumentChunk.chunk_index)
        .first()
    )
    print(f"\n[OK] Sample Chunk Verification:")
    print(f"  chunk_id:         {sample_chunk.chunk_id}")
    print(f"  document_id:      {sample_chunk.document_id}")
    print(f"  source_id:        {sample_chunk.source_id}")
    print(f"  domain:           {sample_chunk.domain}")
    print(f"  industry:         {sample_chunk.industry}")
    print(f"  provenance_class: {sample_chunk.provenance_class}")
    print(f"  page_number:      {sample_chunk.page_number}")
    print(f"  content_hash:     {sample_chunk.content_hash}")

    # 4. Semantic Retrieval Verification
    print("\n--- 4. RETRIEVAL & DOMAIN ISOLATION VERIFICATION ---")
    auto_retriever = KnowledgeBaseRetrievalService(collection_name=TARGET_COLLECTION, embedding_provider=provider)
    wmt_retriever = KnowledgeBaseRetrievalService(collection_name=LEGACY_COLLECTION, embedding_provider=provider)

    # Test Query 1: Ford EV segment results
    test_query_1 = "What were Ford Model e segment full year 2023 revenue, EBIT loss, and wholesale unit shipments?"
    print(f"\nAutomotive Retrieval Query: '{test_query_1}'")
    hits_auto_1 = auto_retriever.retrieve_general(test_query_1, limit=3)
    for i, h in enumerate(hits_auto_1, 1):
        print(f"  [{i}] Score: {h.relevance_score:.4f} | {h.citation}")
        print(f"      Domain: {h.domain} | Industry: {h.industry} | Page: {h.page_number}")
        print(f"      Text: {h.text[:150]}...")
        assert "WMT" not in h.source_id, "CROSS-CONTAMINATION: Walmart source returned in automotive query!"
        assert h.industry == "automotive", f"Expected automotive industry, got {h.industry}"

    # Test Query 2: Ford EV products
    test_query_2 = "F-150 Lightning and Mustang Mach-E production volume and battery capacity"
    print(f"\nAutomotive Retrieval Query: '{test_query_2}'")
    hits_auto_2 = auto_retriever.retrieve_general(test_query_2, limit=3)
    for i, h in enumerate(hits_auto_2, 1):
        print(f"  [{i}] Score: {h.relevance_score:.4f} | {h.citation}")
        assert "WMT" not in h.source_id, "CROSS-CONTAMINATION: Walmart source returned in automotive query!"

    # Test Query 3: Walmart legacy retrieval integrity
    test_query_wmt = "What was Walmart total consolidated revenue for fiscal year 2024?"
    print(f"\nWalmart Legacy Retrieval Query: '{test_query_wmt}'")
    hits_wmt = wmt_retriever.retrieve_for_finance(test_query_wmt, limit=3)
    for i, h in enumerate(hits_wmt, 1):
        print(f"  [{i}] Score: {h.relevance_score:.4f} | {h.citation}")
        assert "SRC-SEC-FORD" not in h.source_id, "CROSS-CONTAMINATION: Ford source returned in Walmart query!"
        assert "WMT" in h.source_id, f"Expected Walmart source, got {h.source_id}"

    # 5. Idempotency Test
    print("\n--- 5. IDEMPOTENCY VERIFICATION ---")
    print("Re-running identical pilot ingestion to test deduplication and idempotency...")
    metrics_idempotent = pipeline.ingest_document(
        source_id=PILOT_SOURCE_ID,
        file_path=PILOT_FILE,
        domain="finance",
        document_title=source.source_name,
        document_type="SEC_FILING",
        session=session,
        industry="automotive",
        collection_name=TARGET_COLLECTION,
    )
    print(f"  Total chunks:                   {metrics_idempotent.total_chunks}")
    print(f"  Chunks already indexed:         {metrics_idempotent.chunks_already_indexed}")
    print(f"  Chunks sent to Gemini API:      {metrics_idempotent.chunks_sent_to_gemini}")
    print(f"  Vectors indexed into Qdrant:    {metrics_idempotent.vectors_indexed_qdrant}")
    print(f"  Chunks persisted to PostgreSQL: {metrics_idempotent.chunks_persisted_postgres}")

    assert metrics_idempotent.chunks_sent_to_gemini == 0, "Idempotency failed: API calls made on re-ingestion"
    assert metrics_idempotent.chunks_persisted_postgres == 0, "Idempotency failed: Duplicate chunks inserted"
    assert metrics_idempotent.vectors_indexed_qdrant == 0, "Idempotency failed: Duplicate vectors indexed"
    print("[OK] Idempotency verified: 0 duplicate chunks, 0 duplicate vectors, 0 redundant API calls.")

    session.close()
    print("\n" + "=" * 78)
    print("ALL PILOT INGESTION & RETRIEVAL VERIFICATIONS PASSED SUCCESSFULLY!")
    print("=" * 78)


if __name__ == "__main__":
    run_pilot()
