"""Knowledge-Base Infrastructure ORM models for InsightEngine.

Tier B Tables:
- sources: Master catalogue of approved public sources
- source_documents: Physical/logical documents ingested from approved sources
- document_chunks: Text chunks extracted from documents, embedded in Qdrant
- provenance_records: Fine-grained lineage records for claims and entities
- ingestion_runs: Audit log for ingestion pipeline executions

All models inherit from Base (app.db.base.Base).
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Source(Base):
    """Approved external public data source catalog record."""

    __tablename__ = "sources"

    source_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    source_name: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[str] = mapped_column(String(100), nullable=False)
    company: Mapped[str] = mapped_column(String(100), nullable=False)
    dataset_or_document: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    publisher: Mapped[str] = mapped_column(String(255), nullable=False)
    publication_date: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    accessed_date: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    license_or_usage_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    provenance_class: Mapped[str] = mapped_column(String(50), nullable=False)
    industry: Mapped[str] = mapped_column(String(50), nullable=False, default="retail")
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    intended_agents: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="APPROVED_NOT_YET_INGESTED")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now, nullable=False)

    documents: Mapped[List[SourceDocument]] = relationship("SourceDocument", back_populates="source", cascade="all, delete-orphan")
    ingestion_runs: Mapped[List[IngestionRun]] = relationship("IngestionRun", back_populates="source", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_sources_status", "status"),
        Index("ix_sources_provenance_class", "provenance_class"),
        Index("ix_sources_industry", "industry"),
    )


class SourceDocument(Base):
    """A document file or structured publication ingested from an approved source."""

    __tablename__ = "source_documents"

    document_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(100), ForeignKey("sources.source_id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    document_type: Mapped[str] = mapped_column(String(100), nullable=False)  # 10-K, 10-Q, PRESS_RELEASE, ESG_REPORT, etc.
    file_format: Mapped[str] = mapped_column(String(20), nullable=False)    # PDF, TXT, CSV, JSON
    raw_file_path: Mapped[str] = mapped_column(Text, nullable=False)
    raw_file_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    page_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    publication_date: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    covered_period_start: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    covered_period_end: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    provenance_class: Mapped[str] = mapped_column(String(50), nullable=False)
    domain: Mapped[str] = mapped_column(String(50), nullable=False)  # company, finance, sales, products, customers, market, competitors
    industry: Mapped[str] = mapped_column(String(50), nullable=False, default="retail")
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    source: Mapped[Source] = relationship("Source", back_populates="documents")
    chunks: Mapped[List[DocumentChunk]] = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_source_documents_source_id", "source_id"),
        Index("ix_source_documents_domain", "domain"),
        Index("ix_source_documents_provenance_class", "provenance_class"),
        Index("ix_source_documents_industry", "industry"),
    )


class DocumentChunk(Base):
    """Text chunk extracted from an ingested document, indexed into Qdrant for semantic search."""

    __tablename__ = "document_chunks"

    chunk_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    document_id: Mapped[str] = mapped_column(String(100), ForeignKey("source_documents.document_id", ondelete="CASCADE"), nullable=False)
    source_id: Mapped[str] = mapped_column(String(100), ForeignKey("sources.source_id", ondelete="CASCADE"), nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    page_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    text_content: Mapped[str] = mapped_column(Text, nullable=False)
    token_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    vector_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    content_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    provenance_class: Mapped[str] = mapped_column(String(50), nullable=False)
    domain: Mapped[str] = mapped_column(String(50), nullable=False)
    industry: Mapped[str] = mapped_column(String(50), nullable=False, default="retail")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    document: Mapped[SourceDocument] = relationship("SourceDocument", back_populates="chunks")

    __table_args__ = (
        Index("ix_document_chunks_doc_idx", "document_id", "chunk_index"),
        Index("ix_document_chunks_source_id", "source_id"),
        Index("ix_document_chunks_domain", "domain"),
        Index("ix_document_chunks_vector_id", "vector_id"),
        Index("ix_document_chunks_content_hash", "content_hash"),
        Index("ix_document_chunks_industry", "industry"),
    )


class IngestionRun(Base):
    """Audit log of an ingestion run."""

    __tablename__ = "ingestion_runs"

    run_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(100), ForeignKey("sources.source_id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False)  # STARTED, COMPLETED, FAILED
    raw_file_path: Mapped[str] = mapped_column(Text, nullable=False)
    raw_file_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    records_processed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    chunks_created: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    source: Mapped[Source] = relationship("Source", back_populates="ingestion_runs")

    __table_args__ = (
        Index("ix_ingestion_runs_source_id", "source_id"),
        Index("ix_ingestion_runs_status", "status"),
    )


class ProvenanceRecord(Base):
    """Granular lineage record linking any structured entity to its source and provenance class."""

    __tablename__ = "provenance_records"

    record_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    entity_table: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(100), nullable=False)
    source_id: Mapped[str] = mapped_column(String(100), ForeignKey("sources.source_id", ondelete="CASCADE"), nullable=False)
    provenance_class: Mapped[str] = mapped_column(String(50), nullable=False)
    is_current_internal_data: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    historical_scope_label: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    derivation_formula: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    input_source_ids: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Additive derived metric fields for airline & cross-domain deterministic analytics
    record_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    entity_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    metric_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    derived_value: Mapped[Optional[Decimal]] = mapped_column(Numeric(15, 4), nullable=True)
    unit: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    calculation_formula: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    input_record_ids: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    source_lineage: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    __table_args__ = (
        Index("ix_provenance_records_entity", "entity_table", "entity_id"),
        Index("ix_provenance_records_source_id", "source_id"),
        Index("ix_provenance_records_class", "provenance_class"),
        Index("ix_provenance_records_metric_name", "metric_name"),
        Index("ix_provenance_records_entity_type_id", "entity_type", "entity_id"),
    )
