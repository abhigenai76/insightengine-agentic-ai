"""Tests for Phase 2F.4: Customer Behavior Agent Automotive Domain Integration.

Verifies:
1. Domain dispatch selects the automotive path for 'automotive_bev'.
2. Walmart requests retain their existing behavior unchanged.
3. Complaint summaries preserve historical versus retrospective temporal classifications.
4. Raw complaint counts are not presented as failure rates or satisfaction scores.
5. Missing, NULL, and 'Not Rated' safety information remain semantically distinct.
6. Missing data produces an explicit evidence limitation rather than a fabricated conclusion.
7. Automotive retrieval cannot silently fall back to 'walmart_knowledge_base'.
8. Findings preserve available source citations and provenance.
9. The existing LangGraph execution path remains compatible.
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.agents.customer import run_customer_agent_node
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
        "decision_id": "dec-test-wmt-cust",
        "user_id": "user-test-wmt",
        "title": "Walmart Customer Sentiment Analysis",
        "business_question": "Evaluate customer ratings and pickup satisfaction.",
        "objective": "Preserve customer trust and loyalty",
        "department": "Customer Experience",
        "priority": "medium",
        "domain": "walmart_us",
        "context": "Annual CSAT review",
        "constraints": None,
        "strategic_options": [],
        "active_agents": ["customer"],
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
        "decision_id": "dec-test-auto-cust",
        "user_id": "user-test-auto",
        "title": "Ford BEV Product Quality & Safety Review",
        "business_question": "Assess customer-reported product issues for Mustang Mach-E, F-150 Lightning, and Tesla Model Y.",
        "objective": "Identify safety and regulatory quality concerns across EV lines",
        "department": "Quality & Customer Service",
        "priority": "high",
        "domain": "automotive_bev",
        "context": "NHTSA voluntary complaint and recall audit",
        "constraints": "Strict factual grounding without generalizing defect rates",
        "strategic_options": [],
        "active_agents": ["customer"],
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

    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = [
        RetrievedEvidence(
            chunk_id="chunk-ford-warranty-p21",
            document_id="doc-ford-10k",
            source_id="SRC-SEC-FORD-2023-10K",
            text="We are actively managing warranty costs and field service actions to improve vehicle quality.",
            page_number=21,
            relevance_score=0.88,
            provenance_class="REAL_PUBLIC_DATA",
            domain="finance",
            industry="automotive",
            title="Ford Motor Company Form 10-K FY2023",
            source_url="https://example.com/ford-10k",
            citation="[Ford Form 10-K FY2023 (SRC-SEC-FORD-2023-10K), p. 21 — REAL_PUBLIC_DATA]",
        )
    ]

    update = run_customer_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        llm_adapter=adapter,
        automotive_data_service=auto_service,
    )

    assert update["agent_status"]["customer"] == "COMPLETED"
    finding = update["specialist_findings"]["customer"]
    assert finding["status"] == "COMPLETED"
    assert "1,611" in finding["executive_summary"] or "1,611" in str(finding["findings"])

    # Ensure all 3 required sections exist in findings
    findings_text = "\n".join(finding["findings"])
    assert "--- VERIFIED FACTS ---" in findings_text
    assert "--- CAUTIOUS INFERENCES & DERIVED OBSERVATIONS ---" in findings_text
    assert "--- EVIDENCE GAPS & LIMITATIONS ---" in findings_text

    # Verify metrics and calculations exist
    assert "metrics" in finding
    assert finding["metrics"]["total_complaints_all_models"] == 1611
    assert finding["metrics"]["total_recalls_all_models"] == 36
    assert "calculations" in finding
    assert len(finding["calculations"]) >= 4


# ============================================================================
# 2. Walmart Domain Behavior Unchanged
# ============================================================================

def test_walmart_domain_behavior_unchanged(walmart_state: DecisionState):
    """2. Verify Walmart domain preserves existing INSUFFICIENT_EVIDENCE behavior."""
    adapter = MockLLMAdapter()
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.retrieve_for_customer.return_value = []

    update = run_customer_agent_node(
        state=walmart_state,
        retrieval_service=mock_retriever,
        llm_adapter=adapter,
    )

    assert update["agent_status"]["customer"] == "INSUFFICIENT_EVIDENCE"
    finding = update["specialist_findings"]["customer"]
    assert finding["status"] == "INSUFFICIENT_EVIDENCE"
    assert "verified empirical customer review datasets" in finding["executive_summary"]
    assert finding["reason"] == "Missing verified public customer review dataset."
    assert "Walmart customer product reviews" in finding["missing_evidence"]


# ============================================================================
# 3. Complaint Summaries Preserve Temporal Classifications
# ============================================================================

def test_complaint_summaries_preserve_temporal_classification(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """3. Verify complaint summaries reconcile to 1,611 total (646 historical, 965 retrospective)."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_customer_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["customer"]
    metrics = finding["metrics"]

    # Historical vs retrospective counts
    assert metrics["ford_mustang_mach_e_total_complaints"] == 123
    assert metrics["ford_mustang_mach_e_historical_complaints"] == 26
    assert metrics["ford_mustang_mach_e_retrospective_complaints"] == 97

    assert metrics["ford_f150_lightning_total_complaints"] == 205
    assert metrics["ford_f150_lightning_historical_complaints"] == 44
    assert metrics["ford_f150_lightning_retrospective_complaints"] == 161

    assert metrics["ford_e_transit_total_complaints"] == 59
    assert metrics["ford_e_transit_historical_complaints"] == 9
    assert metrics["ford_e_transit_retrospective_complaints"] == 50

    assert metrics["tesla_model_y_total_complaints"] == 1171
    assert metrics["tesla_model_y_historical_complaints"] == 553
    assert metrics["tesla_model_y_retrospective_complaints"] == 618

    assert metrics["rivian_r1t_total_complaints"] == 38
    assert metrics["rivian_r1t_historical_complaints"] == 14
    assert metrics["rivian_r1t_retrospective_complaints"] == 24
    assert metrics["rivian_edv_700_total_complaints"] == 15

    # Sum check
    assert metrics["total_complaints_all_models"] == 1611


# ============================================================================
# 4. Raw Complaints Not Presented as Failure Rates or Satisfaction Scores
# ============================================================================

def test_complaints_not_presented_as_failure_rates_or_satisfaction_scores(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """4. Verify complaints are explicitly stated to be voluntary regulatory filings, not CSAT or defect rates."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_customer_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["customer"]
    findings_text = "\n".join(finding["findings"])

    assert "Complaints are Voluntary Regulatory Filings, NOT Customer Satisfaction Surveys" in findings_text
    assert "Raw Complaint Counts are NOT Comparable Defect Rates" in findings_text
    assert "Because cumulative on-road registration denominators are not present" in findings_text
    assert "models cannot be ranked by reliability or defect prevalence using raw counts" in findings_text


# ============================================================================
# 5. Missing, NULL, and 'Not Rated' Safety Ratings Semantically Distinct
# ============================================================================

def test_safety_ratings_distinguish_not_rated_from_null_and_numerical(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """5. Verify 'Not Rated' is preserved and distinct from numerical 5-star ratings or commercial exemption."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_customer_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["customer"]
    metrics = finding["metrics"]
    findings_text = "\n".join(finding["findings"])

    # Numerical ratings
    assert metrics["f150_lightning_overall_safety_rating"] == "5"
    assert metrics["tesla_model_y_overall_safety_rating"] == "5"

    # 'Not Rated' string preserved (NOT coerced to None or 0)
    assert metrics["mach_e_overall_safety_rating"] == "Not Rated"
    assert metrics["e_transit_overall_safety_rating"] == "Not Rated"
    assert metrics["rivian_r1t_overall_safety_rating"] == "Not Rated"

    # Semantic clarity and distinctions
    assert "Distinct Semantics of 'Not Rated', Missing, and Null Ratings" in findings_text
    # 1. R1T described as 38 total, 14 historical and 24 retrospective
    assert "Rivian R1T recorded 38 total complaints (14 historical, 24 retrospective" in findings_text
    # 2. E-Transit is described as having an NCAP record with explicitly published 'Not Rated' categories
    assert "Ford E-Transit: An official NHTSA NCAP record exists for the 2023 Ford Transit Van BEV CV RWD, Vehicle ID 17340" in findings_text
    assert "SRC-NHTSA-SAFETY-FORD-ETRANSIT-MY2023" in findings_text
    # 3. The narrative does not infer that E-Transit was never tested, was exempt, or failed testing
    assert "must not be interpreted as a zero score, a crash-test failure, proof of a structural deficiency, or proof that testing never occurred" in findings_text
    assert "FMVSS exemption" not in findings_text
    assert "commercial class exemption" not in findings_text
    # 4. EDV 700's missing acquired record is not treated as equivalent to E-Transit's 'Not Rated' record
    assert "Rivian EDV 700: No NCAP rating record is present in the acquired dataset (missing record within the acquired dataset, not proof that the vehicle has never been tested" in findings_text
    # 5. Mach-E's category-specific rating distinctions remain intact
    assert "Ford Mustang Mach-E carries an Overall rating of 'Not Rated' while preserving category-specific ratings (Front: 'Not Rated', Side: 5, Rollover: 5" in findings_text
    # 6. Existing source citations and provenance are preserved
    assert any("SRC-NHTSA-SAFETY-FORD-ETRANSIT-MY2023" in c for c in finding["citations"])


# ============================================================================
# 6. Missing Data Produces Explicit Limitations
# ============================================================================

def test_missing_data_produces_explicit_evidence_limitation(automotive_state: DecisionState):
    """6. When structured complaint records are absent, returns INSUFFICIENT_EVIDENCE with explicit missing evidence."""
    mock_auto_svc = MagicMock(spec=AutomotiveDataService)
    mock_auto_svc.list_models.return_value = []
    mock_auto_svc.get_complaint_summaries.return_value = []
    mock_auto_svc.get_recall_summaries.return_value = []
    mock_auto_svc.get_safety_ratings.return_value = []

    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_customer_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=mock_auto_svc,
    )

    assert update["agent_status"]["customer"] == "INSUFFICIENT_EVIDENCE"
    finding = update["specialist_findings"]["customer"]
    assert finding["status"] == "INSUFFICIENT_EVIDENCE"
    assert "Missing automotive structured records in database" in finding["reason"]
    assert "NHTSA consumer complaints and recall summaries in database" in finding["missing_evidence"]


# ============================================================================
# 7. Rejection of Silent Fallback to Walmart Collection
# ============================================================================

def test_automotive_retrieval_rejects_walmart_collection_fallback(automotive_state: DecisionState):
    """7. When configured with walmart_knowledge_base, automotive execution fails explicitly."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "walmart_knowledge_base"

    update = run_customer_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
    )

    assert update["agent_status"]["customer"] == "FAILED"
    finding = update["specialist_findings"]["customer"]
    assert finding["status"] == "FAILED"
    assert "Silent fallback to retail knowledge base is rejected" in finding["executive_summary"]
    assert finding["reason"] == "Mismatched Qdrant collection for automotive domain."


# ============================================================================
# 8. Findings Preserve Source Citations and Provenance
# ============================================================================

def test_findings_preserve_source_citations_and_provenance(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """8. Verify all required source citations and provenance tags are preserved."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_customer_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["customer"]
    citations_str = " ".join(finding["citations"])

    assert "SRC-NHTSA-COMPLAINTS-FORD-MACHE-MY2023" in citations_str
    assert "SRC-NHTSA-COMPLAINTS-FORD-F150LIGHTNING-MY2023" in citations_str
    assert "SRC-NHTSA-COMPLAINTS-FORD-ETRANSIT-MY2023" in citations_str
    assert "SRC-NHTSA-COMPLAINTS-TESLA-MODELY-MY2023" in citations_str
    assert "SRC-NHTSA-COMPLAINTS-RIVIAN-R1T-MY2023" in citations_str
    assert "SRC-NHTSA-COMPLAINTS-RIVIAN-EDV700-MY2023" in citations_str
    assert "SRC-NHTSA-SAFETY-FORD-F150LIGHTNING-MY2023" in citations_str
    assert "SRC-NHTSA-SAFETY-TESLA-MODELY-MY2023" in citations_str
    assert "SRC-NHTSA-SAFETY-FORD-MACHE-MY2023" in citations_str
    assert "REAL_PUBLIC_DATA" in citations_str


# ============================================================================
# 9. Graph Execution Compatibility
# ============================================================================

def test_graph_execution_automotive_customer_path(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """9. Verify create_decision_graph compiles and executes Customer agent with automotive domain."""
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

    assert final_state["agent_status"]["customer"] == "COMPLETED"
    assert "customer" in final_state["specialist_findings"]
    customer_finding = final_state["specialist_findings"]["customer"]
    assert customer_finding["status"] == "COMPLETED"
    assert "metrics" in customer_finding
    assert customer_finding["metrics"]["total_complaints_all_models"] == 1611


# ============================================================================
# 10. Temporal Complaint Proportions Not Comparative Rates
# ============================================================================

def test_temporal_complaint_proportions_not_presented_as_comparative_rates(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """10. Verify temporal complaint proportions (Ford 20.41%, Tesla Model Y 47.22%) are guarded against comparative misinterpretation."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_customer_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["customer"]
    findings_text = "\n".join(finding["findings"])

    # 1. Proportions of acquired complaint records classified as CY2023 historical
    assert "20.41%" in findings_text
    assert "47.22%" in findings_text
    assert "proportion classified as CY2023 historical" in findings_text or "Proportions of complaints classified as CY2023 historical" in findings_text

    # 2. Ford combines 3 models, Tesla represents Model Y alone
    assert "combining three distinct models" in findings_text
    assert "Tesla Model Y alone" in findings_text or "Tesla Model Y (for a single model)" in findings_text or "Tesla Model Y 47.22% for a single model" in findings_text

    # 3. Not complaint rates, defect rates, reliability scores, or satisfaction measures
    assert "They are not complaint rates, defect rates, reliability scores, or customer satisfaction measures" in findings_text

    # 4. Cannot establish customer experience or reliability without denominators
    assert "cannot establish which product has better customer experience or reliability" in findings_text
    assert "compatible vehicle-exposure denominators" in findings_text

    # 5. Calculations dictionary preserves exact inputs and metrics
    calc_map = {c["metric"]: c for c in finding["calculations"]}
    assert "ford_bev_historical_complaint_share" in calc_map
    assert calc_map["ford_bev_historical_complaint_share"]["value_pct"] == 20.41
    assert calc_map["ford_bev_historical_complaint_share"]["basis"] == "79 / 387"
    assert "tesla_historical_complaint_share" in calc_map
    assert calc_map["tesla_historical_complaint_share"]["value_pct"] == 47.22
    assert calc_map["tesla_historical_complaint_share"]["basis"] == "553 / 1171"


# ============================================================================
# 11. OTA Remedies Described as Recorded Observations Only
# ============================================================================

def test_ota_remedies_described_as_observations_without_comparative_effectiveness_inferences(automotive_state: DecisionState, auto_service: AutomotiveDataService):
    """11. Verify OTA recall remedies are presented as observations, rejecting inferences of reliance, effectiveness, or quality."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_customer_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["customer"]
    findings_text = "\n".join(finding["findings"])

    # 1. Described as recorded recall-remedy observations only
    assert "Recorded Recall-Remedy Observations" in findings_text
    assert "recorded recall-remedy observations only" in findings_text

    # 2. Rejection of comparative manufacturer reliance, remedy effectiveness, or overall product quality inferences
    assert "Raw remedy counts alone do not permit inferences regarding comparative manufacturer reliance, remedy effectiveness, or overall product quality" in findings_text
    assert "Raw counts must not be interpreted as evidence of comparative manufacturer reliance, remedy effectiveness, or overall vehicle quality" in findings_text

    # 3. Retains model identities, recall counts, source provenance, temporal classifications
    assert "Tesla Model Y (11 OTA remedies out of 17 total recalls; 8 historical, 9 retrospective; SRC-NHTSA-RECALLS-TESLA-MODELY-MY2023)" in findings_text
    assert "Ford Mustang Mach-E (1 OTA remedy out of 6 total recalls; 0 historical, 6 retrospective; SRC-NHTSA-RECALLS-FORD-MACHE-MY2023)" in findings_text
    assert "Ford F-150 Lightning (0 OTA remedies out of 2 total recalls; 2 historical, 0 retrospective; SRC-NHTSA-RECALLS-FORD-F150LIGHTNING-MY2023)" in findings_text
    assert "Ford E-Transit (0 OTA remedies out of 1 total recall; 0 historical, 1 retrospective; SRC-NHTSA-RECALLS-FORD-ETRANSIT-MY2023)" in findings_text

