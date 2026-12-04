"""Tests for Phase 2F.3: Market Intelligence Agent Automotive Domain Integration.

Verifies:
1. Automotive domain dispatches to the automotive data service and automotive narrative collection.
2. Walmart domain retains its existing behavior unchanged.
3. Ford model-level CY2023 sales values are retrieved with their correct scope and source attribution.
4. Combined/global competitor disclosures are not mislabeled as individual-model U.S. sales.
5. EPA configurations are not counted as separate models.
6. Missing data does not become zero or an invented estimate.
7. Unsupported market-share or growth claims are not produced without appropriate evidence.
8. Automotive retrieval failures do not trigger silent Walmart fallback.
9. The agent returns the expected state structure and handles insufficient evidence.
10. Existing graph execution and dependency wiring remain compatible.
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.agents.graph import create_decision_graph
from app.agents.llm import MockLLMAdapter
from app.agents.market import run_market_agent_node
from app.agents.state import DecisionState
from app.core.config import settings
from app.services.automotive_data import AutomotiveDataService
from app.services.retrieval import KnowledgeBaseRetrievalService, RetrievedEvidence


def _get_live_postgres_session() -> Optional[Session]:
    """Helper to obtain live PostgreSQL session."""
    db_url = os.getenv("DATABASE_URL") or settings.database_url
    if not db_url or "sqlite" in db_url:
        return None
    engine = create_engine(db_url)
    return Session(bind=engine)


@pytest.fixture
def auto_service() -> AutomotiveDataService:
    """Fixture providing AutomotiveDataService bound to live PostgreSQL."""
    sess = _get_live_postgres_session()
    if not sess:
        pytest.skip("Live PostgreSQL database required for integration tests")
    return AutomotiveDataService(session=sess)


@pytest.fixture
def walmart_state() -> DecisionState:
    """Fixture for Walmart retail decision state."""
    return {
        "decision_id": "dec-test-wmt",
        "user_id": "user-test-wmt",
        "title": "Walmart Grocery Margin Review",
        "business_question": "Evaluate retail category growth rates and demand trends.",
        "objective": "Preserve operating margin floor",
        "department": "Merchandising",
        "priority": "medium",
        "domain": "walmart_us",
        "context": "Annual planning",
        "constraints": None,
        "strategic_options": [],
        "active_agents": ["market"],
        "retrieved_evidence": {},
        "citations": [],
        "specialist_findings": {},
        "agent_status": {},
        "agent_errors": {},
        "execution_status": "RUNNING",
        "started_at": "2026-10-26T12:00:00Z",
        "completed_at": None,
    }


@pytest.fixture
def automotive_state() -> DecisionState:
    """Fixture for Automotive BEV decision state."""
    return {
        "decision_id": "dec-test-auto",
        "user_id": "user-test-auto",
        "title": "Ford BEV Segment Strategy",
        "business_question": "Assess Mustang Mach-E and F-150 Lightning 2023 market volumes and positioning against Tesla Model Y.",
        "objective": "Evaluate capital allocation across BEV platforms",
        "department": "Corporate Strategy",
        "priority": "high",
        "domain": "automotive_bev",
        "context": "MY2023 product cycle review",
        "constraints": "Strict factual grounding in public disclosures",
        "strategic_options": [],
        "active_agents": ["market"],
        "retrieved_evidence": {},
        "citations": [],
        "specialist_findings": {},
        "agent_status": {},
        "agent_errors": {},
        "execution_status": "RUNNING",
        "started_at": "2026-10-26T12:00:00Z",
        "completed_at": None,
    }


# ============================================================================
# 1. Automotive Domain Dispatch Integration
# ============================================================================

def test_automotive_domain_dispatch_integration(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """1. Verify automotive domain dispatches to automotive data service and completes."""
    adapter = MockLLMAdapter()

    # Create mock retriever that simulates automotive collection
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = [
        RetrievedEvidence(
            chunk_id="chunk-ford-sales-p1",
            document_id="doc-ford-sales",
            source_id="SRC-FORD-SALES-CY2023",
            text="Ford electric vehicle sales rose 18 percent in 2023 to 72,608 vehicles.",
            page_number=1,
            relevance_score=0.92,
            provenance_class="REAL_PUBLIC_DATA",
            domain="sales",
            industry="automotive",
            title="Ford Motor Company Q4 2023 Sales Release",
            source_url="https://media.ford.com/content/dam/fordmedia/North%20America/US/2024/01/04/sales-release.pdf",
            citation="[Ford Motor Company Q4 2023 Sales Release (SRC-FORD-SALES-CY2023), p. 1 — REAL_PUBLIC_DATA]",
        )
    ]

    update = run_market_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        llm_adapter=adapter,
        automotive_data_service=auto_service,
    )

    assert update["agent_status"]["market"] == "COMPLETED"
    finding = update["specialist_findings"]["market"]
    assert finding["status"] == "COMPLETED"
    assert "72,608" in finding["executive_summary"] or "72,608" in str(finding["findings"])

    # Ensure all 3 required sections exist in findings
    findings_text = "\n".join(finding["findings"])
    assert "--- VERIFIED FACTS ---" in findings_text
    assert "--- DERIVED COMPARISONS (WITH CALCULATION BASIS) ---" in findings_text
    assert "--- EVIDENCE GAPS & LIMITATIONS ---" in findings_text

    # Verify metrics and calculations dictionaries exist
    assert "metrics" in finding
    assert finding["metrics"]["ford_bev_total_us_sales_cy2023"] == 72608
    assert "calculations" in finding
    assert len(finding["calculations"]) >= 4


# ============================================================================
# 2. Walmart Domain Behavior Unchanged
# ============================================================================

def test_walmart_domain_behavior_unchanged(walmart_state: DecisionState):
    """2. Verify Walmart domain preserves existing INSUFFICIENT_EVIDENCE behavior."""
    adapter = MockLLMAdapter()

    # Pass mock retriever returning empty market items
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.retrieve_for_market.return_value = []

    update = run_market_agent_node(
        state=walmart_state,
        retrieval_service=mock_retriever,
        llm_adapter=adapter,
    )

    assert update["agent_status"]["market"] == "INSUFFICIENT_EVIDENCE"
    finding = update["specialist_findings"]["market"]
    assert finding["status"] == "INSUFFICIENT_EVIDENCE"
    assert "Walmart's operating categories" in finding["executive_summary"]
    assert finding["reason"] == "Missing external retail market datasets (US-CENSUS-MRTS, CPI)."
    assert "U.S. Monthly Retail Trade Survey" in finding["missing_evidence"]


# ============================================================================
# 3. Ford Model-Level CY2023 Sales Values and Attribution
# ============================================================================

def test_ford_sales_values_and_source_attribution(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """3. Verify Ford model-level CY2023 sales values, scope, and attribution."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_market_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["market"]
    metrics = finding["metrics"]

    # Verify exact counts from live PostgreSQL table
    assert metrics["ford_mustang_mach_e_us_sales_cy2023"] == 40771
    assert metrics["ford_f150_lightning_us_sales_cy2023"] == 24165
    assert metrics["ford_e_transit_us_sales_cy2023"] == 7672
    assert metrics["ford_bev_total_us_sales_cy2023"] == 72608
    assert metrics["ford_total_vehicles_us_sales_cy2023"] == 1995912

    # Check source attribution in citations
    citations_str = " ".join(finding["citations"])
    assert "SRC-FORD-SALES-CY2023" in citations_str
    assert "SRC-EPA-FUELECONOMY-MY2023" in citations_str


# ============================================================================
# 4. Competitor Disclosures Scope Preservation
# ============================================================================

def test_competitor_global_and_combined_scope_preserved(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """4. Verify competitor figures preserve global/combined scope and are not mislabeled."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_market_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["market"]
    metrics = finding["metrics"]
    findings_text = "\n".join(finding["findings"])

    # Tesla disclosures
    assert metrics["tesla_total_global_deliveries_cy2023"] == 1808581
    assert metrics["tesla_model_3_y_global_deliveries_cy2023"] == 1739707

    # Rivian disclosure
    assert metrics["rivian_total_global_deliveries_cy2023"] == 50122

    # Verify scope distinction is explicitly stated
    assert "GLOBAL_WORLDWIDE" in findings_text
    assert "Tesla reports only combined Model 3/Y global deliveries" in findings_text
    assert "does not disclose standalone Model Y volume or U.S. domestic sales" in findings_text
    assert "Rivian reports only consolidated global deliveries" in findings_text


# ============================================================================
# 5. EPA Configurations Not Treated as Separate Models
# ============================================================================

def test_epa_configurations_not_treated_as_separate_models(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """5. Verify EPA variants are configuration-level records, not counted as separate models."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_market_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["market"]
    metrics = finding["metrics"]
    findings_text = "\n".join(finding["findings"])

    assert metrics["mach_e_epa_configs_count"] == 8
    assert metrics["lightning_epa_configs_count"] == 3
    assert metrics["tesla_model_y_epa_configs_count"] == 3
    assert metrics["rivian_r1t_epa_configs_count"] == 7

    assert "Configurations represent powertrain variants of a single vehicle model, not separate vehicle models." in findings_text


# ============================================================================
# 6. Missing Data Not Converted to Zero
# ============================================================================

def test_missing_data_not_converted_to_zero_or_invented(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """6. Commercial van variants with no light-duty passenger ratings are not falsified as 0 MPGe."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_market_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["market"]
    findings_text = "\n".join(finding["findings"])

    assert "E-Transit is classified as a commercial vehicle and has 0 light-duty passenger configurations in the EPA Fuel Economy Guide" in findings_text


# ============================================================================
# 7. Unsupported Market Share and Growth Claims Rejected
# ============================================================================

def test_unsupported_market_share_or_growth_claims_rejected(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """7. Limitations clearly state that total market share and multi-year growth cannot be inferred."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_market_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["market"]
    limitations = finding["limitations"]

    assert any("market share cannot be calculated" in lim for lim in limitations)
    assert any("Single-year CY2023 reporting precludes multi-year trend growth" in lim for lim in limitations)
    assert any("Ford Model e segment EBIT" in lim for lim in limitations)


# ============================================================================
# 8. Rejection of Silent Fallback to Walmart Collection
# ============================================================================

def test_automotive_retrieval_rejects_walmart_collection_fallback(automotive_state: DecisionState):
    """8. When configured with walmart_knowledge_base, automotive execution fails explicitly."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "walmart_knowledge_base"

    update = run_market_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
    )

    assert update["agent_status"]["market"] == "FAILED"
    finding = update["specialist_findings"]["market"]
    assert finding["status"] == "FAILED"
    assert "Silent fallback to retail knowledge base is rejected" in finding["executive_summary"]
    assert finding["reason"] == "Mismatched Qdrant collection for automotive domain."


# ============================================================================
# 9. Expected State Structure and Insufficient Evidence
# ============================================================================

def test_automotive_insufficient_evidence_when_data_missing(automotive_state: DecisionState):
    """9. Returns INSUFFICIENT_EVIDENCE if structured records are absent from the database."""
    mock_auto_svc = MagicMock(spec=AutomotiveDataService)
    mock_auto_svc.list_models.return_value = []
    mock_auto_svc.get_sales_metrics.return_value = []
    mock_auto_svc.get_epa_configurations.return_value = []

    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_market_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=mock_auto_svc,
    )

    assert update["agent_status"]["market"] == "INSUFFICIENT_EVIDENCE"
    finding = update["specialist_findings"]["market"]
    assert finding["status"] == "INSUFFICIENT_EVIDENCE"
    assert "Missing automotive structured records in database" in finding["reason"]


# ============================================================================
# 10. Graph Execution Compatibility
# ============================================================================

def test_graph_execution_automotive_bev_domain(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """10. Verify create_decision_graph compiles and executes with automotive domain."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    adapter = MockLLMAdapter()

    graph = create_decision_graph(
        retrieval_service=mock_retriever,
        llm_adapter=adapter,
        automotive_data_service=auto_service,
    )

    # Invoke graph with automotive state
    final_state = graph.invoke(automotive_state)

    assert final_state["agent_status"]["market"] == "COMPLETED"
    assert "market" in final_state["specialist_findings"]
    market_finding = final_state["specialist_findings"]["market"]
    assert market_finding["status"] == "COMPLETED"
    assert "metrics" in market_finding


# ============================================================================
# 11. Semantic Accuracy of Derived-Metric Labels (Phase 2F.3.1)
# ============================================================================

def test_semantic_accuracy_of_derived_metric_labels(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """11. Verify semantic accuracy patch: correct labels for sales share and Q4 volume share."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_market_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["market"]
    findings_text = "\n".join(finding["findings"])

    # 1. Check "Ford BEV Share of Ford's 2023 U.S. Vehicle Sales" is present with 3.64%
    assert "Ford BEV Share of Ford's 2023 U.S. Vehicle Sales: Dedicated electric vehicles represented 3.64%" in findings_text
    assert "Fleet Penetration" not in findings_text

    # 2. Check "Q4 Share of Annual Ford BEV Volume" is present with 35.72%
    assert "Q4 Share of Annual Ford BEV Volume: Q4 2023 contributed 35.72%" in findings_text
    # Ensure not labeled as acceleration or growth rate
    assert "Sales Acceleration" not in findings_text
    assert "Volume Weight" not in findings_text

    # Check calculations list keys and values
    calc_map = {c["metric"]: c for c in finding["calculations"]}
    assert "ford_bev_share_of_ford_2023_us_vehicle_sales" in calc_map
    assert calc_map["ford_bev_share_of_ford_2023_us_vehicle_sales"]["value_pct"] == 3.64
    assert calc_map["ford_bev_share_of_ford_2023_us_vehicle_sales"]["basis"] == "72,608 / 1,995,912"

    assert "q4_share_of_annual_ford_bev_volume" in calc_map
    assert calc_map["q4_share_of_annual_ford_bev_volume"]["value_pct"] == 35.72
    assert calc_map["q4_share_of_annual_ford_bev_volume"]["basis"] == "25,937 / 72,608"

