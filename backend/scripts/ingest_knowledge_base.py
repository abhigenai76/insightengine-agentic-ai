"""Knowledge Base Ingestion CLI for InsightEngine.

Stages approved public source files, extracts text, normalizes data,
generates embeddings (via configured provider, e.g. Gemini), indexes vectors
into Qdrant, and records canonical metadata in PostgreSQL.

Usage:
    python backend/scripts/ingest_knowledge_base.py --source-id WMT-SEC-10K-FY2024 --file-path data/raw/company/wmt-20240131.txt --domain company
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Add backend to sys.path
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(_PROJECT_ROOT / "backend"))

from app.core.config import settings
from app.core.logging import configure_logging, logger
from app.ingestion.processors.documents import DocumentProcessor
from app.ingestion.processors.structured import StructuredDataProcessor
from app.ingestion.registry import SourceRegistry
from app.models.infrastructure import (
    DocumentChunk,
    IngestionRun,
    ProvenanceRecord,
    Source,
    SourceDocument,
)
from app.services.embeddings import get_embedding_provider
from app.services.vector_store import VectorStoreService


from app.ingestion.pipeline import DocumentIngestionPipeline


def ingest_document_source(
    source_id: str,
    file_path: Path,
    domain: str,
    document_title: str,
    document_type: str = "DOCUMENT",
    acknowledge_terms: bool = False,
) -> None:
    """Run optimized ingestion pipeline for a document file (PDF or TXT)."""
    configure_logging()
    pipeline = DocumentIngestionPipeline()
    metrics = pipeline.ingest_document(
        source_id=source_id,
        file_path=file_path,
        domain=domain,
        document_title=document_title,
        document_type=document_type,
        acknowledge_terms=acknowledge_terms,
    )
    logger.info(
        "Ingestion completed: %d chunks total, %d embedded via Gemini, %d reused, %d skipped, %d indexed in Qdrant (%.2fs)",
        metrics.total_chunks,
        metrics.chunks_sent_to_gemini,
        metrics.chunks_reused_from_db,
        metrics.chunks_already_indexed,
        metrics.vectors_indexed_qdrant,
        metrics.duration_seconds,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="InsightEngine Knowledge Base Ingestion CLI")
    parser.add_argument("--source-id", required=True, help="Registered source_id from source_catalog.csv")
    parser.add_argument("--file-path", required=True, type=Path, help="Path to input source file")
    parser.add_argument("--domain", required=True, choices=["company", "finance", "sales", "products", "customers", "market", "competitors"])
    parser.add_argument("--title", default="Untitled Document", help="Human-readable document title")
    parser.add_argument("--document-type", default="DOCUMENT", help="Document type (e.g. 10-K, PRESS_RELEASE)")
    parser.add_argument("--acknowledge-terms", action="store_true", help="Acknowledge terms for PENDING_TERMS_REVIEW sources")

    args = parser.parse_args()
    ingest_document_source(
        source_id=args.source_id,
        file_path=args.file_path,
        domain=args.domain,
        document_title=args.title,
        document_type=args.document_type,
        acknowledge_terms=args.acknowledge_terms,
    )


if __name__ == "__main__":
    main()
