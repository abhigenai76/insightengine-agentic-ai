"""Tests for Phase 2F.5: Competitor Intelligence Agent Automotive Domain Integration.

Verifies:
1. Automotive domain dispatch and unchanged Walmart behavior.
2. The three segment-specific competitor pairings:
   - Electric SUV: Ford Mustang Mach-E vs. Tesla Model Y
   - Electric pickup: Ford F-150 Lightning vs. Rivian R1T
   - Commercial electric van: Ford E-Transit vs. Rivian EDV 700
3. Preservation of geographic scope, reporting period, and disclosure level.
4. Prevention of fabricated individual-model sales and unsupported market-share claims.
5. Correct handling of EPA configurations and commercial-vehicle data gaps.
6. Complaint, recall, and safety evidence not being misrepresented as reliability or satisfaction measurements.
7. Source citations and provenance being preserved.
8. Automotive retrieval rejecting silent fallback to the Walmart collection.
9. Compatibility with existing LangGraph execution and output types.
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.agents.competitor import run_competitor_agent_node
from app.agents.graph import create_decision_graph
from app.agents.llm import MockLLMAdapter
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
        "decision_id": "dec-test-wmt-comp",
        "user_id": "user-test-wmt",
        "title": "Walmart Retail Competitor Positioning",
        "business_question": "Evaluate Target and Amazon competitive pricing strategies.",
        "objective": "Assess grocery and retail competitive threats",
        "department": "Strategy",
        "priority": "medium",
        "domain": "walmart_us",
        "context": "Annual retail landscape review",
        "constraints": None,
        "strategic_options": [],
        "active_agents": ["competitor"],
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
        "decision_id": "dec-test-auto-comp",
        "user_id": "user-test-auto",
        "title": "Ford BEV Competitor Positioning & Investment Prioritization",
        "business_question": "Which Ford EV product or product segment should Ford prioritize for strategic investment and market focus, based on verified market performance, customer-reported product issues, competitive positioning, and Ford's financial capacity?",
        "objective": "Evaluate competitive positioning across Electric SUV, Electric Pickup, and Commercial Electric Van segments",
        "department": "Corporate Strategy",
        "priority": "high",
        "domain": "automotive_bev",
        "context": "FY2023 competitor benchmarking against Tesla and Rivian",
        "constraints": "Strict factual grounding with non-comparable volume safeguards",
        "strategic_options": [],
        "active_agents": ["competitor"],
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
# 1. Automotive Domain Dispatch & Unchanged Walmart Behavior
# ============================================================================

def test_automotive_domain_dispatch_and_unchanged_walmart_behavior(
    automotive_state: DecisionState,
    walmart_state: DecisionState,
    auto_service: AutomotiveDataService,
):
    """1. Verify domain dispatch selects automotive path for automotive_bev and preserves Walmart behavior."""
    adapter = MockLLMAdapter()

    # A. Automotive Execution
    mock_retriever_auto = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever_auto.vector_store = MagicMock()
    mock_retriever_auto.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever_auto.retrieve_for_automotive.return_value = [
        RetrievedEvidence(
            chunk_id="chunk-tsla-comp-p12",
            document_id="doc-tsla-10k",
            source_id="SRC-SEC-TSLA-2023-10K",
            text="We face strong competition in our automotive business from traditional OEMs and new EV entrants.",
            page_number=12,
            relevance_score=0.85,
            provenance_class="REAL_PUBLIC_DATA",
            domain="company",
            industry="automotive",
            title="Tesla Form 10-K FY2023",
            source_url="https://example.com/tsla-10k",
            citation="[Tesla Form 10-K FY2023 (SRC-SEC-TSLA-2023-10K), p. 12 — REAL_PUBLIC_DATA]",
        )
    ]

    update_auto = run_competitor_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever_auto,
        llm_adapter=adapter,
        automotive_data_service=auto_service,
    )

    assert update_auto["agent_status"]["competitor"] == "COMPLETED"
    finding_auto = update_auto["specialist_findings"]["competitor"]
    assert finding_auto["status"] == "COMPLETED"
    assert "Tesla Model Y" in finding_auto["executive_summary"]
    assert "Rivian R1T" in finding_auto["executive_summary"]
    assert "E-Transit" in finding_auto["executive_summary"]

    # B. Walmart Execution (Preserves unchanged behavior)
    mock_retriever_wmt = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever_wmt.retrieve_for_competitor.return_value = []

    update_wmt = run_competitor_agent_node(
        state=walmart_state,
        retrieval_service=mock_retriever_wmt,
        llm_adapter=adapter,
    )

    assert update_wmt["agent_status"]["competitor"] == "INSUFFICIENT_EVIDENCE"
    finding_wmt = update_wmt["specialist_findings"]["competitor"]
    assert finding_wmt["status"] == "INSUFFICIENT_EVIDENCE"
    assert "independent peer competitor filings" in finding_wmt["executive_summary"]
    assert finding_wmt["reason"] == "Missing independent competitor SEC filings and pricing data."


# ============================================================================
# 2. Three Segment-Specific Competitor Pairings
# ============================================================================

def test_three_segment_specific_competitor_pairings(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """2. Verify analysis maintains three distinct segment pairings without cross-segment substitution."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_competitor_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["competitor"]
    findings_text = "\n".join(finding["findings"])

    # Segment 1: Electric SUV
    assert "Segment 1 (Electric SUV)" in findings_text
    assert "Mustang Mach-E" in findings_text
    assert "Tesla Model Y" in findings_text

    # Segment 2: Electric Pickup
    assert "Segment 2 (Electric Pickup)" in findings_text
    assert "F-150 Lightning" in findings_text
    assert "Rivian R1T" in findings_text

    # Segment 3: Commercial Electric Van
    assert "Segment 3 (Commercial Electric Van)" in findings_text
    assert "E-Transit" in findings_text
    assert "Rivian EDV 700" in findings_text


# ============================================================================
# 3. Preservation of Geographic Scope, Reporting Period, and Disclosure Level
# ============================================================================

def test_preservation_of_geographic_scope_period_and_disclosure_level(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """3. Verify Ford domestic U.S. sales, Tesla global Model 3/Y, and Rivian global company disclosures are preserved."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_competitor_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["competitor"]
    findings_text = "\n".join(finding["findings"])
    metrics = finding["metrics"]

    # Ford individual model U.S. sales
    assert metrics["ford_mustang_mach_e_us_sales_2023"] == 40771
    assert metrics["ford_f150_lightning_us_sales_2023"] == 24165
    assert metrics["ford_e_transit_us_sales_2023"] == 7672
    assert "domestic U.S. sales" in findings_text

    # Tesla worldwide combined Model 3/Y and company total
    assert metrics["tesla_model_3_y_global_deliveries_2023"] == 1739707
    assert metrics["tesla_company_global_deliveries_2023"] == 1808581
    assert "combined global deliveries for Model 3/Y" in findings_text

    # Rivian worldwide company deliveries
    assert metrics["rivian_company_global_deliveries_2023"] == 50122
    assert "total company deliveries worldwide" in findings_text


# ============================================================================
# 4. Prevention of Fabricated Competitor Model Sales & Market Share Claims
# ============================================================================

def test_prevention_of_fabricated_competitor_sales_and_market_share_claims(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """4. Verify apples-to-apples non-comparability explanation and absence of fabricated competitor model sales."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_competitor_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["competitor"]
    findings_text = "\n".join(finding["findings"])

    assert "Incompatible Volume Disclosures Prohibit Direct Market Share Calculation" in findings_text
    assert "an apples-to-apples sales or market share comparison cannot be calculated" in findings_text
    assert "Standalone competitor model sales or U.S. volumes cannot be manufactured" in findings_text

    # Confirm non-calculable entry in calculations
    non_calc_entries = [c for c in finding["calculations"] if c["metric"] == "us_sales_market_share_comparisons"]
    assert len(non_calc_entries) == 1
    assert "NON_CALCULABLE" in non_calc_entries[0]["formula"]


# ============================================================================
# 5. Handling of EPA Configurations & Commercial Van Data Gaps
# ============================================================================

def test_epa_configurations_and_commercial_vehicle_data_gaps(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """5. Verify EPA configs treated as variants; van absence from passenger FEG is explained, not zero range/efficiency."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_competitor_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["competitor"]
    metrics = finding["metrics"]
    findings_text = "\n".join(finding["findings"])

    # Variant counts
    assert metrics["ford_mustang_mach_e_epa_variants_count"] == 8
    assert metrics["tesla_model_y_epa_variants_count"] == 3
    assert metrics["ford_f150_lightning_epa_variants_count"] == 3
    assert metrics["rivian_r1t_epa_variants_count"] == 7
    assert metrics["ford_e_transit_passenger_epa_variants_count"] == 0
    assert metrics["rivian_edv_700_passenger_epa_variants_count"] == 0

    # Range and MPGe spans
    assert metrics["ford_mustang_mach_e_epa_range_min"] == 224
    assert metrics["ford_mustang_mach_e_epa_range_max"] == 312
    assert metrics["tesla_model_y_epa_range_min"] == 279
    assert metrics["tesla_model_y_epa_range_max"] == 330

    # Commercial vehicle explanation
    assert "Commercial Vehicle Data Interpretation" in findings_text
    assert "absence of light-duty passenger EPA FEG ratings" in findings_text
    assert "does not indicate zero range, zero efficiency, or defective safety performance" in findings_text


# ============================================================================
# 6. Complaints, Recalls, and Safety Not Misrepresented
# ============================================================================

def test_complaints_recalls_and_safety_not_misrepresented(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """6. Verify complaints and recalls are explicitly barred from being cited as reliability or satisfaction scores."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_competitor_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["competitor"]
    findings_text = "\n".join(finding["findings"])

    assert "Complaints and Recalls are Voluntary Regulatory Filings, NOT Reliability Scores" in findings_text
    assert "Neither metric can be used to rank competitor reliability, product failure rates, or customer satisfaction scores" in findings_text
    assert "without cumulative on-road vehicle exposure denominators" in findings_text


# ============================================================================
# 7. Source Citations & Provenance Preservation
# ============================================================================

def test_source_citations_and_provenance_preservation(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """7. Verify source citations and REAL_PUBLIC_DATA provenance tags are present in outputs."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_competitor_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["competitor"]
    citations_str = " ".join(finding["citations"])

    assert "SRC-FORD-SALES-CY2023" in citations_str
    assert "SRC-SEC-TSLA-2023-DELIVERIES-8K-EX99" in citations_str
    assert "SRC-SEC-RIVN-2023-DELIVERIES-8K-EX99" in citations_str
    assert "SRC-EPA-FEG-2023" in citations_str
    assert "SRC-SEC-TSLA-2023-10K" in citations_str
    assert "SRC-SEC-RIVN-2023-10K" in citations_str
    assert "SRC-SEC-FORD-2023-10K" in citations_str
    assert "REAL_PUBLIC_DATA" in citations_str


# ============================================================================
# 8. Rejection of Silent Fallback to Walmart Collection
# ============================================================================

def test_automotive_retrieval_rejects_walmart_collection_fallback(automotive_state: DecisionState):
    """8. When configured with walmart_knowledge_base, automotive execution fails explicitly."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "walmart_knowledge_base"

    update = run_competitor_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
    )

    assert update["agent_status"]["competitor"] == "FAILED"
    finding = update["specialist_findings"]["competitor"]
    assert finding["status"] == "FAILED"
    assert "Silent fallback to retail knowledge base is rejected" in finding["executive_summary"]
    assert finding["reason"] == "Mismatched Qdrant collection for automotive domain."


# ============================================================================
# 9. LangGraph Execution Compatibility
# ============================================================================

def test_graph_execution_automotive_competitor_path(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """9. Verify create_decision_graph compiles and executes Competitor agent with automotive domain."""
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

    assert final_state["agent_status"]["competitor"] == "COMPLETED"
    assert "competitor" in final_state["specialist_findings"]
    competitor_finding = final_state["specialist_findings"]["competitor"]
    assert competitor_finding["status"] == "COMPLETED"
    assert "metrics" in competitor_finding
    assert competitor_finding["metrics"]["ford_mustang_mach_e_us_sales_2023"] == 40771
    assert competitor_finding["metrics"]["tesla_model_3_y_global_deliveries_2023"] == 1739707
    assert competitor_finding["metrics"]["rivian_company_global_deliveries_2023"] == 50122


# ============================================================================
# 10. Phase 2F.5.2 Semantic Precision Guardrails
# ============================================================================

def test_complaint_count_scope_explicitly_bounded_to_ford_bev_portfolio(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """10A. Verify complaint volume is strictly scoped to Ford BEV portfolio and not asserted against Rivian EDV 700."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_competitor_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["competitor"]
    exec_summary = finding["executive_summary"]
    findings_text = "\n".join(finding["findings"])

    # Must contain exact scoped phrase
    assert "Lowest complaint volume across Ford's BEV portfolio (59 acquired records)" in exec_summary

    # Must NOT contain unqualified claim that E-Transit has lowest complaints overall
    assert "lowest complaint volume (59)," not in exec_summary
    assert "lowest complaint total (59)" not in findings_text

    # Must not claim or imply fewer complaints than Rivian EDV 700 (which has 15 acquired records)
    assert "noting Rivian EDV 700 has 15 acquired records" in findings_text
    assert "across Ford's BEV portfolio" in findings_text


def test_commercial_electric_van_leadership_scope_and_attribution(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """10B. Verify van leadership requires explicit attribution, period, geographic scope, and non-ranking gap."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_competitor_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["competitor"]
    exec_summary = finding["executive_summary"]
    findings_text = "\n".join(finding["findings"])

    # Prevent unsupported overall commercial van volume claim
    assert "leading U.S. commercial van volume" not in exec_summary

    # Prevent unattributed market-wide leadership claim
    assert "E-Transit leads domestic commercial electric van sales" not in findings_text

    # Require explicit source attribution, reporting period CY2023, and U.S. scope
    assert "reported by Ford as America's best-selling electric van nameplate in CY2023; SRC-FORD-SALES-CY2023" in exec_summary
    assert "7,672 U.S. sales in CY2023" in exec_summary

    # Require explicit statement that complete market-wide model ranking cannot be established
    assert "complete market-wide" in findings_text
    assert "ranking cannot be established from the available dataset" in findings_text
    limitations_text = "\n".join(finding["limitations"])
    assert "complete market-wide commercial electric van model ranking cannot be established" in limitations_text


def test_rivian_financial_terminology_distinguishes_net_loss_from_cash_burn(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """10C. Verify Rivian FY2023 financial figure is strictly net loss and not conflated with cash burn."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_competitor_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["competitor"]
    exec_summary = finding["executive_summary"]
    findings_text = "\n".join(finding["findings"])

    # Must NOT conflate net loss with cash burn or capital burn anywhere
    assert "cash burn" not in exec_summary.lower()
    assert "capital burn" not in exec_summary.lower()
    assert "cash burn" not in findings_text.lower()
    assert "capital burn" not in findings_text.lower()

    # Must describe Rivian's FY2023 figure as net loss
    assert "net loss" in exec_summary
    assert "5,432.0M" in findings_text or "5,432.0M net loss" in findings_text or "-$5,432.0M" in findings_text
    assert "consolidated net loss; SRC-SEC-RIVN-2023-10K" in findings_text

