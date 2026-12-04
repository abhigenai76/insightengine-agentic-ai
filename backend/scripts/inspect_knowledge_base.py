"""Read-Only Knowledge Base Inspection Script for InsightEngine.

Audits and reports the complete, verified state of PostgreSQL and Qdrant:
- PostgreSQL database status
- Number of structured records by domain/table
- Number of source documents
- Number of document chunks
- Number of chunks with embeddings
- Qdrant collection name
- Qdrant vector count
- Embedding model and dimension
- Provenance counts across sources, documents, and chunks
- Ingestion run status and audit counters
- Synthetic data assessment

Usage:
    python backend/scripts/inspect_knowledge_base.py [--json]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Add backend to sys.path
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(_PROJECT_ROOT / "backend"))

from sqlalchemy import func

from app.core.config import settings
from app.db.session import _require_session_factory
from app.models.domain import (
    CalendarEvent,
    Competitor,
    FinancialMetric,
    MarketDocument,
    Price,
    Product,
    Review,
    Sale,
    Store,
)
from app.models.infrastructure import (
    DocumentChunk,
    IngestionRun,
    ProvenanceRecord,
    Source,
    SourceDocument,
)
from app.services.vector_store import VectorStoreService


def run_inspection() -> dict:
    """Perform read-only inspection of the active Knowledge Base state."""
    report = {
        "status": "PASS",
        "database": {
            "configured": bool(settings.database_url),
            "connected": False,
            "url_redacted": settings.database_url.split("@")[-1] if settings.database_url and "@" in settings.database_url else "configured",
        },
        "structured_records": {},
        "infrastructure": {},
        "qdrant": {},
        "provenance": {
            "sources_by_provenance": {},
            "documents_by_provenance": {},
            "chunks_by_provenance": {},
        },
        "ingestion_runs": [],
        "synthetic_data_status": "NO SYNTHETIC DATA IS CURRENTLY INGESTED.",
    }

    # 1. PostgreSQL Inspection
    try:
        session_factory = _require_session_factory()
        session = session_factory()
        report["database"]["connected"] = True

        # Structured domain tables
        structured_tables = {
            "products": Product,
            "stores": Store,
            "sales": Sale,
            "prices": Price,
            "calendar_events": CalendarEvent,
            "reviews": Review,
            "financial_metrics": FinancialMetric,
            "competitors": Competitor,
            "market_documents": MarketDocument,
        }
        for name, model in structured_tables.items():
            report["structured_records"][name] = session.query(model).count()

        # Infrastructure tables
        report["infrastructure"]["sources_count"] = session.query(Source).count()
        report["infrastructure"]["source_documents_count"] = session.query(SourceDocument).count()
        report["infrastructure"]["document_chunks_count"] = session.query(DocumentChunk).count()
        report["infrastructure"]["chunks_with_embeddings"] = session.query(DocumentChunk).filter(DocumentChunk.vector_id.isnot(None)).count()
        report["infrastructure"]["chunks_with_content_hash"] = session.query(DocumentChunk).filter(DocumentChunk.content_hash.isnot(None)).count()
        report["infrastructure"]["provenance_records_count"] = session.query(ProvenanceRecord).count()

        # Provenance breakdowns
        for prov, cnt in session.query(Source.provenance_class, func.count(Source.source_id)).group_by(Source.provenance_class).all():
            report["provenance"]["sources_by_provenance"][prov] = cnt

        for prov, cnt in session.query(SourceDocument.provenance_class, func.count(SourceDocument.document_id)).group_by(SourceDocument.provenance_class).all():
            report["provenance"]["documents_by_provenance"][prov] = cnt

        for prov, cnt in session.query(DocumentChunk.provenance_class, func.count(DocumentChunk.chunk_id)).group_by(DocumentChunk.provenance_class).all():
            report["provenance"]["chunks_by_provenance"][prov] = cnt

        # Ingestion runs
        runs = session.query(IngestionRun).all()
        for r in runs:
            report["ingestion_runs"].append({
                "run_id": r.run_id,
                "source_id": r.source_id,
                "status": r.status,
                "records_processed": r.records_processed,
                "chunks_created": r.chunks_created,
                "started_at": str(r.started_at) if r.started_at else None,
                "completed_at": str(r.completed_at) if r.completed_at else None,
                "error_message": r.error_message,
            })

        # Synthetic check
        synthetic_chunk_count = session.query(DocumentChunk).filter(DocumentChunk.provenance_class == "SYNTHETIC_DATA").count()
        synthetic_doc_count = session.query(SourceDocument).filter(SourceDocument.provenance_class == "SYNTHETIC_DATA").count()
        if synthetic_chunk_count > 0 or synthetic_doc_count > 0:
            report["synthetic_data_status"] = f"SYNTHETIC DATA IS CURRENTLY INGESTED. ({synthetic_chunk_count} chunks, {synthetic_doc_count} docs)"
        else:
            report["synthetic_data_status"] = "NO SYNTHETIC DATA IS CURRENTLY INGESTED."

        session.close()
    except Exception as exc:
        report["database"]["error"] = str(exc)

    # 2. Qdrant Vector Store Inspection
    try:
        vs = VectorStoreService()
        col_name = vs.collection_name
        info = vs.client.get_collection(col_name)
        vconfig = info.config.params.vectors

        dim = getattr(vconfig, "size", None) or (vconfig.get("").size if isinstance(vconfig, dict) else settings.embedding_dimension)
        dist = str(getattr(vconfig, "distance", "Cosine"))

        report["qdrant"] = {
            "collection_name": col_name,
            "connected": True,
            "points_count": info.points_count,
            "vector_dimension": dim,
            "distance_metric": dist,
            "embedding_provider": settings.embedding_provider,
            "embedding_model": settings.embedding_model,
        }
    except Exception as exc:
        report["qdrant"] = {
            "connected": False,
            "error": str(exc),
        }

    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="InsightEngine Knowledge Base Read-Only Inspection")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON format")
    args = parser.parse_args()

    data = run_inspection()

    if args.json:
        print(json.dumps(data, indent=2))
        return

    print("=" * 78)
    print("      INSIGHTENGINE UNIFIED WALMART KNOWLEDGE BASE AUDIT REPORT      ")
    print("=" * 78)
    print(f"PostgreSQL Database Connected: {data['database']['connected']}")
    print(f"Qdrant Vector Store Connected: {data['qdrant'].get('connected', False)}")
    print(f"Qdrant Collection Name:        {data['qdrant'].get('collection_name', 'N/A')}")
    print(f"Qdrant Points Count:           {data['qdrant'].get('points_count', 'N/A'):,}")
    print(f"Vector Dimension:              {data['qdrant'].get('vector_dimension', 'N/A')}")
    print(f"Embedding Model:               {data['qdrant'].get('embedding_model', 'N/A')}")

    print("\n--- INFRASTRUCTURE INVENTORY ---")
    for k, v in data["infrastructure"].items():
        print(f"  {k:30s}: {v:,}")

    print("\n--- STRUCTURED DOMAIN TABLES ---")
    for k, v in data["structured_records"].items():
        print(f"  {k:30s}: {v:,}")

    print("\n--- PROVENANCE BREAKDOWN ---")
    print("  Sources by Provenance:")
    for prov, count in data["provenance"]["sources_by_provenance"].items():
        print(f"    - {prov:24s}: {count:,}")
    print("  Documents by Provenance:")
    for prov, count in data["provenance"]["documents_by_provenance"].items():
        print(f"    - {prov:24s}: {count:,}")
    print("  Document Chunks by Provenance:")
    for prov, count in data["provenance"]["chunks_by_provenance"].items():
        print(f"    - {prov:24s}: {count:,}")

    print("\n--- INGESTION RUNS ---")
    for r in data["ingestion_runs"]:
        print(f"  Run ID:    {r['run_id']}")
        print(f"  Source ID: {r['source_id']}")
        print(f"  Status:    {r['status']}")
        print(f"  Processed: {r['records_processed']:,} chunks")
        print(f"  Created:   {r['chunks_created']:,} chunks")
        print(f"  Completed: {r['completed_at']}")
        print(f"  Error:     {r['error_message']}")

    print("\n" + "=" * 78)
    print(f"SYNTHETIC DATA STATUS: {data['synthetic_data_status']}")
    print("=" * 78)


if __name__ == "__main__":
    main()
