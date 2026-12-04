from fastapi.testclient import TestClient

from app.main import app


def test_knowledge_api_sources() -> None:
    with TestClient(app) as client:
        response = client.get("/api/knowledge/sources")

    assert response.status_code == 200
    sources = response.json()
    assert isinstance(sources, list)
    assert len(sources) >= 10

    # Verify presence of approved Walmart SEC filing source
    source_ids = [s["source_id"] for s in sources]
    assert "WMT-SEC-10K-FY2024" in source_ids
    assert "M5-KAGGLE-DATASET" in source_ids


def test_knowledge_api_stats() -> None:
    with TestClient(app) as client:
        response = client.get("/api/knowledge/stats")

    assert response.status_code == 200
    stats = response.json()
    assert stats["total_sources"] >= 10
    assert stats["embedding_provider"] == "gemini"
    assert stats["embedding_model"] == "gemini-embedding-2"
    assert stats["embedding_dimension"] == 768


def test_knowledge_api_documents_empty_when_no_db() -> None:
    with TestClient(app) as client:
        response = client.get("/api/knowledge/documents")

    assert response.status_code == 200
    docs = response.json()
    assert isinstance(docs, list)


def test_knowledge_api_runs() -> None:
    with TestClient(app) as client:
        response = client.get("/api/knowledge/runs")

    assert response.status_code == 200
    runs = response.json()
    assert isinstance(runs, list)


def test_knowledge_api_chunks_validation() -> None:
    with TestClient(app) as client:
        # Invalid page
        res_invalid = client.get("/api/knowledge/documents/non-existent-doc/chunks?page=0")
        assert res_invalid.status_code == 422

        # Non-existent doc
        res_404 = client.get("/api/knowledge/documents/non-existent-doc-xyz/chunks?page=1")
        assert res_404.status_code == 404


# ─── Phase 2F.9 Unified Knowledge Base Explorer Tests ────────────────────────

import datetime
from decimal import Decimal
from unittest.mock import MagicMock, patch
import uuid

from app.models.automotive import (
    AutomotiveComplaint,
    AutomotiveEpaConfiguration,
    AutomotiveFinancialMetric,
    AutomotiveModel,
    AutomotiveRecall,
    AutomotiveSafetyRating,
    AutomotiveSalesMetric,
)
from app.models.infrastructure import DocumentChunk, Source, SourceDocument
from app.services.retrieval import RetrievedEvidence


def _get_auth_headers(client: TestClient, label: str = "kbase_user") -> dict:
    """Helper to register a user and return Bearer authentication headers."""
    email = f"{label}_{uuid.uuid4().hex[:8]}@example.com"
    pwd = "StrongPassword123!"
    res = client.post(
        "/api/auth/signup",
        json={"email": email, "password": pwd, "first_name": "Knowledge", "last_name": "Explorer"},
    )
    assert res.status_code == 201
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_access_control_and_read_only_protection() -> None:
    """Test 9: Access control requires valid auth, and mutation methods return 405."""
    with TestClient(app) as client:
        # Unauthenticated calls must return 401
        assert client.get("/api/knowledge/overview").status_code == 401
        assert client.get("/api/knowledge/chunks").status_code == 401
        assert client.get("/api/knowledge/search?q=test").status_code == 401
        assert client.get("/api/knowledge/automotive/models").status_code == 401
        assert client.get("/api/knowledge/automotive/complaints").status_code == 401

        # Mutation attempts must return 405 Method Not Allowed (read-only enforcement)
        headers = _get_auth_headers(client, "kbase_ro")
        assert client.post("/api/knowledge/overview", headers=headers).status_code == 405
        assert client.delete("/api/knowledge/chunks", headers=headers).status_code == 405
        assert client.post("/api/knowledge/automotive/models", headers=headers).status_code == 405
        assert client.put("/api/knowledge/automotive/financials", headers=headers).status_code == 405


def test_unsupported_domain_rejection() -> None:
    """Test 7: Unsupported domains are rejected with 422 Unprocessable Entity."""
    with TestClient(app) as client:
        headers = _get_auth_headers(client, "kbase_domain")
        
        # Test overview rejection
        res_overview = client.get("/api/knowledge/overview?domain=unsupported_domain", headers=headers)
        assert res_overview.status_code == 422
        assert "Unsupported domain" in res_overview.json()["detail"]

        # Test chunks rejection
        res_chunks = client.get("/api/knowledge/chunks?domain=airline_domain", headers=headers)
        assert res_chunks.status_code == 422
        assert "Unsupported domain" in res_chunks.json()["detail"]

        # Test search rejection
        res_search = client.get("/api/knowledge/search?domain=fake_domain&q=ford", headers=headers)
        assert res_search.status_code == 422
        assert "Unsupported domain" in res_search.json()["detail"]


def test_overview_live_counts_and_domain_isolation(db_session) -> None:
    """Tests 1 & 2: Overview counts are derived from live records and isolate domains."""
    # Seed automotive entities
    src_auto = Source(
        source_id="SRC-TEST-AUTO-01",
        source_name="Test Automotive Source",
        source_type="SEC_FILING",
        company="Ford Motor Company",
        source_url="https://www.sec.gov/edgar/ford",
        publisher="U.S. SEC",
        provenance_class="REAL_PUBLIC_DATA",
        industry="automotive",
        status="INGESTED",
    )
    doc_auto = SourceDocument(
        document_id="DOC-TEST-AUTO-01",
        source_id="SRC-TEST-AUTO-01",
        title="Test Automotive Doc",
        document_type="SEC_FILING",
        raw_file_path="data/raw/sec_ford_2023.htm",
        raw_file_sha256="abc123sha256auto",
        file_format="HTM",
        page_count=10,
        domain="finance",
        provenance_class="REAL_PUBLIC_DATA",
        industry="automotive",
    )
    chunk_auto_1 = DocumentChunk(
        chunk_id="CHK-AUTO-01",
        document_id="DOC-TEST-AUTO-01",
        source_id="SRC-TEST-AUTO-01",
        chunk_index=0,
        page_number=1,
        text_content="Ford Model e wholesale units reached 116.0k.",
        token_count=10,
        provenance_class="REAL_PUBLIC_DATA",
        domain="finance",
        industry="automotive",
    )
    chunk_auto_2 = DocumentChunk(
        chunk_id="CHK-AUTO-02",
        document_id="DOC-TEST-AUTO-01",
        source_id="SRC-TEST-AUTO-01",
        chunk_index=1,
        page_number=2,
        text_content="Mustang Mach-E retail deliveries grew.",
        token_count=8,
        provenance_class="REAL_PUBLIC_DATA",
        domain="sales",
        industry="automotive",
    )
    model = AutomotiveModel(
        model_id="MOD-TEST-MACHE-2023",
        make="Ford",
        model_name="Mustang Mach-E",
        model_year=2023,
        segment="ELECTRIC_SUV",
        is_focal_company=True,
        powertrain_type="BEV",
        source_id="SRC-TEST-AUTO-01",
        provenance_class="REAL_PUBLIC_DATA",
    )
    db_session.add_all([src_auto, doc_auto, chunk_auto_1, chunk_auto_2, model])

    # Seed retail entity (to verify domain isolation)
    src_retail = Source(
        source_id="WMT-10K",
        source_name="Walmart 10-K",
        source_type="SEC_FILING",
        company="Walmart Inc.",
        source_url="https://www.sec.gov/edgar/wmt",
        publisher="U.S. SEC",
        provenance_class="REAL_PUBLIC_DATA",
        industry="retail",
        status="INGESTED",
    )
    doc_retail = SourceDocument(
        document_id="DOC-WMT-01",
        source_id="WMT-10K",
        title="Walmart FY2024 10-K",
        document_type="SEC_FILING",
        raw_file_path="data/raw/wmt_10k.htm",
        raw_file_sha256="wmt123sha256",
        file_format="HTM",
        page_count=100,
        domain="company",
        provenance_class="REAL_PUBLIC_DATA",
        industry="retail",
    )
    chunk_retail = DocumentChunk(
        chunk_id="CHK-RETAIL-01",
        document_id="DOC-WMT-01",
        source_id="WMT-10K",
        chunk_index=0,
        page_number=1,
        text_content="Walmart gross profit rate improved.",
        token_count=7,
        provenance_class="REAL_PUBLIC_DATA",
        domain="company",
        industry="retail",
    )
    db_session.add_all([src_retail, doc_retail, chunk_retail])
    db_session.commit()

    with TestClient(app) as client:
        headers = _get_auth_headers(client, "kbase_overview")

        # 1. Automotive Overview
        res_auto = client.get("/api/knowledge/overview?domain=automotive_bev", headers=headers)
        assert res_auto.status_code == 200
        data_auto = res_auto.json()
        assert data_auto["domain"] == "automotive_bev"
        assert data_auto["qdrant_collection_name"] == "automotive_knowledge_base"
        assert data_auto["total_document_chunks"] == 2  # Only 2 automotive chunks
        assert data_auto["documents_with_chunks_count"] == 1
        assert data_auto["structured_records"]["models"] == 1
        assert "source_documents" in data_auto["architecture_explanation"]
        assert "structured_only_data" in data_auto["architecture_explanation"]

        # 2. Retail Overview (domain isolation check)
        res_retail = client.get("/api/knowledge/overview?domain=walmart_us", headers=headers)
        assert res_retail.status_code == 200
        data_retail = res_retail.json()
        assert data_retail["domain"] == "walmart_us"
        assert data_retail["qdrant_collection_name"] == "walmart_knowledge_base"
        assert data_retail["total_document_chunks"] == 1  # Only 1 retail chunk


def test_browse_chunks_pagination_and_filters(db_session) -> None:
    """Tests 3 & 4: Browse indexed chunks with pagination, source, and text search filters."""
    src = Source(
        source_id="SRC-FILTER-01",
        source_name="Filter Source",
        source_type="SEC_FILING",
        company="Tesla, Inc.",
        source_url="https://www.sec.gov/edgar/tesla",
        publisher="U.S. SEC",
        provenance_class="REAL_PUBLIC_DATA",
        industry="automotive",
        status="INGESTED",
    )
    doc = SourceDocument(
        document_id="DOC-FILTER-01",
        source_id="SRC-FILTER-01",
        title="Tesla 10-K FY2023",
        document_type="SEC_FILING",
        raw_file_path="data/raw/tesla_10k.htm",
        raw_file_sha256="tesla123sha256",
        file_format="HTM",
        page_count=100,
        domain="finance",
        provenance_class="REAL_PUBLIC_DATA",
        industry="automotive",
    )
    db_session.add_all([src, doc])

    for i in range(5):
        c = DocumentChunk(
            chunk_id=f"CHK-FILTER-{i}",
            document_id="DOC-FILTER-01",
            source_id="SRC-FILTER-01",
            chunk_index=i,
            page_number=i + 1,
            text_content=f"Paragraph {i} discussing Tesla battery packs and delivery volume.",
            token_count=12,
            provenance_class="REAL_PUBLIC_DATA",
            domain="finance",
            industry="automotive",
        )
        db_session.add(c)
    db_session.commit()

    with TestClient(app) as client:
        headers = _get_auth_headers(client, "kbase_chunks")

        # 1. Pagination: page 1 of 2 items
        res_p1 = client.get("/api/knowledge/chunks?domain=automotive_bev&page=1&page_size=2", headers=headers)
        assert res_p1.status_code == 200
        d1 = res_p1.json()
        assert d1["page"] == 1
        assert d1["page_size"] == 2
        assert d1["total_chunks"] == 5
        assert d1["total_pages"] == 3
        assert len(d1["chunks"]) == 2
        assert d1["chunks"][0]["source_title"] == "Tesla 10-K FY2023"

        # 2. Text search filter
        res_q = client.get("/api/knowledge/chunks?domain=automotive_bev&q=Paragraph+2", headers=headers)
        assert res_q.status_code == 200
        dq = res_q.json()
        assert dq["total_chunks"] == 1
        assert dq["chunks"][0]["chunk_id"] == "CHK-FILTER-2"

        # 3. Source ID filter
        res_src = client.get("/api/knowledge/chunks?domain=automotive_bev&source_id=SRC-FILTER-01", headers=headers)
        assert res_src.status_code == 200
        assert res_src.json()["total_chunks"] == 5


def test_semantic_search_delegates_to_retrieval_service() -> None:
    """Test 6: Semantic search routes to the correct collection and retrieval service."""
    with TestClient(app) as client:
        headers = _get_auth_headers(client, "kbase_search")

        with patch("app.api.routes.knowledge.KnowledgeBaseRetrievalService") as mock_service_cls:
            mock_retriever = MagicMock()
            mock_service_cls.return_value = mock_retriever
            mock_retriever.retrieve_for_finance.return_value = [
                RetrievedEvidence(
                    chunk_id="CHK-SEC-001",
                    document_id="DOC-SEC-001",
                    source_id="SRC-SEC-FORD-2023-10K",
                    text="Ford Model e FY2023 revenue was $5,897M.",
                    page_number=45,
                    relevance_score=0.92,
                    provenance_class="REAL_PUBLIC_DATA",
                    domain="finance",
                    industry="automotive",
                    title="Ford 10-K Annual Report",
                    citation="[Ford 10-K, p. 45]",
                )
            ]

            res = client.get(
                "/api/knowledge/search?domain=automotive_bev&q=Model+e+revenue&limit=3&role=finance",
                headers=headers,
            )
            assert res.status_code == 200
            data = res.json()
            assert data["query"] == "Model e revenue"
            assert data["domain"] == "automotive_bev"
            assert data["role"] == "finance"
            assert data["count"] == 1
            assert data["results"][0]["chunk_id"] == "CHK-SEC-001"
            assert data["results"][0]["relevance_score"] == 0.92

            # Confirm collection was automotive_knowledge_base
            mock_service_cls.assert_called_once_with(collection_name="automotive_knowledge_base")
            mock_retriever.retrieve_for_finance.assert_called_once_with("Model e revenue", limit=3)


def test_semantic_search_failure_reporting() -> None:
    """Test 7: Retrieval service failures return 503 instead of fabricated results."""
    with TestClient(app) as client:
        headers = _get_auth_headers(client, "kbase_fail")

        with patch("app.api.routes.knowledge.KnowledgeBaseRetrievalService") as mock_service_cls:
            mock_service_cls.side_effect = Exception("Qdrant connection refused")

            res = client.get(
                "/api/knowledge/search?domain=automotive_bev&q=battery+health",
                headers=headers,
            )
            assert res.status_code == 503
            assert "unavailable" in res.json()["detail"].lower()


def test_structured_automotive_endpoints_and_null_preservation(db_session) -> None:
    """Tests 5 & 8: Structured endpoints preserve NULL values, temporal brackets, and exact figures."""
    src = Source(
        source_id="SRC-NHTSA-01",
        source_name="NHTSA Testing",
        source_type="STRUCTURED_DATASET",
        company="NHTSA",
        source_url="https://www.nhtsa.gov",
        publisher="NHTSA",
        provenance_class="REAL_PUBLIC_DATA",
        industry="automotive",
        status="INGESTED",
    )
    db_session.add(src)

    # 1. Model
    model = AutomotiveModel(
        model_id="MOD-TEST-ETRANSIT-2023",
        make="Ford",
        model_name="E-Transit",
        model_year=2023,
        segment="ELECTRIC_COMMERCIAL_VAN",
        is_focal_company=True,
        powertrain_type="BEV",
        source_id="SRC-NHTSA-01",
        provenance_class="REAL_PUBLIC_DATA",
    )
    db_session.add(model)

    # 2. Safety rating with NULL rollover and 'Not Rated'
    safety = AutomotiveSafetyRating(
        rating_id="RAT-TEST-01",
        model_id="MOD-TEST-ETRANSIT-2023",
        source_id="SRC-NHTSA-01",
        nhtsa_vehicle_id=12345,
        variant_description="Cargo Van RWD",
        overall_rating="Not Rated",
        rollover_rating=None,  # Preserved NULL
        rollover_possibility=None,  # Preserved NULL
        provenance_class="REAL_PUBLIC_DATA",
    )
    db_session.add(safety)

    # 3. Complaint preserving temporal bracket
    complaint = AutomotiveComplaint(
        complaint_id="CMP-TEST-01",
        odi_number=9876543,
        model_id="MOD-TEST-ETRANSIT-2023",
        source_id="SRC-NHTSA-01",
        filing_date=datetime.date(2023, 6, 15),
        incident_date=None,
        is_cy2023_event=True,
        temporal_bracket="CY2023_HISTORICAL",
        components="SERVICE BRAKES, HYDRAULIC",
        summary="Brake pedal felt soft.",
        crash=False,
        fire=False,
        number_of_injuries=0,
        number_of_deaths=0,
        provenance_class="REAL_PUBLIC_DATA",
    )
    db_session.add(complaint)

    # 4. Recall preserving park_it and bracket
    recall = AutomotiveRecall(
        recall_id="RCL-TEST-01",
        nhtsa_campaign_number="23V123000",
        model_id="MOD-TEST-ETRANSIT-2023",
        source_id="SRC-NHTSA-01",
        report_received_date=datetime.date(2023, 4, 10),
        is_cy2023_event=True,
        temporal_bracket="CY2023_HISTORICAL",
        component="ELECTRICAL SYSTEM",
        summary="High voltage battery disconnect.",
        consequence="Loss of motive power.",
        park_it=True,  # Crucial safety flag
        park_outside=False,
        over_the_air_update=False,
        provenance_class="REAL_PUBLIC_DATA",
    )
    db_session.add(recall)

    # 5. Financial Metric preserving segment vs company scope and NULLs
    fin = AutomotiveFinancialMetric(
        metric_id="FIN-TEST-FORD-MODEL-E",
        company_name="Ford Motor Company",
        ticker="F",
        fiscal_year=2023,
        reporting_period="FY2023",
        disclosure_scope="SEGMENT_FORD_MODEL_E",
        revenue_million_usd=Decimal("5897.00"),
        net_income_million_usd=None,  # Model e does not report Net Income
        ebit_or_operating_income_million_usd=Decimal("-4701.00"),
        capital_expenditures_million_usd=Decimal("2861.00"),
        wholesale_units_thousands=Decimal("116.0"),
        source_id="SRC-NHTSA-01",
        provenance_class="REAL_PUBLIC_DATA",
    )
    db_session.add(fin)
    db_session.commit()

    with TestClient(app) as client:
        headers = _get_auth_headers(client, "kbase_struct")

        # Verify Models
        res_m = client.get("/api/knowledge/automotive/models?make=Ford", headers=headers)
        assert res_m.status_code == 200
        assert res_m.json()["total_records"] == 1
        assert res_m.json()["records"][0]["model_name"] == "E-Transit"

        # Verify Safety (preserves 'Not Rated' and null rollover)
        res_sf = client.get("/api/knowledge/automotive/safety-ratings?model_id=MOD-TEST-ETRANSIT-2023", headers=headers)
        assert res_sf.status_code == 200
        rec_sf = res_sf.json()["records"][0]
        assert rec_sf["overall_rating"] == "Not Rated"
        assert rec_sf["rollover_rating"] is None
        assert rec_sf["rollover_possibility"] is None

        # Verify Complaints (preserves temporal bracket and has no fabricated chunk)
        res_cmp = client.get("/api/knowledge/automotive/complaints?temporal_bracket=CY2023_HISTORICAL", headers=headers)
        assert res_cmp.status_code == 200
        rec_cmp = res_cmp.json()["records"][0]
        assert rec_cmp["temporal_bracket"] == "CY2023_HISTORICAL"
        assert rec_cmp["complaint_id"] == "CMP-TEST-01"
        assert res_cmp.json()["cy2023_historical_count"] == 1

        # Verify Recalls (preserves park_it flag)
        res_rcl = client.get("/api/knowledge/automotive/recalls?park_it=true", headers=headers)
        assert res_rcl.status_code == 200
        assert res_rcl.json()["records"][0]["park_it"] is True

        # Verify Financials (preserves exact $5,897M and null net income)
        res_fin = client.get("/api/knowledge/automotive/financials?ticker=F&disclosure_scope=SEGMENT_FORD_MODEL_E", headers=headers)
        assert res_fin.status_code == 200
        rec_fin = res_fin.json()["records"][0]
        assert rec_fin["revenue_million_usd"] == 5897.0
        assert rec_fin["ebit_or_operating_income_million_usd"] == -4701.0
        assert rec_fin["net_income_million_usd"] is None


def test_overview_qdrant_count_when_unavailable_or_unreachable(db_session, monkeypatch) -> None:
    """Regression Test: Overview returns null for qdrant_point_count and UNAVAILABLE status without crashing."""
    from app.services.vector_store import VectorStoreService

    def mock_get_collection(self, name):
        raise ConnectionError("Qdrant daemon connection refused on port 6333")

    monkeypatch.setattr(VectorStoreService, "ensure_collection", lambda *args, **kwargs: None)

    # Monkeypatch the get_collection method on the internal client
    with TestClient(app) as client:
        headers = _get_auth_headers(client, "kbase_overview_degraded")

        # Monkeypatch VectorStoreService.__init__ or client call
        def mock_init(self, *args, **kwargs):
            class BrokenClient:
                def get_collection(self, col):
                    raise ConnectionError("Qdrant unavailable")
            self.client = BrokenClient()

        monkeypatch.setattr(VectorStoreService, "__init__", mock_init)

        res = client.get("/api/knowledge/overview?domain=automotive_bev", headers=headers)
        assert res.status_code == 200
        data = res.json()
        assert data["qdrant_status"] == "UNAVAILABLE"
        assert data["qdrant_points_count"] is None
        assert data["qdrant_point_count"] is None
        assert data["registered_source_count"] == 0
        assert data["registered_sources_count"] == 0



