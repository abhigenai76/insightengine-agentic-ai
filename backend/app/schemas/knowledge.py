"""Pydantic schemas for the Knowledge Base administrative API."""

from __future__ import annotations

from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class SourceItemResponse(BaseModel):
    """Registered source catalogue item."""

    source_id: str
    source_name: str
    publisher: str
    source_type: str
    provenance_class: str
    status: str
    source_url: str
    description: Optional[str] = None
    actually_ingested: bool = False


class DocumentItemResponse(BaseModel):
    """Ingested source document metadata."""

    document_id: str
    source_id: str
    title: str
    document_type: str
    file_format: str
    page_count: int
    domain: str
    provenance_class: str
    chunk_count: int = 0
    raw_file_sha256: Optional[str] = None
    raw_file_path: Optional[str] = None


class KnowledgeStatsResponse(BaseModel):
    """Aggregate statistics for the unified Walmart Knowledge Base."""

    total_sources: int
    total_documents: int
    total_chunks: int
    total_sales_records: int
    total_products: int
    total_reviews: int
    total_financial_metrics: int
    embedding_provider: str
    embedding_model: str
    embedding_dimension: int
    total_qdrant_points: int = 0
    total_synthetic_records: int = 0
    qdrant_collection_name: str = "walmart_knowledge_base"
    provenance_breakdown: Dict[str, int] = Field(default_factory=dict)
    ingestion_status: str = "UNKNOWN"
    raw_file_sha256: Optional[str] = None


class ChunkItemResponse(BaseModel):
    """Individual document chunk metadata and content."""

    chunk_id: str
    document_id: str
    source_id: str
    chunk_index: int
    page_number: Optional[int] = None
    text_content: str
    token_count: int
    provenance_class: str
    domain: str
    content_hash: Optional[str] = None
    has_vector: bool = True


class PaginatedChunksResponse(BaseModel):
    """Paginated collection of document chunks."""

    document_id: str
    page: int
    page_size: int
    total_chunks: int
    total_pages: int
    chunks: List[ChunkItemResponse]


class IngestionRunItemResponse(BaseModel):
    """Audit record for a Knowledge Base ingestion run."""

    run_id: str
    source_id: str
    status: str
    records_processed: int
    chunks_created: int
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    error_message: Optional[str] = None


class RetrieveRequest(BaseModel):
    """Semantic retrieval query request."""

    query: str = Field(..., min_length=1, description="Business decision question or topic")
    role: str = Field(
        "general",
        description="Target specialist role filter: 'ceo', 'market', 'customer', 'competitor', 'finance', or 'general'",
    )
    limit: int = Field(5, ge=1, le=50, description="Maximum number of evidence chunks to retrieve")


class EvidenceItemResponse(BaseModel):
    """Individual retrieved evidence passage with provenance attribution."""

    chunk_id: str
    document_id: str
    source_id: str
    text: str
    page_number: Optional[int] = None
    relevance_score: float
    provenance_class: str
    domain: str
    title: Optional[str] = None
    citation: str


class RetrieveResponse(BaseModel):
    """Semantic retrieval results with cited evidence."""

    query: str
    role: str
    count: int
    evidence: List[EvidenceItemResponse]


# ─── Phase 2F.9 Unified Knowledge Base Explorer Schemas ──────────────────────


class KnowledgeOverviewResponse(BaseModel):
    """Live counts and metadata for a specific knowledge base domain."""

    domain: str
    qdrant_collection_name: str
    qdrant_points_count: Optional[int] = None
    qdrant_point_count: Optional[int] = None
    qdrant_status: str = "HEALTHY"
    registered_source_count: int
    registered_sources_count: Optional[int] = None
    registered_document_count: int
    registered_source_documents_count: Optional[int] = None
    documents_with_chunks_count: int
    total_document_chunks: int
    narrative_source_count: int
    structured_only_source_count: int
    structured_records: Dict[str, int] = Field(default_factory=dict)
    provenance_breakdown: Dict[str, int] = Field(default_factory=dict)
    ingestion_status: str = "COMPLETED"
    last_ingested_at: Optional[str] = None
    last_ingestion_time: Optional[str] = None
    architecture_explanation: Dict[str, str] = Field(default_factory=dict)


class KnowledgeChunkItem(BaseModel):
    """Real stored document chunk metadata and content."""

    chunk_id: str
    document_id: str
    source_id: str
    source_title: Optional[str] = None
    chunk_index: int
    page_number: Optional[int] = None
    text_content: str
    token_count: int
    provenance_class: str
    domain: str
    industry: Optional[str] = None
    content_hash: Optional[str] = None
    has_vector: bool = True


class PaginatedKnowledgeChunksResponse(BaseModel):
    """Paginated collection of real document chunks."""

    domain: str
    page: int
    page_size: int
    total_chunks: int
    total_pages: int
    chunks: List[KnowledgeChunkItem]


class KnowledgeSearchResultItem(BaseModel):
    """Single semantic search result passage with source attribution and score."""

    chunk_id: str
    document_id: str
    source_id: str
    source_title: Optional[str] = None
    text: str
    relevance_score: float
    provenance_class: str
    domain: str
    industry: Optional[str] = None
    page_number: Optional[int] = None
    citation: str


class KnowledgeSearchResponse(BaseModel):
    """Semantic search response over a domain collection."""

    query: str
    domain: str
    role: str
    count: int
    results: List[KnowledgeSearchResultItem]


class AutomotiveModelItem(BaseModel):
    """Vehicle model catalog record."""

    model_id: str
    make: str
    model_name: str
    model_year: int
    segment: str
    is_focal_company: bool
    powertrain_type: str
    source_id: str
    provenance_class: str


class PaginatedModelsResponse(BaseModel):
    """Paginated vehicle models."""

    page: int
    page_size: int
    total_records: int
    total_pages: int
    records: List[AutomotiveModelItem]


class AutomotiveEpaItem(BaseModel):
    """Certified EPA configuration variant."""

    config_id: str
    model_id: str
    configuration_name: str
    drive_type: str
    battery_capacity_kwh: Optional[float] = None
    epa_range_miles: Optional[int] = None
    city_mpge: Optional[int] = None
    highway_mpge: Optional[int] = None
    combined_mpge: Optional[int] = None
    kwh_per_100_miles: Optional[float] = None
    annual_fuel_cost_usd: Optional[float] = None
    source_id: str
    provenance_class: str


class PaginatedEpaResponse(BaseModel):
    """Paginated EPA configurations."""

    page: int
    page_size: int
    total_records: int
    total_pages: int
    records: List[AutomotiveEpaItem]


class AutomotiveSafetyItem(BaseModel):
    """NHTSA NCAP 5-star crash safety rating record."""

    rating_id: str
    model_id: str
    nhtsa_vehicle_id: int
    variant_description: str
    overall_rating: Optional[str] = None
    overall_front_crash_rating: Optional[str] = None
    front_crash_driverside_rating: Optional[str] = None
    front_crash_passengerside_rating: Optional[str] = None
    overall_side_crash_rating: Optional[str] = None
    side_crash_driverside_rating: Optional[str] = None
    side_crash_passengerside_rating: Optional[str] = None
    rollover_rating: Optional[str] = None
    rollover_possibility: Optional[float] = None
    electronic_stability_control: Optional[str] = None
    forward_collision_warning: Optional[str] = None
    lane_departure_warning: Optional[str] = None
    query_snapshot_complaints_count: Optional[int] = None
    query_snapshot_recalls_count: Optional[int] = None
    source_id: str
    provenance_class: str


class PaginatedSafetyResponse(BaseModel):
    """Paginated safety ratings."""

    page: int
    page_size: int
    total_records: int
    total_pages: int
    records: List[AutomotiveSafetyItem]


class AutomotiveComplaintItem(BaseModel):
    """NHTSA ODI consumer complaint record."""

    complaint_id: str
    odi_number: int
    model_id: str
    source_id: str
    filing_date: str
    incident_date: Optional[str] = None
    is_cy2023_event: bool
    temporal_bracket: str
    components: Optional[str] = None
    summary: Optional[str] = None
    crash: bool
    fire: bool
    number_of_injuries: int
    number_of_deaths: int
    vin_prefix: Optional[str] = None
    provenance_class: str


class PaginatedComplaintsResponse(BaseModel):
    """Paginated consumer safety complaints with temporal brackets."""

    page: int
    page_size: int
    total_records: int
    total_pages: int
    cy2023_historical_count: int = 0
    retrospective_lifecycle_count: int = 0
    records: List[AutomotiveComplaintItem]


class AutomotiveRecallItem(BaseModel):
    """NHTSA safety recall campaign record."""

    recall_id: str
    nhtsa_campaign_number: str
    model_id: str
    source_id: str
    report_received_date: str
    is_cy2023_event: bool
    temporal_bracket: str
    component: Optional[str] = None
    summary: Optional[str] = None
    consequence: Optional[str] = None
    remedy: Optional[str] = None
    notes: Optional[str] = None
    park_it: bool
    park_outside: bool
    over_the_air_update: bool
    provenance_class: str


class PaginatedRecallsResponse(BaseModel):
    """Paginated safety recall campaigns with temporal brackets."""

    page: int
    page_size: int
    total_records: int
    total_pages: int
    cy2023_historical_count: int = 0
    retrospective_lifecycle_count: int = 0
    records: List[AutomotiveRecallItem]


class AutomotiveSalesItem(BaseModel):
    """Sales, production, or customer delivery volume metric."""

    metric_id: str
    model_id: Optional[str] = None
    make: str
    reported_entity_label: str
    reporting_period: str
    period_start: str
    period_end: str
    disclosure_level: str
    measure_type: str
    geographic_scope: str
    units_count: int
    yoy_growth_pct: Optional[float] = None
    source_id: str
    provenance_class: str


class PaginatedSalesResponse(BaseModel):
    """Paginated sales and delivery metrics."""

    page: int
    page_size: int
    total_records: int
    total_pages: int
    records: List[AutomotiveSalesItem]


class AutomotiveFinancialItem(BaseModel):
    """Audited SEC Form 10-K financial disclosure metric."""

    metric_id: str
    company_name: str
    ticker: str
    fiscal_year: int
    reporting_period: str
    disclosure_scope: str
    revenue_million_usd: float
    net_income_million_usd: Optional[float] = None
    ebit_or_operating_income_million_usd: Optional[float] = None
    ebit_margin_pct: Optional[float] = None
    operating_cash_flow_million_usd: Optional[float] = None
    capital_expenditures_million_usd: Optional[float] = None
    cash_and_liquidity_million_usd: Optional[float] = None
    rd_expense_million_usd: Optional[float] = None
    wholesale_units_thousands: Optional[float] = None
    regulatory_credits_revenue_million_usd: Optional[float] = None
    source_id: str
    provenance_class: str


class PaginatedFinancialsResponse(BaseModel):
    """Paginated financial disclosure metrics."""

    page: int
    page_size: int
    total_records: int
    total_pages: int
    records: List[AutomotiveFinancialItem]

