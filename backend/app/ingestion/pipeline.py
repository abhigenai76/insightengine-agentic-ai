"""Optimized Knowledge Base Document Ingestion Pipeline for InsightEngine.

Minimizes Gemini API usage through:
1. Local PDF/TXT text extraction and semantic chunking prior to any API calls.
2. Stable SHA-256 content hashing of all chunks.
3. PostgreSQL deduplication lookups: skips already-indexed chunks and reuses vectors.
4. Intra-document chunk deduplication: duplicate chunk text is embedded only once.
5. Configurable batching for Gemini embedding API requests.
6. Incremental per-batch persistence allowing interrupted ingestion runs to resume seamlessly.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import logger
from app.ingestion.processors.documents import DocumentProcessor, ProcessedChunk, compute_content_hash
from app.ingestion.registry import SourceRegistry, StagedRawSource
from app.models.infrastructure import (
    DocumentChunk,
    IngestionRun,
    Source,
    SourceDocument,
)
from app.services.embeddings import BaseEmbeddingProvider, get_embedding_provider
from app.services.vector_store import VectorStoreService


def sanitize_secret(message: str) -> str:
    """Sanitize secret API keys or credentials from error strings."""
    import re
    if settings.gemini_api_key and settings.gemini_api_key in message:
        message = message.replace(settings.gemini_api_key, "[REDACTED]")
    return re.sub(r"AIzaSy[A-Za-z0-9_-]{10,}", "[REDACTED]", message)


@dataclass
class IngestionMetrics:
    """Detailed audit metrics of an ingestion execution."""

    source_id: str
    document_id: str
    total_chunks: int = 0
    chunks_already_indexed: int = 0
    chunks_reused_from_db: int = 0
    duplicate_chunks_in_doc: int = 0
    chunks_sent_to_gemini: int = 0
    vectors_indexed_qdrant: int = 0
    chunks_persisted_postgres: int = 0
    is_resumed_run: bool = False
    duration_seconds: float = 0.0


class DocumentIngestionPipeline:
    """Orchestrates optimized, idempotent document ingestion with minimal LLM/embedding API calls."""

    def __init__(
        self,
        registry: Optional[SourceRegistry] = None,
        embedding_provider: Optional[BaseEmbeddingProvider] = None,
        vector_store: Optional[VectorStoreService] = None,
        batch_size: Optional[int] = None,
        collection_name: Optional[str] = None,
    ):
        self.registry = registry or SourceRegistry()
        self.embedding_provider = embedding_provider or get_embedding_provider()
        if vector_store:
            self.vector_store = vector_store
        else:
            self.vector_store = VectorStoreService(
                collection_name=collection_name,
                embedding_provider=self.embedding_provider,
            )
        self.batch_size = batch_size or settings.embedding_batch_size or 20

    def ingest_document(
        self,
        source_id: str,
        file_path: Path,
        domain: str,
        document_title: str,
        document_type: str = "DOCUMENT",
        acknowledge_terms: bool = False,
        session: Optional[Session] = None,
        industry: Optional[str] = None,
        collection_name: Optional[str] = None,
    ) -> IngestionMetrics:
        """Run optimized ingestion for a single document file.

        Parameters
        ----------
        source_id : str
            Approved catalog source ID.
        file_path : Path
            Path to the local PDF, HTM, or TXT document file.
        domain : str
            Knowledge domain folder (company, finance, market, etc.).
        document_title : str
            Display title of the document.
        document_type : str
            Document classification (e.g. 10-K, 10-Q, PRESS_RELEASE).
        acknowledge_terms : bool
            Terms agreement flag for sources pending terms review.
        session : Optional[Session]
            Active SQLAlchemy session. If None, resolves from session factory if configured.
        industry : Optional[str]
            Target industry (e.g. 'automotive', 'retail'). Defaults to source entry industry or 'retail'.
        collection_name : Optional[str]
            Target Qdrant collection name. Defaults to active vector store collection.
        """
        start_time = time.monotonic()
        source_entry = self.registry.get_source(source_id)
        doc_id = f"DOC-{source_id}"
        metrics = IngestionMetrics(source_id=source_id, document_id=doc_id)

        if collection_name and self.vector_store.collection_name != collection_name:
            self.vector_store = VectorStoreService(
                collection_name=collection_name,
                embedding_provider=self.embedding_provider,
            )

        resolved_industry = industry or getattr(source_entry, "industry", None) or "retail"

        # 1. Stage raw file immutably (overwrite protected)
        staged = self.registry.stage_raw_file(
            source_id=source_id,
            input_file=file_path,
            domain=domain,
            acknowledge_terms=acknowledge_terms,
        )
        logger.info("Raw file staged at: %s (SHA-256: %s)", staged.raw_file_path, staged.raw_file_sha256)

        # 2. Local extraction and chunking (NO API calls)
        suffix = file_path.suffix.lower()
        if suffix == ".pdf":
            extracted = DocumentProcessor.extract_from_pdf(
                file_path=staged.raw_file_path,
                document_id=doc_id,
                source_id=source_id,
                title=document_title,
                provenance_class=source_entry.provenance_class,
                domain=domain,
                industry=resolved_industry,
            )
        elif suffix in (".htm", ".html"):
            extracted = DocumentProcessor.extract_from_html(
                file_path=staged.raw_file_path,
                document_id=doc_id,
                source_id=source_id,
                title=document_title,
                provenance_class=source_entry.provenance_class,
                domain=domain,
                industry=resolved_industry,
            )
        else:
            extracted = DocumentProcessor.extract_from_text(
                file_path=staged.raw_file_path,
                document_id=doc_id,
                source_id=source_id,
                title=document_title,
                provenance_class=source_entry.provenance_class,
                domain=domain,
                industry=resolved_industry,
            )

        extracted.industry = resolved_industry
        chunks = DocumentProcessor.chunk_document(extracted)
        metrics.total_chunks = len(chunks)
        logger.info("Local processing complete: %d pages, %d chunks generated", extracted.page_count, len(chunks))

        if not chunks:
            metrics.duration_seconds = round(time.monotonic() - start_time, 3)
            return metrics

        # Ensure Qdrant collection is ready
        self.vector_store.ensure_collection(dimension=self.embedding_provider.dimension)

        # 3. Check PostgreSQL for existing chunks and reusable vectors
        current_run: Optional[IngestionRun] = None
        own_session = False
        if session is None and settings.database_url:
            from app.db.session import _require_session_factory
            session = _require_session_factory()()
            own_session = True

        try:
            # Ensure Source and SourceDocument exist in PostgreSQL
            if session:
                self._ensure_source_and_document(
                    session=session,
                    source_entry=source_entry,
                    doc_id=doc_id,
                    document_title=document_title,
                    document_type=document_type,
                    file_format=suffix.replace(".", "").upper(),
                    raw_file_path=str(staged.raw_file_path),
                    raw_file_sha256=staged.raw_file_sha256,
                    page_count=extracted.page_count,
                    domain=domain,
                )

                # 1. Create and commit IngestionRun record at the start of every ingestion
                import uuid
                start_dt = staged.staged_at if isinstance(staged.staged_at, datetime) else datetime.now(timezone.utc)
                current_run = IngestionRun(
                    run_id=f"RUN-{source_id}-{int(time.time())}-{uuid.uuid4().hex[:6]}",
                    source_id=source_id,
                    status="STARTED",
                    raw_file_path=str(staged.raw_file_path),
                    raw_file_sha256=staged.raw_file_sha256,
                    records_processed=0,
                    chunks_created=0,
                    started_at=start_dt,
                    completed_at=None,
                    error_message=None,
                )
                session.add(current_run)
                session.commit()
                logger.info("Created IngestionRun audit record: %s (status=STARTED)", current_run.run_id)

            # Classify chunks against database state
            chunks_to_process = self._classify_and_filter_chunks(
                chunks=chunks,
                doc_id=doc_id,
                session=session,
                metrics=metrics,
            )

            # 4. Ingest remaining chunks in configurable batches with incremental persistence
            if chunks_to_process:
                self._embed_index_and_persist_batches(
                    chunks=chunks_to_process,
                    doc_id=doc_id,
                    document_title=document_title,
                    source_url=source_entry.source_url,
                    session=session,
                    metrics=metrics,
                    current_run=current_run,
                )

            # 5. Record completed IngestionRun audit record
            if session and current_run:
                run_in_db = session.query(IngestionRun).filter_by(run_id=current_run.run_id).first()
                if run_in_db:
                    run_in_db.status = "COMPLETED"
                    run_in_db.records_processed = metrics.total_chunks
                    run_in_db.chunks_created = metrics.chunks_persisted_postgres
                    run_in_db.completed_at = datetime.now(timezone.utc)
                    session.commit()
                    logger.info(
                        "IngestionRun %s marked COMPLETED (processed=%d, created=%d)",
                        run_in_db.run_id,
                        run_in_db.records_processed,
                        run_in_db.chunks_created,
                    )

        except (Exception, KeyboardInterrupt) as exc:
            if session and current_run:
                try:
                    session.rollback()
                    run_in_db = session.query(IngestionRun).filter_by(run_id=current_run.run_id).first()
                    if run_in_db:
                        status_label = "INTERRUPTED" if isinstance(exc, KeyboardInterrupt) else "FAILED"
                        run_in_db.status = status_label
                        raw_err = str(exc) or exc.__class__.__name__
                        run_in_db.error_message = sanitize_secret(raw_err)
                        run_in_db.completed_at = datetime.now(timezone.utc)
                        run_in_db.records_processed = metrics.chunks_already_indexed + metrics.chunks_persisted_postgres
                        run_in_db.chunks_created = metrics.chunks_persisted_postgres
                        session.commit()
                        logger.warning("IngestionRun %s marked %s: %s", run_in_db.run_id, status_label, run_in_db.error_message)
                except Exception as audit_err:
                    logger.warning("Could not persist failure status to IngestionRun: %s", audit_err)
            raise
        finally:
            if own_session and session:
                session.close()

        metrics.duration_seconds = round(time.monotonic() - start_time, 3)
        logger.info(
            "Ingestion finished for %s: %d total, %d skipped, %d reused, %d embedded via Gemini, %d indexed in Qdrant (%.2fs)",
            doc_id,
            metrics.total_chunks,
            metrics.chunks_already_indexed,
            metrics.chunks_reused_from_db,
            metrics.chunks_sent_to_gemini,
            metrics.vectors_indexed_qdrant,
            metrics.duration_seconds,
        )
        return metrics

    def _ensure_source_and_document(
        self,
        session: Session,
        source_entry: any,
        doc_id: str,
        document_title: str,
        document_type: str,
        file_format: str,
        raw_file_path: str,
        raw_file_sha256: str,
        page_count: int,
        domain: str,
    ) -> None:
        """Ensure parent Source and SourceDocument exist before inserting chunks."""
        db_source = session.query(Source).filter_by(source_id=source_entry.source_id).first()
        if not db_source:
            db_source = Source(
                source_id=source_entry.source_id,
                source_name=source_entry.source_name,
                source_type=source_entry.source_type,
                company=source_entry.company,
                dataset_or_document=source_entry.dataset_or_document,
                source_url=source_entry.source_url,
                publisher=source_entry.publisher,
                publication_date=source_entry.publication_date,
                accessed_date=source_entry.accessed_date,
                license_or_usage_notes=source_entry.license_or_usage_notes,
                provenance_class=source_entry.provenance_class,
                description=source_entry.description,
                intended_agents=source_entry.intended_agents,
                status="INGESTED",
            )
            session.add(db_source)

        db_doc = session.query(SourceDocument).filter_by(document_id=doc_id).first()
        if not db_doc:
            db_doc = SourceDocument(
                document_id=doc_id,
                source_id=source_entry.source_id,
                title=document_title,
                document_type=document_type,
                file_format=file_format,
                raw_file_path=raw_file_path,
                raw_file_sha256=raw_file_sha256,
                page_count=page_count,
                publication_date=source_entry.publication_date,
                provenance_class=source_entry.provenance_class,
                domain=domain,
            )
            session.add(db_doc)
        else:
            if db_doc.page_count != page_count and page_count > 0:
                db_doc.page_count = page_count

        session.commit()

    def _classify_and_filter_chunks(
        self,
        chunks: List[ProcessedChunk],
        doc_id: str,
        session: Optional[Session],
        metrics: IngestionMetrics,
    ) -> List[ProcessedChunk]:
        """Classify chunks into already-indexed, reusable, or requiring embedding."""
        if not session:
            return chunks

        # 1. Check for chunks of this document already committed in PostgreSQL (resumed run)
        existing_doc_chunks = (
            session.query(DocumentChunk.chunk_id, DocumentChunk.content_hash, DocumentChunk.vector_id)
            .filter(DocumentChunk.document_id == doc_id)
            .all()
        )
        persisted_chunk_ids: Set[str] = {row[0] for row in existing_doc_chunks}

        if persisted_chunk_ids:
            metrics.is_resumed_run = True
            logger.info("Resuming ingestion for %s: %d chunks already persisted in PostgreSQL", doc_id, len(persisted_chunk_ids))

        unpersisted_chunks = [c for c in chunks if c.chunk_id not in persisted_chunk_ids]
        metrics.chunks_already_indexed = len(chunks) - len(unpersisted_chunks)

        return unpersisted_chunks

    def _embed_index_and_persist_batches(
        self,
        chunks: List[ProcessedChunk],
        doc_id: str,
        document_title: str,
        source_url: str,
        session: Optional[Session],
        metrics: IngestionMetrics,
        current_run: Optional[IngestionRun] = None,
    ) -> None:
        """Embed unembedded chunks in batches, index into Qdrant, and commit to PostgreSQL progressively."""
        # Check database for reusable vectors across other documents by content_hash
        hash_to_vector: Dict[str, List[float]] = {}
        if session:
            candidate_hashes = list({c.content_hash for c in chunks if c.content_hash})
            if candidate_hashes:
                matching_db_chunks = (
                    session.query(DocumentChunk.content_hash, DocumentChunk.vector_id, DocumentChunk.chunk_id)
                    .filter(DocumentChunk.content_hash.in_(candidate_hashes))
                    .filter(DocumentChunk.vector_id.isnot(None))
                    .all()
                )
                chunk_id_by_hash = {row[0]: (row[1] or row[2]) for row in matching_db_chunks if row[0]}
                if chunk_id_by_hash:
                    # Retrieve stored vectors from Qdrant
                    qdrant_vectors = self.vector_store.get_vectors_by_chunk_ids(list(chunk_id_by_hash.values()))
                    for chash, cid in chunk_id_by_hash.items():
                        if cid in qdrant_vectors:
                            hash_to_vector[chash] = qdrant_vectors[cid]

        # Process in batches of configured size
        batch_size = self.batch_size
        for batch_start in range(0, len(chunks), batch_size):
            batch_chunks = chunks[batch_start : batch_start + batch_size]
            batch_vectors: List[List[float]] = []

            # Determine which chunks in this batch already have vectors vs require Gemini call
            chunks_needing_embedding: List[ProcessedChunk] = []
            distinct_texts_to_embed: Dict[str, str] = {}  # content_hash -> text_content

            for c in batch_chunks:
                if c.content_hash in hash_to_vector:
                    metrics.chunks_reused_from_db += 1
                else:
                    if c.content_hash not in distinct_texts_to_embed:
                        distinct_texts_to_embed[c.content_hash] = c.text_content
                    else:
                        metrics.duplicate_chunks_in_doc += 1
                    chunks_needing_embedding.append(c)

            # Call Gemini API ONLY for distinct new content hashes
            if distinct_texts_to_embed:
                hashes_list = list(distinct_texts_to_embed.keys())
                texts_list = [distinct_texts_to_embed[h] for h in hashes_list]

                logger.info(
                    "Calling %s for %d unique chunks (batch %d-%d)",
                    self.embedding_provider.provider_name,
                    len(texts_list),
                    batch_start,
                    batch_start + len(batch_chunks),
                )
                new_embeddings = self.embedding_provider.embed_batch(texts_list, batch_size=len(texts_list))
                metrics.chunks_sent_to_gemini += len(texts_list)

                for chash, vec in zip(hashes_list, new_embeddings):
                    hash_to_vector[chash] = vec

            # Assemble vectors for this batch
            for c in batch_chunks:
                batch_vectors.append(hash_to_vector[c.content_hash])

            # Index into Qdrant
            indexed = self.vector_store.index_chunks(
                chunks=batch_chunks,
                embeddings=batch_vectors,
                document_titles={doc_id: document_title},
                source_urls={batch_chunks[0].source_id: source_url} if batch_chunks else None,
            )
            metrics.vectors_indexed_qdrant += indexed

            # Persist batch to PostgreSQL and commit immediately
            if session:
                for c in batch_chunks:
                    db_chunk = DocumentChunk(
                        chunk_id=c.chunk_id,
                        document_id=c.document_id,
                        source_id=c.source_id,
                        chunk_index=c.chunk_index,
                        page_number=c.page_number,
                        text_content=c.text_content,
                        token_count=c.token_count,
                        vector_id=c.chunk_id,
                        content_hash=c.content_hash,
                        provenance_class=c.provenance_class,
                        domain=c.domain,
                        industry=getattr(c, "industry", "retail"),
                    )
                    session.add(db_chunk)

                metrics.chunks_persisted_postgres += len(batch_chunks)

                if current_run:
                    run_in_db = session.query(IngestionRun).filter_by(run_id=current_run.run_id).first()
                    if run_in_db:
                        run_in_db.status = "IN_PROGRESS"
                        run_in_db.records_processed = metrics.chunks_already_indexed + metrics.chunks_persisted_postgres
                        run_in_db.chunks_created = metrics.chunks_persisted_postgres

                session.commit()
                logger.debug("Committed batch of %d chunks to PostgreSQL", len(batch_chunks))
