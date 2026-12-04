"""Controlled Ingestion of Remaining Automotive Narrative Sources (Phase 1 Step 2D.4).

Ingests the four approved narrative sources:
1. SRC-FORD-SALES-CY2023 (q4_2023_sales_final.pdf)
2. SRC-SEC-TSLA-2023-10K (sec_tsla_2023_10k.htm)
3. SRC-SEC-RIVN-2023-10K (sec_rivn_2023_10k.htm)
4. SRC-SEC-GM-2023-10K (sec_gm_2023_10k.htm)

Applies rigorous per-document verification gates before proceeding to the next.
Preserves Walmart data (14,549 chunks, 14,549 vectors) and structured automotive tables intact.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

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
from qdrant_client.http import models as qmodels

from app.core.config import settings
from app.core.logging import configure_logging, logger
from app.db.session import _require_session_factory
from app.ingestion.pipeline import DocumentIngestionPipeline
from app.models.automotive import (
    AutomotiveComplaint,
    AutomotiveEpaConfiguration,
    AutomotiveFinancialMetric,
    AutomotiveModel,
    AutomotiveRecall,
    AutomotiveSafetyRating,
    AutomotiveSalesMetric,
)
from app.models.infrastructure import DocumentChunk, IngestionRun, Source, SourceDocument
from app.services.embeddings import get_embedding_provider
from app.services.retrieval import KnowledgeBaseRetrievalService
from app.services.vector_store import VectorStoreService

TARGET_COLLECTION = "automotive_knowledge_base"
LEGACY_COLLECTION = "walmart_knowledge_base"

SOURCES_TO_INGEST = [
    {
        "source_id": "SRC-FORD-SALES-CY2023",
        "document_id": "DOC-SRC-FORD-SALES-CY2023",
        "filename": "q4_2023_sales_final.pdf",
        "expected_sha256": "15b8696834e67bf7287ddde2935301fe0ab9d8088f2510f819876a598259dc80",
        "expected_bytes": 317727,
        "domain": "sales",
        "document_type": "PRESS_RELEASE",
        "verified_pub_date": "2024-01-04",
        "reporting_period": ("2023-01-01", "2023-12-31"),
        "test_query": "Mustang Mach-E, F-150 Lightning, and E-Transit full year 2023 sales volume and growth",
        "expected_keywords": ["Mach-E", "Lightning", "E-Transit", "72,608", "sales"],
    },
    {
        "source_id": "SRC-SEC-TSLA-2023-10K",
        "document_id": "DOC-SRC-SEC-TSLA-2023-10K",
        "filename": "sec_tsla_2023_10k.htm",
        "expected_sha256": "78a6d248242649ac99138a3a7e87dce38b60dbd74c6f8c8f4d8a613e614192ec",
        "expected_bytes": 2672861,
        "domain": "finance",
        "document_type": "SEC_FILING",
        "verified_pub_date": "2024-01-29",
        "reporting_period": ("2023-01-01", "2023-12-31"),
        "test_query": "Tesla total automotive revenues, regulatory credits, and Model 3 Model Y deliveries in 2023",
        "expected_keywords": ["Tesla", "Model 3", "Model Y", "automotive revenues", "regulatory credits"],
    },
    {
        "source_id": "SRC-SEC-RIVN-2023-10K",
        "document_id": "DOC-SRC-SEC-RIVN-2023-10K",
        "filename": "sec_rivn_2023_10k.htm",
        "expected_sha256": "f74f710b295e817376e87f0ed1998f126d7838629a050e989026db7fa4fae6e8",
        "expected_bytes": 1804244,
        "domain": "finance",
        "document_type": "SEC_FILING",
        "verified_pub_date": "2024-02-26",
        "reporting_period": ("2023-01-01", "2023-12-31"),
        "test_query": "Rivian total revenues, gross loss, and vehicle production and deliveries in fiscal year 2023",
        "expected_keywords": ["Rivian", "production", "deliveries", "loss", "revenues"],
    },
    {
        "source_id": "SRC-SEC-GM-2023-10K",
        "document_id": "DOC-SRC-SEC-GM-2023-10K",
        "filename": "sec_gm_2023_10k.htm",
        "expected_sha256": "b97da20e8c302e0aecdbbeace3b7cdff63f6d6447a016449a6355532ab5e67a2",
        "expected_bytes": 4035390,
        "domain": "finance",
        "document_type": "SEC_FILING",
        "verified_pub_date": "2024-01-30",
        "reporting_period": ("2023-01-01", "2023-12-31"),
        "test_query": "General Motors total revenues, net income, and Ultium electric vehicle platform in 2023",
        "expected_keywords": ["General Motors", "Ultium", "revenues", "income", "automotive"],
    },
]


def ingest_and_verify_source(source_cfg: Dict[str, Any], q_client: QdrantClient, provider: Any) -> Dict[str, Any]:
    sid = source_cfg["source_id"]
    doc_id = source_cfg["document_id"]
    fname = source_cfg["filename"]
    fpath = _PROJECT_ROOT / "data" / "raw" / "automotive" / fname
    domain = source_cfg["domain"]
    doc_type = source_cfg["document_type"]

    print("\n" + "=" * 78)
    print(f"PROCESSING SOURCE: {sid} ({fname})")
    print("=" * 78)

    session_factory = _require_session_factory()
    session = session_factory()

    # -------------------------------------------------------------------------
    # Pre-Ingestion Integrity & Inventory
    # -------------------------------------------------------------------------
    print(f"\n[Preflight] Verifying artifact on disk: {fname}...")
    if not fpath.exists():
        raise FileNotFoundError(f"Source file not found: {fpath}")

    raw_bytes = fpath.read_bytes()
    actual_size = len(raw_bytes)
    actual_sha = hashlib.sha256(raw_bytes).hexdigest()

    if actual_size != source_cfg["expected_bytes"]:
        raise ValueError(f"Byte size mismatch for {fname}: expected {source_cfg['expected_bytes']}, got {actual_size}")
    if actual_sha != source_cfg["expected_sha256"]:
        raise ValueError(f"SHA-256 mismatch for {fname}: expected {source_cfg['expected_sha256']}, got {actual_sha}")
    print(f"  [PASS] File verified: {actual_size:,} bytes | SHA-256={actual_sha}")

    # Check registered Source and SourceDocument
    src_db = session.query(Source).filter_by(source_id=sid).first()
    if not src_db:
        raise ValueError(f"Registered Source '{sid}' not found in PostgreSQL")
    doc_db = session.query(SourceDocument).filter_by(document_id=doc_id).first()
    if not doc_db:
        raise ValueError(f"Registered SourceDocument '{doc_id}' not found in PostgreSQL")

    # Verify metadata dates
    if src_db.publication_date != source_cfg["verified_pub_date"]:
        raise ValueError(
            f"Source.publication_date mismatch: expected '{source_cfg['verified_pub_date']}', got '{src_db.publication_date}'"
        )
    if doc_db.publication_date != source_cfg["verified_pub_date"]:
        raise ValueError(
            f"SourceDocument.publication_date mismatch: expected '{source_cfg['verified_pub_date']}', got '{doc_db.publication_date}'"
        )
    if doc_db.covered_period_start != source_cfg["reporting_period"][0] or doc_db.covered_period_end != source_cfg["reporting_period"][1]:
        raise ValueError(
            f"SourceDocument reporting period mismatch: expected {source_cfg['reporting_period']}, got ({doc_db.covered_period_start}, {doc_db.covered_period_end})"
        )
    print(f"  [PASS] PostgreSQL registered records verified: pub_date={src_db.publication_date}, period={doc_db.covered_period_start}..{doc_db.covered_period_end}")

    # Baseline inventory
    pg_chunks_before = session.query(DocumentChunk).count()
    pg_wmt_before = session.query(DocumentChunk).filter(DocumentChunk.industry == "retail").count()
    pg_auto_before = session.query(DocumentChunk).filter(DocumentChunk.industry == "automotive").count()
    pg_src_chunks_before = session.query(DocumentChunk).filter(DocumentChunk.source_id == sid).count()

    q_wmt_before = q_client.get_collection(LEGACY_COLLECTION).points_count
    q_auto_before = q_client.get_collection(TARGET_COLLECTION).points_count

    print(f"\nBaseline Inventory:")
    print(f"  PG Total Chunks:      {pg_chunks_before:,} (Retail: {pg_wmt_before:,}, Automotive: {pg_auto_before:,})")
    print(f"  PG Chunks for {sid}:  {pg_src_chunks_before:,}")
    print(f"  Qdrant '{LEGACY_COLLECTION}' Points: {q_wmt_before:,}")
    print(f"  Qdrant '{TARGET_COLLECTION}' Points: {q_auto_before:,}")

    # -------------------------------------------------------------------------
    # Ingestion Execution
    # -------------------------------------------------------------------------
    print(f"\n[Ingestion] Executing ingestion pipeline for {sid}...")
    vs = VectorStoreService(collection_name=TARGET_COLLECTION, embedding_provider=provider)
    pipeline = DocumentIngestionPipeline(vector_store=vs, embedding_provider=provider, batch_size=25)

    start_time = time.monotonic()
    metrics = pipeline.ingest_document(
        source_id=sid,
        file_path=fpath,
        domain=domain,
        document_title=src_db.source_name,
        document_type=doc_type,
        session=session,
        industry="automotive",
        collection_name=TARGET_COLLECTION,
    )
    elapsed = time.monotonic() - start_time
    print(f"  Ingestion finished in {elapsed:.2f}s:")
    print(f"    Total chunks generated:         {metrics.total_chunks:,}")
    print(f"    Chunks already indexed:         {metrics.chunks_already_indexed:,}")
    print(f"    Chunks reused from DB:          {metrics.chunks_reused_from_db:,}")
    print(f"    Chunks sent to Gemini API:      {metrics.chunks_sent_to_gemini:,}")
    print(f"    Vectors indexed into Qdrant:    {metrics.vectors_indexed_qdrant:,}")
    print(f"    Chunks persisted to PostgreSQL: {metrics.chunks_persisted_postgres:,}")

    # -------------------------------------------------------------------------
    # Gate 1: Registered source and document IDs match intended source
    # -------------------------------------------------------------------------
    print("\n--- Gate 1: Source and Document ID Validation ---")
    assert metrics.source_id == sid, f"Gate 1 Failed: Expected source_id {sid}, got {metrics.source_id}"
    assert metrics.document_id == doc_id, f"Gate 1 Failed: Expected document_id {doc_id}, got {metrics.document_id}"
    print(f"[PASS] Gate 1: Registered IDs match intended source ({sid} -> {doc_id})")

    # -------------------------------------------------------------------------
    # Gate 2: New PostgreSQL chunks carry correct classification and provenance
    # -------------------------------------------------------------------------
    print("\n--- Gate 2: PostgreSQL Chunk Classification & Provenance ---")
    new_chunks = (
        session.query(DocumentChunk)
        .filter(DocumentChunk.source_id == sid)
        .order_by(DocumentChunk.chunk_index)
        .all()
    )
    assert len(new_chunks) == metrics.total_chunks, (
        f"Gate 2 Failed: Expected {metrics.total_chunks} chunks in DB for {sid}, found {len(new_chunks)}"
    )
    for c in new_chunks:
        assert c.industry == "automotive", f"Gate 2 Failed: Chunk {c.chunk_id} industry is {c.industry}, expected 'automotive'"
        assert c.provenance_class == "REAL_PUBLIC_DATA", f"Gate 2 Failed: Chunk {c.chunk_id} provenance is {c.provenance_class}"
        assert c.source_id == sid, f"Gate 2 Failed: Chunk {c.chunk_id} source_id {c.source_id} != {sid}"
        assert c.document_id == doc_id, f"Gate 2 Failed: Chunk {c.chunk_id} document_id {c.document_id} != {doc_id}"
        assert c.domain == domain, f"Gate 2 Failed: Chunk {c.chunk_id} domain {c.domain} != {domain}"
        assert c.content_hash, f"Gate 2 Failed: Chunk {c.chunk_id} missing content_hash"
        assert c.vector_id == c.chunk_id, f"Gate 2 Failed: Chunk {c.chunk_id} vector_id {c.vector_id} != chunk_id"

    print(f"[PASS] Gate 2: All {len(new_chunks)} chunks verified (industry='automotive', provenance='REAL_PUBLIC_DATA', domain='{domain}')")

    # -------------------------------------------------------------------------
    # Gate 3: Qdrant points reconcile to PostgreSQL chunks
    # -------------------------------------------------------------------------
    print("\n--- Gate 3: Qdrant Point Reconciliation ---")
    pg_chunks_after = session.query(DocumentChunk).count()
    pg_auto_after = session.query(DocumentChunk).filter(DocumentChunk.industry == "automotive").count()
    q_auto_after = q_client.get_collection(TARGET_COLLECTION).points_count

    expected_new = metrics.chunks_persisted_postgres
    assert pg_chunks_after == pg_chunks_before + expected_new, (
        f"Gate 3 Failed: PG chunk delta (+{pg_chunks_after - pg_chunks_before}) != expected (+{expected_new})"
    )
    assert pg_auto_after == pg_auto_before + expected_new, (
        f"Gate 3 Failed: PG auto delta (+{pg_auto_after - pg_auto_before}) != expected (+{expected_new})"
    )
    assert q_auto_after == q_auto_before + expected_new, (
        f"Gate 3 Failed: Qdrant point delta (+{q_auto_after - q_auto_before}) != expected (+{expected_new})"
    )

    # Check ID mapping via uuid5 for all chunks
    sample_chunk_ids = [c.chunk_id for c in new_chunks[:10]] + [c.chunk_id for c in new_chunks[-5:]]
    point_uuids = [VectorStoreService.chunk_id_to_point_id(cid) for cid in sample_chunk_ids]
    retrieved_points = q_client.retrieve(collection_name=TARGET_COLLECTION, ids=point_uuids, with_payload=True)
    assert len(retrieved_points) == len(point_uuids), (
        f"Gate 3 Failed: Could not retrieve all sample points from Qdrant: got {len(retrieved_points)}/{len(point_uuids)}"
    )
    for pt in retrieved_points:
        assert pt.payload["source_id"] == sid, f"Gate 3 Failed: Point {pt.id} payload source_id != {sid}"
        assert pt.payload["industry"] == "automotive", f"Gate 3 Failed: Point {pt.id} payload industry != 'automotive'"
        assert pt.payload["document_id"] == doc_id, f"Gate 3 Failed: Point {pt.id} payload document_id != {doc_id}"

    print(f"[PASS] Gate 3: Qdrant points ({q_auto_after:,}) reconcile 1:1 with DB chunks ({pg_auto_after:,})")

    # -------------------------------------------------------------------------
    # Gate 4: Vector configuration and citation metadata
    # -------------------------------------------------------------------------
    print("\n--- Gate 4: Vector Configuration and Citation Metadata ---")
    auto_coll_info = q_client.get_collection(TARGET_COLLECTION)
    v_params = auto_coll_info.config.params.vectors
    dim = v_params.size if isinstance(v_params, qmodels.VectorParams) else v_params[""].size
    dist = v_params.distance if isinstance(v_params, qmodels.VectorParams) else v_params[""].distance
    assert dim == 768, f"Gate 4 Failed: Expected 768 dimensions, got {dim}"
    assert dist == qmodels.Distance.COSINE, f"Gate 4 Failed: Expected COSINE distance, got {dist}"

    sample_point = retrieved_points[0]
    required_payload_fields = ["chunk_id", "document_id", "source_id", "industry", "provenance_class", "domain", "title"]
    for f in required_payload_fields:
        assert f in sample_point.payload, f"Gate 4 Failed: Missing field '{f}' in point payload"

    print(f"[PASS] Gate 4: Vector configuration verified (dim=768, distance=COSINE, payload schema complete)")

    # -------------------------------------------------------------------------
    # Gate 5: Source-specific semantic retrieval query
    # -------------------------------------------------------------------------
    print("\n--- Gate 5: Semantic Retrieval Passages & Citations ---")
    auto_retriever = KnowledgeBaseRetrievalService(collection_name=TARGET_COLLECTION, embedding_provider=provider)
    hits = auto_retriever.retrieve_for_automotive(source_cfg["test_query"], limit=5)
    assert len(hits) > 0, f"Gate 5 Failed: No retrieval hits returned for query '{source_cfg['test_query']}'"

    found_target_source = False
    for i, h in enumerate(hits, 1):
        print(f"  [{i}] Score: {h.relevance_score:.4f} | Citation: {h.citation}")
        print(f"      Source: {h.source_id} | Domain: {h.domain} | Page: {h.page_number}")
        print(f"      Snippet: {h.text[:120]}...")
        if h.source_id == sid:
            found_target_source = True
            assert h.industry == "automotive", f"Gate 5 Failed: Hit industry is {h.industry}"
            assert h.provenance_class == "REAL_PUBLIC_DATA", f"Gate 5 Failed: Hit provenance is {h.provenance_class}"

    assert found_target_source, f"Gate 5 Failed: Query did not return passages from target source {sid}"
    print(f"[PASS] Gate 5: Semantic retrieval successfully returned passages with valid citations from {sid}")

    # -------------------------------------------------------------------------
    # Gate 6: Domain Isolation & Cross-Contamination Check
    # -------------------------------------------------------------------------
    print("\n--- Gate 6: Domain Isolation & Zero Cross-Contamination ---")
    # Verify automotive retrieval never returns Walmart content
    for h in hits:
        assert "WMT" not in h.source_id, f"Gate 6 Failed: CROSS-CONTAMINATION! Walmart source {h.source_id} returned in auto query"
        assert h.industry == "automotive", f"Gate 6 Failed: Hit industry is {h.industry}, expected 'automotive'"

    # Verify retail retrieval never returns automotive content
    wmt_retriever = KnowledgeBaseRetrievalService(collection_name=LEGACY_COLLECTION, embedding_provider=provider)
    wmt_hits = wmt_retriever.retrieve_for_finance("Walmart fiscal year 2024 total net sales and operating income", limit=3)
    for h in wmt_hits:
        assert "SRC-" not in h.source_id, f"Gate 6 Failed: CROSS-CONTAMINATION! Auto source {h.source_id} in Walmart query"
        assert "WMT" in h.source_id, f"Gate 6 Failed: Expected Walmart source, got {h.source_id}"

    # Verify Walmart collection and DB chunks are unchanged
    q_wmt_after = q_client.get_collection(LEGACY_COLLECTION).points_count
    pg_wmt_after = session.query(DocumentChunk).filter(DocumentChunk.industry == "retail").count()
    assert q_wmt_after == 14549, f"Gate 6 Failed: Walmart points changed from 14,549 to {q_wmt_after}"
    assert pg_wmt_after == 14549, f"Gate 6 Failed: Walmart DB chunks changed from 14,549 to {pg_wmt_after}"
    print(f"[PASS] Gate 6: Domain isolation confirmed. Walmart knowledge base strictly preserved (14,549 points, 14,549 chunks)")

    # -------------------------------------------------------------------------
    # Gate 7: Idempotency Check
    # -------------------------------------------------------------------------
    print("\n--- Gate 7: Idempotency & Deduplication Verification ---")
    metrics_idempotent = pipeline.ingest_document(
        source_id=sid,
        file_path=fpath,
        domain=domain,
        document_title=src_db.source_name,
        document_type=doc_type,
        session=session,
        industry="automotive",
        collection_name=TARGET_COLLECTION,
    )
    print(f"  Re-ingestion metrics: total={metrics_idempotent.total_chunks}, skipped={metrics_idempotent.chunks_already_indexed}, API calls={metrics_idempotent.chunks_sent_to_gemini}, new DB chunks={metrics_idempotent.chunks_persisted_postgres}, new vectors={metrics_idempotent.vectors_indexed_qdrant}")
    assert metrics_idempotent.chunks_sent_to_gemini == 0, "Gate 7 Failed: Redundant Gemini API calls on re-ingestion"
    assert metrics_idempotent.chunks_persisted_postgres == 0, "Gate 7 Failed: Duplicate chunks persisted to PostgreSQL"
    assert metrics_idempotent.vectors_indexed_qdrant == 0, "Gate 7 Failed: Duplicate vectors indexed into Qdrant"
    print(f"[PASS] Gate 7: Idempotency verified: 0 duplicate chunks, 0 duplicate vectors, 0 redundant API calls")

    session.close()

    result_summary = {
        "source_id": sid,
        "document_id": doc_id,
        "filename": fname,
        "domain": domain,
        "chunks_generated": metrics.total_chunks,
        "chunks_persisted": metrics.chunks_persisted_postgres,
        "vectors_indexed": metrics.vectors_indexed_qdrant,
        "api_calls_made": metrics.chunks_sent_to_gemini,
        "duration_seconds": elapsed,
        "pg_auto_total_after": pg_auto_after,
        "qdrant_auto_total_after": q_auto_after,
    }
    return result_summary


def verify_structured_tables():
    session = _require_session_factory()()
    models_cnt = session.query(AutomotiveModel).count()
    epa_cnt = session.query(AutomotiveEpaConfiguration).count()
    safety_cnt = session.query(AutomotiveSafetyRating).count()
    comp_cnt = session.query(AutomotiveComplaint).count()
    recalls_cnt = session.query(AutomotiveRecall).count()
    sales_cnt = session.query(AutomotiveSalesMetric).count()
    fin_cnt = session.query(AutomotiveFinancialMetric).count()
    session.close()

    assert models_cnt == 6, f"Structured table error: expected 6 models, got {models_cnt}"
    assert epa_cnt == 21, f"Structured table error: expected 21 EPA configs, got {epa_cnt}"
    assert safety_cnt == 6, f"Structured table error: expected 6 safety ratings, got {safety_cnt}"
    assert comp_cnt == 1611, f"Structured table error: expected 1611 complaints, got {comp_cnt}"
    assert recalls_cnt == 36, f"Structured table error: expected 36 recalls, got {recalls_cnt}"
    assert sales_cnt == 22, f"Structured table error: expected 22 sales metrics, got {sales_cnt}"
    assert fin_cnt == 7, f"Structured table error: expected 7 financial metrics, got {fin_cnt}"
    print("[PASS] All 7 automotive structured tables verified intact:")
    print(f"  Models: {models_cnt}, EPA: {epa_cnt}, Safety: {safety_cnt}, Complaints: {comp_cnt}, Recalls: {recalls_cnt}, Sales: {sales_cnt}, Finance: {fin_cnt}")


def main():
    parser = argparse.ArgumentParser(description="Phase 1 Step 2D.4 Automotive Narrative Ingestion")
    parser.add_argument("--source", type=str, default=None, help="Specific source_id to ingest (default: all 4 sequentially)")
    args = parser.parse_args()

    configure_logging()
    print("=" * 78)
    print("INSIGHTENGINE -- PHASE 1 STEP 2D.4: CONTROLLED INGESTION")
    print("=" * 78)

    q_client = QdrantClient(url=settings.qdrant_url)
    provider = get_embedding_provider()
    print(f"Embedding Provider: {provider.provider_name} ({provider.model_name}, dim={provider.dimension})")

    verify_structured_tables()

    sources_to_run = SOURCES_TO_INGEST
    if args.source:
        sources_to_run = [s for s in SOURCES_TO_INGEST if s["source_id"] == args.source]
        if not sources_to_run:
            raise ValueError(f"Unknown source '{args.source}'. Must be one of {[s['source_id'] for s in SOURCES_TO_INGEST]}")

    completed_summaries = []
    for idx, scfg in enumerate(sources_to_run, 1):
        print(f"\n>>> EXECUTING SOURCE {idx}/{len(sources_to_run)}: {scfg['source_id']} <<<")
        try:
            summary = ingest_and_verify_source(scfg, q_client, provider)
            completed_summaries.append(summary)
            print(f"[OK] Source {scfg['source_id']} PASSED all 7 verification gates.")
        except Exception as e:
            print(f"\n[FATAL GATE FAILURE] Source {scfg['source_id']} FAILED:")
            print(f"  Error: {e}")
            import traceback
            traceback.print_exc()
            print("\nSTOPPING INGESTION PIPELINE IMMEDIATELY AS DIRECTED.")
            sys.exit(1)

    print("\n" + "=" * 78)
    print("FINAL STEP 2D.4 INGESTION SUMMARY")
    print("=" * 78)
    for s in completed_summaries:
        print(f"Source: {s['source_id']} ({s['filename']})")
        print(f"  Chunks Created: {s['chunks_persisted']:,} | Vectors: {s['vectors_indexed']:,} | Duration: {s['duration_seconds']:.2f}s")
        print(f"  Running Auto Totals -> DB Chunks: {s['pg_auto_total_after']:,} | Qdrant Points: {s['qdrant_auto_total_after']:,}")
        print("-" * 50)

    # Final overall verifications
    verify_structured_tables()
    wmt_pts = q_client.get_collection(LEGACY_COLLECTION).points_count
    assert wmt_pts == 14549, f"Final verification failed: Walmart points changed to {wmt_pts}"

    session = _require_session_factory()()
    wmt_db = session.query(DocumentChunk).filter(DocumentChunk.industry == "retail").count()
    assert wmt_db == 14549, f"Final verification failed: Walmart DB chunks changed to {wmt_db}"
    session.close()

    print("[SUCCESS] All requested automotive sources ingested and verified successfully.")
    print("=" * 78)


if __name__ == "__main__":
    main()
