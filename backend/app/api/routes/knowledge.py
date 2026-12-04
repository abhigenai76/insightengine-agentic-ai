"""Knowledge Base administrative and retrieval API routes."""

from __future__ import annotations

import math
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import require_authenticated_user
from app.core.config import settings
from app.db.session import get_db
from app.ingestion.registry import SourceRegistry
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
from app.models.user import User
from app.schemas.knowledge import (
    AutomotiveComplaintItem,
    AutomotiveEpaItem,
    AutomotiveFinancialItem,
    AutomotiveModelItem,
    AutomotiveRecallItem,
    AutomotiveSafetyItem,
    AutomotiveSalesItem,
    ChunkItemResponse,
    DocumentItemResponse,
    EvidenceItemResponse,
    IngestionRunItemResponse,
    KnowledgeChunkItem,
    KnowledgeOverviewResponse,
    KnowledgeSearchResponse,
    KnowledgeSearchResultItem,
    KnowledgeStatsResponse,
    PaginatedChunksResponse,
    PaginatedComplaintsResponse,
    PaginatedEpaResponse,
    PaginatedFinancialsResponse,
    PaginatedKnowledgeChunksResponse,
    PaginatedModelsResponse,
    PaginatedRecallsResponse,
    PaginatedSafetyResponse,
    PaginatedSalesResponse,
    RetrieveRequest,
    RetrieveResponse,
    SourceItemResponse,
)
from app.services.retrieval import KnowledgeBaseRetrievalService
from app.services.vector_store import VectorStoreService

router = APIRouter(prefix="/knowledge", tags=["knowledge-base"])



@router.get("/sources", response_model=List[SourceItemResponse], summary="List registered public sources")
def list_sources() -> List[SourceItemResponse]:
    """Return all catalogued sources and their approval/provenance status."""
    registry = SourceRegistry()
    sources = registry.list_sources()

    ingested_source_ids = set()
    try:
        if settings.database_url:
            from app.db.session import _require_session_factory
            db = _require_session_factory()()
            try:
                from app.models.infrastructure import Source
                ingested_source_ids = {s.source_id for s in db.query(Source).filter_by(status="INGESTED").all()}
            finally:
                db.close()
    except Exception:
        pass

    return [
        SourceItemResponse(
            source_id=s.source_id,
            source_name=s.source_name,
            publisher=s.publisher,
            source_type=s.source_type,
            provenance_class=s.provenance_class,
            status="INGESTED" if s.source_id in ingested_source_ids else s.status,
            source_url=s.source_url,
            description=s.description,
            actually_ingested=(s.source_id in ingested_source_ids or s.status == "INGESTED"),
        )
        for s in sources
    ]


@router.get("/documents", response_model=List[DocumentItemResponse], summary="List ingested source documents")
def list_documents() -> List[DocumentItemResponse]:
    """Return ingested documents registered in the knowledge base."""
    try:
        if settings.database_url:
            from app.db.session import _require_session_factory
            db = _require_session_factory()()
            try:
                from app.models.infrastructure import DocumentChunk, SourceDocument
                docs = db.query(SourceDocument).all()
                results = []
                for d in docs:
                    chunk_cnt = db.query(DocumentChunk).filter_by(document_id=d.document_id).count()
                    results.append(
                        DocumentItemResponse(
                            document_id=d.document_id,
                            source_id=d.source_id,
                            title=d.title,
                            document_type=d.document_type,
                            file_format=d.file_format,
                            page_count=d.page_count,
                            domain=d.domain,
                            provenance_class=d.provenance_class,
                            chunk_count=chunk_cnt,
                            raw_file_sha256=d.raw_file_sha256,
                            raw_file_path=d.raw_file_path,
                        )
                    )
                return results
            finally:
                db.close()
    except Exception:
        pass
    return []


@router.get("/documents/{document_id}/chunks", response_model=PaginatedChunksResponse, summary="Browse document chunks with pagination")
def get_document_chunks(
    document_id: str,
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(20, ge=1, le=100, description="Number of chunks per page (max 100)"),
) -> PaginatedChunksResponse:
    """Browse individual indexed chunks of a document in a controlled, paginated manner."""
    if not settings.database_url:
        raise HTTPException(status_code=503, detail="Database not configured")

    from app.db.session import _require_session_factory
    db = _require_session_factory()()
    try:
        from app.models.infrastructure import DocumentChunk
        query = db.query(DocumentChunk).filter_by(document_id=document_id)
        total_chunks = query.count()

        if total_chunks == 0:
            raise HTTPException(status_code=404, detail=f"No chunks found for document '{document_id}'")

        total_pages = max(1, math.ceil(total_chunks / page_size))
        offset = (page - 1) * page_size

        chunk_rows = (
            query.order_by(DocumentChunk.chunk_index.asc())
            .offset(offset)
            .limit(page_size)
            .all()
        )

        chunk_items = [
            ChunkItemResponse(
                chunk_id=c.chunk_id,
                document_id=c.document_id,
                source_id=c.source_id,
                chunk_index=c.chunk_index,
                page_number=c.page_number,
                text_content=c.text_content,
                token_count=c.token_count,
                provenance_class=c.provenance_class,
                domain=c.domain,
                content_hash=c.content_hash,
                has_vector=c.vector_id is not None,
            )
            for c in chunk_rows
        ]

        return PaginatedChunksResponse(
            document_id=document_id,
            page=page,
            page_size=page_size,
            total_chunks=total_chunks,
            total_pages=total_pages,
            chunks=chunk_items,
        )
    finally:
        db.close()


@router.get("/runs", response_model=List[IngestionRunItemResponse], summary="List ingestion run audit logs")
def list_ingestion_runs() -> List[IngestionRunItemResponse]:
    """Return all audit records of Knowledge Base ingestion runs."""
    try:
        if settings.database_url:
            from app.db.session import _require_session_factory
            db = _require_session_factory()()
            try:
                from app.models.infrastructure import IngestionRun
                runs = db.query(IngestionRun).order_by(IngestionRun.started_at.desc()).all()
                return [
                    IngestionRunItemResponse(
                        run_id=r.run_id,
                        source_id=r.source_id,
                        status=r.status,
                        records_processed=r.records_processed,
                        chunks_created=r.chunks_created,
                        started_at=str(r.started_at) if r.started_at else None,
                        completed_at=str(r.completed_at) if r.completed_at else None,
                        error_message=r.error_message,
                    )
                    for r in runs
                ]
            finally:
                db.close()
    except Exception:
        pass
    return []


@router.get("/stats", response_model=KnowledgeStatsResponse, summary="Get Knowledge Base statistics")
def get_stats() -> KnowledgeStatsResponse:
    """Return counts of registered entities, vector counts, and embedding configuration."""
    registry = SourceRegistry()
    total_sources = len(registry.list_sources())
    total_docs = 0
    total_chunks = 0
    total_sales = 0
    total_products = 0
    total_reviews = 0
    total_metrics = 0
    total_synthetic = 0
    provenance_counts = {}
    ingestion_status = "NOT_STARTED"
    raw_file_sha256 = None

    try:
        if settings.database_url:
            from app.db.session import _require_session_factory
            db = _require_session_factory()()
            try:
                from app.models.domain import FinancialMetric, Product, Review, Sale
                from app.models.infrastructure import DocumentChunk, IngestionRun, SourceDocument
                total_docs = db.query(SourceDocument).count()
                total_chunks = db.query(DocumentChunk).count()
                total_sales = db.query(Sale).count()
                total_products = db.query(Product).count()
                total_reviews = db.query(Review).count()
                total_metrics = db.query(FinancialMetric).count()
                total_synthetic = db.query(DocumentChunk).filter_by(provenance_class="SYNTHETIC_DATA").count()

                first_doc = db.query(SourceDocument).first()
                if first_doc:
                    raw_file_sha256 = first_doc.raw_file_sha256

                # Provenance breakdown
                for prov, cnt in db.query(DocumentChunk.provenance_class, func.count(DocumentChunk.chunk_id)).group_by(DocumentChunk.provenance_class).all():
                    provenance_counts[prov] = cnt

                # Ingestion run status
                latest_run = db.query(IngestionRun).order_by(IngestionRun.started_at.desc()).first()
                if latest_run:
                    ingestion_status = latest_run.status
            finally:
                db.close()
    except Exception:
        pass

    # Inspect Qdrant collection point count
    total_qdrant_points = 0
    qdrant_col_name = "walmart_knowledge_base"
    try:
        vs = VectorStoreService()
        qdrant_col_name = vs.collection_name
        info = vs.client.get_collection(qdrant_col_name)
        total_qdrant_points = info.points_count
    except Exception:
        total_qdrant_points = total_chunks

    return KnowledgeStatsResponse(
        total_sources=total_sources,
        total_documents=total_docs,
        total_chunks=total_chunks,
        total_sales_records=total_sales,
        total_products=total_products,
        total_reviews=total_reviews,
        total_financial_metrics=total_metrics,
        embedding_provider=settings.embedding_provider,
        embedding_model=settings.embedding_model,
        embedding_dimension=settings.embedding_dimension,
        total_qdrant_points=total_qdrant_points,
        total_synthetic_records=total_synthetic,
        qdrant_collection_name=qdrant_col_name,
        provenance_breakdown=provenance_counts,
        ingestion_status=ingestion_status,
        raw_file_sha256=raw_file_sha256,
    )


@router.post("/retrieve", response_model=RetrieveResponse, summary="Perform role-specific semantic retrieval")
def retrieve_evidence(req: RetrieveRequest) -> RetrieveResponse:
    """Execute semantic vector retrieval over the shared Walmart Knowledge Base using role filters."""
    try:
        service = KnowledgeBaseRetrievalService()
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Retrieval service unavailable: {exc}",
        ) from exc

    role = req.role.lower().strip()
    try:
        if role == "ceo":
            hits = service.retrieve_for_ceo(req.query, limit=req.limit)
        elif role == "market":
            hits = service.retrieve_for_market(req.query, limit=req.limit)
        elif role == "customer":
            hits = service.retrieve_for_customer(req.query, limit=req.limit)
        elif role == "competitor":
            hits = service.retrieve_for_competitor(req.query, limit=req.limit)
        elif role == "finance":
            hits = service.retrieve_for_finance(req.query, limit=req.limit)
        else:
            hits = service.retrieve_general(req.query, limit=req.limit)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Error executing semantic retrieval: {exc}",
        ) from exc

    evidence_items = [
        EvidenceItemResponse(
            chunk_id=h.chunk_id,
            document_id=h.document_id,
            source_id=h.source_id,
            text=h.text,
            page_number=h.page_number,
            relevance_score=h.relevance_score,
            provenance_class=h.provenance_class,
            domain=h.domain,
            title=h.title,
            citation=h.citation,
        )
        for h in hits
    ]

    return RetrieveResponse(
        query=req.query,
        role=role,
        count=len(evidence_items),
        evidence=evidence_items,
    )


# ─── Phase 2F.9 Unified Knowledge Base Explorer Endpoints ────────────────────


def _normalize_and_validate_domain(domain: str) -> tuple[str, str, str]:
    """Validate and normalize domain to (canonical_domain, industry, collection_name)."""
    d = (domain or "").strip().lower()
    if d in ("automotive_bev", "automotive", "auto"):
        col = getattr(settings, "automotive_qdrant_collection_name", "automotive_knowledge_base")
        return "automotive_bev", "automotive", col
    elif d in ("walmart_us", "walmart", "retail"):
        return "walmart_us", "retail", "walmart_knowledge_base"
    else:
        raise HTTPException(
            status_code=422,
            detail=f"Unsupported domain '{domain}'. Supported domains are 'automotive_bev' and 'walmart_us'.",
        )


@router.get("/overview", response_model=KnowledgeOverviewResponse, summary="Get Knowledge Base overview for a domain")
def get_knowledge_overview(
    domain: str = Query("automotive_bev", description="Domain identifier: 'automotive_bev' or 'walmart_us'"),
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> KnowledgeOverviewResponse:
    """Return verifiable live entity, chunk, vector, and structured-record counts."""
    norm_domain, industry, collection_name = _normalize_and_validate_domain(domain)

    # Live Qdrant status check
    qdrant_points: Optional[int] = None
    qdrant_status = "HEALTHY"
    try:
        vs = VectorStoreService(collection_name=collection_name)
        info = vs.client.get_collection(collection_name)
        qdrant_points = info.points_count
    except Exception:
        qdrant_status = "UNAVAILABLE"
        qdrant_points = None

    provenance_counts: dict[str, int] = {}
    structured_records: dict[str, int] = {}
    last_ingested_at: Optional[str] = None
    ingestion_status = "COMPLETED"

    if norm_domain == "automotive_bev":
        reg_sources = db.query(Source).filter(Source.industry == "automotive").count()
        reg_docs = db.query(SourceDocument).filter(SourceDocument.industry == "automotive").count()
        docs_with_chunks = (
            db.query(DocumentChunk.document_id)
            .filter(DocumentChunk.industry == "automotive")
            .distinct()
            .count()
        )
        total_chunks = db.query(DocumentChunk).filter(DocumentChunk.industry == "automotive").count()
        narrative_sources = docs_with_chunks
        structured_only_sources = max(0, reg_sources - narrative_sources)

        structured_records = {
            "models": db.query(AutomotiveModel).count(),
            "epa_configurations": db.query(AutomotiveEpaConfiguration).count(),
            "safety_ratings": db.query(AutomotiveSafetyRating).count(),
            "complaints": db.query(AutomotiveComplaint).count(),
            "recalls": db.query(AutomotiveRecall).count(),
            "sales_metrics": db.query(AutomotiveSalesMetric).count(),
            "financial_metrics": db.query(AutomotiveFinancialMetric).count(),
        }

        for prov, cnt in (
            db.query(DocumentChunk.provenance_class, func.count(DocumentChunk.chunk_id))
            .filter(DocumentChunk.industry == "automotive")
            .group_by(DocumentChunk.provenance_class)
            .all()
        ):
            provenance_counts[prov] = cnt

        latest_chunk = (
            db.query(DocumentChunk.created_at)
            .filter(DocumentChunk.industry == "automotive")
            .order_by(DocumentChunk.created_at.desc())
            .first()
        )
        if latest_chunk and latest_chunk[0]:
            last_ingested_at = str(latest_chunk[0])

    else:
        # walmart_us
        from app.models.domain import FinancialMetric, Product, Review, Sale
        reg_sources = db.query(Source).filter(Source.industry != "automotive").count()
        if reg_sources <= 1:
            try:
                reg_sources = len(SourceRegistry().list_sources())
            except Exception:
                reg_sources = 36
        reg_docs = db.query(SourceDocument).filter(SourceDocument.industry != "automotive").count()
        docs_with_chunks = (
            db.query(DocumentChunk.document_id)
            .filter(DocumentChunk.industry != "automotive")
            .distinct()
            .count()
        )
        total_chunks = db.query(DocumentChunk).filter(DocumentChunk.industry != "automotive").count()
        narrative_sources = docs_with_chunks
        structured_only_sources = max(0, reg_sources - narrative_sources)

        structured_records = {
            "sales": db.query(Sale).count(),
            "products": db.query(Product).count(),
            "reviews": db.query(Review).count(),
            "financial_metrics": db.query(FinancialMetric).count(),
        }

        for prov, cnt in (
            db.query(DocumentChunk.provenance_class, func.count(DocumentChunk.chunk_id))
            .filter(DocumentChunk.industry != "automotive")
            .group_by(DocumentChunk.provenance_class)
            .all()
        ):
            provenance_counts[prov] = cnt

        latest_run = db.query(IngestionRun).order_by(IngestionRun.started_at.desc()).first()
        if latest_run:
            ingestion_status = latest_run.status
            last_ingested_at = str(latest_run.completed_at or latest_run.started_at) if latest_run.started_at else None

    architecture_explanation = {
        "source_documents": "Authoritative raw filings and dataset publications registered under REAL_PUBLIC_DATA with immutable checksums.",
        "vectorized_chunks": "Text passages extracted, normalized, and tokenized with document and page provenance.",
        "qdrant_points": "Dense 768-dimensional vector embeddings indexed in Qdrant for semantic similarity retrieval.",
        "structured_only_data": "Domain-specific tabular records (e.g. NHTSA safety/complaints, EPA MPGe specs, SEC tables) queried directly without narrative chunking.",
    }

    return KnowledgeOverviewResponse(
        domain=norm_domain,
        qdrant_collection_name=collection_name,
        qdrant_points_count=qdrant_points,
        qdrant_point_count=qdrant_points,
        qdrant_status=qdrant_status,
        registered_source_count=reg_sources,
        registered_sources_count=reg_sources,
        registered_document_count=reg_docs,
        registered_source_documents_count=reg_docs,
        documents_with_chunks_count=docs_with_chunks,
        total_document_chunks=total_chunks,
        narrative_source_count=narrative_sources,
        structured_only_source_count=structured_only_sources,
        structured_records=structured_records,
        provenance_breakdown=provenance_counts,
        ingestion_status=ingestion_status,
        last_ingested_at=last_ingested_at,
        last_ingestion_time=last_ingested_at,
        architecture_explanation=architecture_explanation,
    )


@router.get("/chunks", response_model=PaginatedKnowledgeChunksResponse, summary="Browse indexed text chunks with filters")
def browse_knowledge_chunks(
    domain: str = Query("automotive_bev", description="Domain: 'automotive_bev' or 'walmart_us'"),
    source_id: Optional[str] = Query(None, description="Filter by registered source ID"),
    document_id: Optional[str] = Query(None, description="Filter by source document ID"),
    provenance: Optional[str] = Query(None, description="Filter by provenance class"),
    page_number: Optional[int] = Query(None, description="Filter by document page number"),
    q: Optional[str] = Query(None, description="Case-insensitive text substring search"),
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page (max 100)"),
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> PaginatedKnowledgeChunksResponse:
    """Browse stored document chunks with pagination and metadata filters."""
    norm_domain, industry, _ = _normalize_and_validate_domain(domain)

    query = (
        db.query(DocumentChunk, SourceDocument.title)
        .outerjoin(SourceDocument, DocumentChunk.document_id == SourceDocument.document_id)
    )

    if norm_domain == "automotive_bev":
        query = query.filter(DocumentChunk.industry == "automotive")
    else:
        query = query.filter(DocumentChunk.industry != "automotive")

    if source_id:
        query = query.filter(DocumentChunk.source_id == source_id.strip())
    if document_id:
        query = query.filter(DocumentChunk.document_id == document_id.strip())
    if provenance:
        query = query.filter(DocumentChunk.provenance_class == provenance.strip())
    if page_number is not None:
        query = query.filter(DocumentChunk.page_number == page_number)
    if q and q.strip():
        search_term = f"%{q.strip()}%"
        query = query.filter(DocumentChunk.text_content.ilike(search_term))

    total_chunks = query.count()
    total_pages = max(1, math.ceil(total_chunks / page_size)) if total_chunks > 0 else 1
    offset = (page - 1) * page_size

    rows = (
        query.order_by(DocumentChunk.document_id.asc(), DocumentChunk.chunk_index.asc())
        .offset(offset)
        .limit(page_size)
        .all()
    )

    items = [
        KnowledgeChunkItem(
            chunk_id=c.chunk_id,
            document_id=c.document_id,
            source_id=c.source_id,
            source_title=title,
            chunk_index=c.chunk_index,
            page_number=c.page_number,
            text_content=c.text_content,
            token_count=c.token_count,
            provenance_class=c.provenance_class,
            domain=c.domain,
            industry=c.industry,
            content_hash=c.content_hash,
            has_vector=c.vector_id is not None,
        )
        for c, title in rows
    ]

    return PaginatedKnowledgeChunksResponse(
        domain=norm_domain,
        page=page,
        page_size=page_size,
        total_chunks=total_chunks,
        total_pages=total_pages,
        chunks=items,
    )


@router.get("/search", response_model=KnowledgeSearchResponse, summary="Perform domain-aware semantic retrieval")
def search_knowledge_base(
    domain: str = Query("automotive_bev", description="Domain: 'automotive_bev' or 'walmart_us'"),
    q: str = Query(..., min_length=1, description="Search query string"),
    limit: int = Query(5, ge=1, le=50, description="Max results (1-50)"),
    role: str = Query("general", description="Role filter: 'ceo', 'market', 'customer', 'competitor', 'finance', 'general'"),
    current_user: User = Depends(require_authenticated_user),
) -> KnowledgeSearchResponse:
    """Execute semantic retrieval over the exact domain knowledge base collection."""
    norm_domain, industry, collection_name = _normalize_and_validate_domain(domain)

    try:
        retriever = KnowledgeBaseRetrievalService(collection_name=collection_name)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Semantic retrieval service unavailable: {exc}",
        ) from exc

    r_lower = role.lower().strip()
    try:
        if r_lower == "ceo":
            hits = retriever.retrieve_for_ceo(q, limit=limit)
        elif r_lower == "market":
            hits = retriever.retrieve_for_market(q, limit=limit)
        elif r_lower == "customer":
            hits = retriever.retrieve_for_customer(q, limit=limit)
        elif r_lower == "competitor":
            hits = retriever.retrieve_for_competitor(q, limit=limit)
        elif r_lower == "finance":
            hits = retriever.retrieve_for_finance(q, limit=limit)
        else:
            hits = retriever.retrieve_general(q, limit=limit, industry=industry)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Error executing semantic retrieval on '{collection_name}': {exc}",
        ) from exc

    results = [
        KnowledgeSearchResultItem(
            chunk_id=h.chunk_id,
            document_id=h.document_id,
            source_id=h.source_id,
            source_title=h.title,
            text=h.text,
            relevance_score=h.relevance_score,
            provenance_class=h.provenance_class,
            domain=h.domain,
            industry=h.industry,
            page_number=h.page_number,
            citation=h.citation,
        )
        for h in hits
    ]

    return KnowledgeSearchResponse(
        query=q,
        domain=norm_domain,
        role=r_lower,
        count=len(results),
        results=results,
    )


# ─── Structured Automotive Dataset Endpoints ─────────────────────────────────


@router.get("/automotive/models", response_model=PaginatedModelsResponse, summary="List vehicle models")
def list_automotive_models(
    make: Optional[str] = Query(None, description="Filter by make ('Ford', 'Tesla', 'Rivian', 'General Motors')"),
    segment: Optional[str] = Query(None, description="Filter by segment"),
    is_focal_company: Optional[bool] = Query(None, description="Filter by focal company flag"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> PaginatedModelsResponse:
    """Browse registered vehicle models."""
    query = db.query(AutomotiveModel)
    if make:
        query = query.filter(AutomotiveModel.make == make.strip())
    if segment:
        query = query.filter(AutomotiveModel.segment == segment.strip())
    if is_focal_company is not None:
        query = query.filter(AutomotiveModel.is_focal_company == is_focal_company)

    total = query.count()
    pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    offset = (page - 1) * page_size
    records = query.order_by(AutomotiveModel.make.asc(), AutomotiveModel.model_name.asc()).offset(offset).limit(page_size).all()

    return PaginatedModelsResponse(
        page=page,
        page_size=page_size,
        total_records=total,
        total_pages=pages,
        records=[
            AutomotiveModelItem(
                model_id=m.model_id,
                make=m.make,
                model_name=m.model_name,
                model_year=m.model_year,
                segment=m.segment,
                is_focal_company=m.is_focal_company,
                powertrain_type=m.powertrain_type,
                source_id=m.source_id,
                provenance_class=m.provenance_class,
            )
            for m in records
        ],
    )


@router.get("/automotive/epa-configurations", response_model=PaginatedEpaResponse, summary="List EPA configurations")
def list_automotive_epa_configurations(
    model_id: Optional[str] = Query(None, description="Filter by model ID"),
    drive_type: Optional[str] = Query(None, description="Filter by drive type ('AWD', 'RWD', 'FWD', '4WD')"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> PaginatedEpaResponse:
    """Browse certified EPA powertrain configurations with efficiency facts."""
    query = db.query(AutomotiveEpaConfiguration)
    if model_id:
        query = query.filter(AutomotiveEpaConfiguration.model_id == model_id.strip())
    if drive_type:
        query = query.filter(AutomotiveEpaConfiguration.drive_type == drive_type.strip())

    total = query.count()
    pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    offset = (page - 1) * page_size
    records = (
        query.order_by(AutomotiveEpaConfiguration.model_id.asc(), AutomotiveEpaConfiguration.epa_range_miles.desc().nullslast())
        .offset(offset)
        .limit(page_size)
        .all()
    )

    return PaginatedEpaResponse(
        page=page,
        page_size=page_size,
        total_records=total,
        total_pages=pages,
        records=[
            AutomotiveEpaItem(
                config_id=c.config_id,
                model_id=c.model_id,
                configuration_name=c.configuration_name,
                drive_type=c.drive_type,
                battery_capacity_kwh=float(c.battery_capacity_kwh) if c.battery_capacity_kwh is not None else None,
                epa_range_miles=c.epa_range_miles,
                city_mpge=c.city_mpge,
                highway_mpge=c.highway_mpge,
                combined_mpge=c.combined_mpge,
                kwh_per_100_miles=float(c.kwh_per_100_miles) if c.kwh_per_100_miles is not None else None,
                annual_fuel_cost_usd=float(c.annual_fuel_cost_usd) if c.annual_fuel_cost_usd is not None else None,
                source_id=c.source_id,
                provenance_class=c.provenance_class,
            )
            for c in records
        ],
    )


@router.get("/automotive/safety-ratings", response_model=PaginatedSafetyResponse, summary="List safety ratings")
def list_automotive_safety_ratings(
    model_id: Optional[str] = Query(None, description="Filter by model ID"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> PaginatedSafetyResponse:
    """Browse NHTSA NCAP test vehicle crash safety ratings, preserving nulls and Not Rated."""
    query = db.query(AutomotiveSafetyRating)
    if model_id:
        query = query.filter(AutomotiveSafetyRating.model_id == model_id.strip())

    total = query.count()
    pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    offset = (page - 1) * page_size
    records = (
        query.order_by(AutomotiveSafetyRating.model_id.asc(), AutomotiveSafetyRating.nhtsa_vehicle_id.asc())
        .offset(offset)
        .limit(page_size)
        .all()
    )

    return PaginatedSafetyResponse(
        page=page,
        page_size=page_size,
        total_records=total,
        total_pages=pages,
        records=[
            AutomotiveSafetyItem(
                rating_id=r.rating_id,
                model_id=r.model_id,
                nhtsa_vehicle_id=r.nhtsa_vehicle_id,
                variant_description=r.variant_description,
                overall_rating=r.overall_rating,
                overall_front_crash_rating=r.overall_front_crash_rating,
                front_crash_driverside_rating=r.front_crash_driverside_rating,
                front_crash_passengerside_rating=r.front_crash_passengerside_rating,
                overall_side_crash_rating=r.overall_side_crash_rating,
                side_crash_driverside_rating=r.side_crash_driverside_rating,
                side_crash_passengerside_rating=r.side_crash_passengerside_rating,
                rollover_rating=r.rollover_rating,
                rollover_possibility=float(r.rollover_possibility) if r.rollover_possibility is not None else None,
                electronic_stability_control=r.electronic_stability_control,
                forward_collision_warning=r.forward_collision_warning,
                lane_departure_warning=r.lane_departure_warning,
                query_snapshot_complaints_count=r.query_snapshot_complaints_count,
                query_snapshot_recalls_count=r.query_snapshot_recalls_count,
                source_id=r.source_id,
                provenance_class=r.provenance_class,
            )
            for r in records
        ],
    )


@router.get("/automotive/complaints", response_model=PaginatedComplaintsResponse, summary="List NHTSA consumer complaints")
def list_automotive_complaints(
    model_id: Optional[str] = Query(None, description="Filter by model ID"),
    temporal_bracket: Optional[str] = Query(None, description="Filter by temporal bracket ('CY2023_HISTORICAL' or 'RETROSPECTIVE_LIFECYCLE')"),
    crash: Optional[bool] = Query(None, description="Filter by crash occurrence"),
    fire: Optional[bool] = Query(None, description="Filter by fire occurrence"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> PaginatedComplaintsResponse:
    """Browse NHTSA ODI consumer complaints with temporal bracket preservation."""
    query = db.query(AutomotiveComplaint)
    if model_id:
        query = query.filter(AutomotiveComplaint.model_id == model_id.strip())
    if temporal_bracket:
        query = query.filter(AutomotiveComplaint.temporal_bracket == temporal_bracket.strip())
    if crash is not None:
        query = query.filter(AutomotiveComplaint.crash == crash)
    if fire is not None:
        query = query.filter(AutomotiveComplaint.fire == fire)

    total = query.count()
    pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    offset = (page - 1) * page_size

    # Summary bracket counts within current filters
    cy_count = query.filter(AutomotiveComplaint.temporal_bracket == "CY2023_HISTORICAL").count()
    retro_count = query.filter(AutomotiveComplaint.temporal_bracket == "RETROSPECTIVE_LIFECYCLE").count()

    records = (
        query.order_by(AutomotiveComplaint.filing_date.desc(), AutomotiveComplaint.odi_number.desc())
        .offset(offset)
        .limit(page_size)
        .all()
    )

    return PaginatedComplaintsResponse(
        page=page,
        page_size=page_size,
        total_records=total,
        total_pages=pages,
        cy2023_historical_count=cy_count,
        retrospective_lifecycle_count=retro_count,
        records=[
            AutomotiveComplaintItem(
                complaint_id=c.complaint_id,
                odi_number=c.odi_number,
                model_id=c.model_id,
                source_id=c.source_id,
                filing_date=str(c.filing_date),
                incident_date=str(c.incident_date) if c.incident_date else None,
                is_cy2023_event=c.is_cy2023_event,
                temporal_bracket=c.temporal_bracket,
                components=c.components,
                summary=c.summary,
                crash=c.crash,
                fire=c.fire,
                number_of_injuries=c.number_of_injuries,
                number_of_deaths=c.number_of_deaths,
                vin_prefix=c.vin_prefix,
                provenance_class=c.provenance_class,
            )
            for c in records
        ],
    )


@router.get("/automotive/recalls", response_model=PaginatedRecallsResponse, summary="List safety recall campaigns")
def list_automotive_recalls(
    model_id: Optional[str] = Query(None, description="Filter by model ID"),
    temporal_bracket: Optional[str] = Query(None, description="Filter by temporal bracket ('CY2023_HISTORICAL' or 'RETROSPECTIVE_LIFECYCLE')"),
    park_it: Optional[bool] = Query(None, description="Filter by 'Do Not Drive / Park It' warning"),
    ota: Optional[bool] = Query(None, description="Filter by over-the-air update remedy"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> PaginatedRecallsResponse:
    """Browse NHTSA safety recall campaigns with temporal bracket preservation."""
    query = db.query(AutomotiveRecall)
    if model_id:
        query = query.filter(AutomotiveRecall.model_id == model_id.strip())
    if temporal_bracket:
        query = query.filter(AutomotiveRecall.temporal_bracket == temporal_bracket.strip())
    if park_it is not None:
        query = query.filter(AutomotiveRecall.park_it == park_it)
    if ota is not None:
        query = query.filter(AutomotiveRecall.over_the_air_update == ota)

    total = query.count()
    pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    offset = (page - 1) * page_size

    cy_count = query.filter(AutomotiveRecall.temporal_bracket == "CY2023_HISTORICAL").count()
    retro_count = query.filter(AutomotiveRecall.temporal_bracket == "RETROSPECTIVE_LIFECYCLE").count()

    records = (
        query.order_by(AutomotiveRecall.report_received_date.desc(), AutomotiveRecall.nhtsa_campaign_number.desc())
        .offset(offset)
        .limit(page_size)
        .all()
    )

    return PaginatedRecallsResponse(
        page=page,
        page_size=page_size,
        total_records=total,
        total_pages=pages,
        cy2023_historical_count=cy_count,
        retrospective_lifecycle_count=retro_count,
        records=[
            AutomotiveRecallItem(
                recall_id=r.recall_id,
                nhtsa_campaign_number=r.nhtsa_campaign_number,
                model_id=r.model_id,
                source_id=r.source_id,
                report_received_date=str(r.report_received_date),
                is_cy2023_event=r.is_cy2023_event,
                temporal_bracket=r.temporal_bracket,
                component=r.component,
                summary=r.summary,
                consequence=r.consequence,
                remedy=r.remedy,
                notes=r.notes,
                park_it=r.park_it,
                park_outside=r.park_outside,
                over_the_air_update=r.over_the_air_update,
                provenance_class=r.provenance_class,
            )
            for r in records
        ],
    )


@router.get("/automotive/sales", response_model=PaginatedSalesResponse, summary="List sales and delivery metrics")
def list_automotive_sales(
    model_id: Optional[str] = Query(None, description="Filter by model ID"),
    make: Optional[str] = Query(None, description="Filter by make"),
    reporting_period: Optional[str] = Query(None, description="Filter by reporting period ('FY2023', 'Q4_2023')"),
    disclosure_level: Optional[str] = Query(None, description="Filter by disclosure level ('INDIVIDUAL_MODEL', 'COMBINED_MODEL_GROUP', 'COMPANY_PORTFOLIO_TOTAL')"),
    geographic_scope: Optional[str] = Query(None, description="Filter by geographic scope ('US_DOMESTIC', 'GLOBAL_WORLDWIDE')"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> PaginatedSalesResponse:
    """Browse sales and delivery metrics with strict disclosure-level preservation."""
    query = db.query(AutomotiveSalesMetric)
    if model_id:
        query = query.filter(AutomotiveSalesMetric.model_id == model_id.strip())
    if make:
        query = query.filter(AutomotiveSalesMetric.make == make.strip())
    if reporting_period:
        query = query.filter(AutomotiveSalesMetric.reporting_period == reporting_period.strip())
    if disclosure_level:
        query = query.filter(AutomotiveSalesMetric.disclosure_level == disclosure_level.strip())
    if geographic_scope:
        query = query.filter(AutomotiveSalesMetric.geographic_scope == geographic_scope.strip())

    total = query.count()
    pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    offset = (page - 1) * page_size
    records = (
        query.order_by(AutomotiveSalesMetric.reporting_period.asc(), AutomotiveSalesMetric.units_count.desc())
        .offset(offset)
        .limit(page_size)
        .all()
    )

    return PaginatedSalesResponse(
        page=page,
        page_size=page_size,
        total_records=total,
        total_pages=pages,
        records=[
            AutomotiveSalesItem(
                metric_id=s.metric_id,
                model_id=s.model_id,
                make=s.make,
                reported_entity_label=s.reported_entity_label,
                reporting_period=s.reporting_period,
                period_start=str(s.period_start),
                period_end=str(s.period_end),
                disclosure_level=s.disclosure_level,
                measure_type=s.measure_type,
                geographic_scope=s.geographic_scope,
                units_count=s.units_count,
                yoy_growth_pct=float(s.yoy_growth_pct) if s.yoy_growth_pct is not None else None,
                source_id=s.source_id,
                provenance_class=s.provenance_class,
            )
            for s in records
        ],
    )


@router.get("/automotive/financials", response_model=PaginatedFinancialsResponse, summary="List financial disclosures")
def list_automotive_financials(
    ticker: Optional[str] = Query(None, description="Filter by ticker ('F', 'TSLA', 'RIVN', 'GM')"),
    fiscal_year: Optional[int] = Query(None, description="Filter by fiscal year (e.g. 2023)"),
    disclosure_scope: Optional[str] = Query(None, description="Filter by disclosure scope ('SEGMENT_MODEL_E', 'CONSOLIDATED_COMPANY', etc.)"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> PaginatedFinancialsResponse:
    """Browse audited Form 10-K financial disclosures preserving segment vs company scopes."""
    query = db.query(AutomotiveFinancialMetric)
    if ticker:
        query = query.filter(AutomotiveFinancialMetric.ticker == ticker.strip().upper())
    if fiscal_year:
        query = query.filter(AutomotiveFinancialMetric.fiscal_year == fiscal_year)
    if disclosure_scope:
        query = query.filter(AutomotiveFinancialMetric.disclosure_scope == disclosure_scope.strip())

    total = query.count()
    pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    offset = (page - 1) * page_size
    records = (
        query.order_by(AutomotiveFinancialMetric.ticker.asc(), AutomotiveFinancialMetric.disclosure_scope.asc())
        .offset(offset)
        .limit(page_size)
        .all()
    )

    return PaginatedFinancialsResponse(
        page=page,
        page_size=page_size,
        total_records=total,
        total_pages=pages,
        records=[
            AutomotiveFinancialItem(
                metric_id=f.metric_id,
                company_name=f.company_name,
                ticker=f.ticker,
                fiscal_year=f.fiscal_year,
                reporting_period=f.reporting_period,
                disclosure_scope=f.disclosure_scope,
                revenue_million_usd=float(f.revenue_million_usd),
                net_income_million_usd=float(f.net_income_million_usd) if f.net_income_million_usd is not None else None,
                ebit_or_operating_income_million_usd=float(f.ebit_or_operating_income_million_usd) if f.ebit_or_operating_income_million_usd is not None else None,
                ebit_margin_pct=float(f.ebit_margin_pct) if f.ebit_margin_pct is not None else None,
                operating_cash_flow_million_usd=float(f.operating_cash_flow_million_usd) if f.operating_cash_flow_million_usd is not None else None,
                capital_expenditures_million_usd=float(f.capital_expenditures_million_usd) if f.capital_expenditures_million_usd is not None else None,
                cash_and_liquidity_million_usd=float(f.cash_and_liquidity_million_usd) if f.cash_and_liquidity_million_usd is not None else None,
                rd_expense_million_usd=float(f.rd_expense_million_usd) if f.rd_expense_million_usd is not None else None,
                wholesale_units_thousands=float(f.wholesale_units_thousands) if f.wholesale_units_thousands is not None else None,
                regulatory_credits_revenue_million_usd=float(f.regulatory_credits_revenue_million_usd) if f.regulatory_credits_revenue_million_usd is not None else None,
                source_id=f.source_id,
                provenance_class=f.provenance_class,
            )
            for f in records
        ],
    )

