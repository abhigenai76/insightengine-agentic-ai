"""Tests for Phase 2F.6 & Phase 2F.6.1: Finance Analysis Agent Automotive Domain Integration.

Verifies:
1. Domain dispatch for automotive_bev and unchanged Walmart behavior.
2. Retrieval of company- and segment-level financial records across Ford, Tesla, Rivian, and GM.
3. Correct reporting of fiscal year (FY2023), accounting measures, units, and source provenance.
4. Strict separation of EBIT, net income, and cash-flow terminology (preventing "cash burn").
5. Prevention of unsupported model-level profitability or margin allocation.
6. Correct handling of missing and NULL financial metrics.
7. Rejection of unsupported forecasts and investment-return calculations.
8. Preservation of deterministic finance/simulation engine behavior and interfaces.
9. Prevention of silent fallback to walmart_knowledge_base.
10. Compatibility with the existing LangGraph path, state, and SpecialistFinding output contract.

Phase 2F.6.1 Specific Guardrails:
11. Ford operating cash flow ($14,918M), capital spending ($8,236M), derived FCF ($6,682M), and Company Adjusted FCF ($6,801M).
12. Rivian net cash used in operating activities (-$4,866M) and derived FCF (-$5,892M).
13. Tesla consolidated net income ($14,974M) vs. net income attributable to common stockholders ($14,997M).
14. Rivian cash & cash equivalents ($7,857M) vs. total liquidity ($10,468M).
15. Ford segment EBIT comparison (3.12x) as an arithmetic comparison, avoiding "non-EV operating profit" or "cash coverage" claims.
"""

from __future__ import annotations

import os
from decimal import Decimal
from typing import Any, Dict, List, Optional
from unittest.mock import MagicMock

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.agents.finance import (
    ExtractedFinancialData,
    _run_automotive_finance_agent,
    _run_walmart_finance_agent,
    compute_deterministic_financial_metrics,
    run_finance_agent_node,
)
from app.agents.graph import create_decision_graph
from app.agents.llm import MockLLMAdapter
from app.agents.state import DecisionState
from app.core.config import settings
from app.services.automotive_data import AutomotiveDataService
from app.services.retrieval import KnowledgeBaseRetrievalService, RetrievedEvidence
from app.simulation.calculations import calculate_simulation_metrics
from app.simulation.models import BaselineFinancialMetrics, SimulationInputItem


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
        "decision_id": "dec-test-wmt-fin",
        "user_id": "user-test-wmt",
        "title": "Walmart Consolidated FY2024 Financial Performance",
        "business_question": "Evaluate Walmart net sales, operating margins, and segment revenue contributions.",
        "objective": "Assess retail operating profitability across Walmart US, International, and Sam's Club",
        "department": "Finance",
        "priority": "medium",
        "domain": "walmart_us",
        "context": "Annual retail financial review",
        "constraints": None,
        "strategic_options": [],
        "active_agents": ["finance"],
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
        "decision_id": "dec-test-auto-fin",
        "user_id": "user-test-auto",
        "title": "Ford BEV Financial Capacity & Segment Context Evaluation",
        "business_question": "Which Ford EV product or product segment should Ford prioritize for strategic investment and market focus, based on verified market performance, customer-reported product issues, competitive positioning, and Ford's financial capacity?",
        "objective": "Evaluate Ford consolidated and segment financial capacity, EV scaling losses, and competitor context",
        "department": "Corporate Strategy & Finance",
        "priority": "high",
        "domain": "automotive_bev",
        "context": "FY2023 Form 10-K financial benchmarking",
        "constraints": "Strict factual grounding without vehicle-level margin manufacturing",
        "strategic_options": [],
        "active_agents": ["finance"],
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

def test_automotive_finance_domain_dispatch_and_unchanged_walmart_behavior(
    automotive_state: DecisionState,
    walmart_state: DecisionState,
    auto_service: AutomotiveDataService,
):
    """1. Verify domain dispatch routes to automotive path for automotive_bev and preserves Walmart behavior."""
    adapter = MockLLMAdapter()

    # A. Automotive Execution
    mock_retriever_auto = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever_auto.vector_store = MagicMock()
    mock_retriever_auto.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever_auto.retrieve_for_automotive.return_value = [
        RetrievedEvidence(
            chunk_id="chunk-ford-fin-p48",
            document_id="doc-ford-10k",
            source_id="SRC-SEC-FORD-2023-10K",
            text="Ford Model e revenue was $5,897 million with an EBIT loss of $(4,701) million.",
            page_number=48,
            relevance_score=0.92,
            provenance_class="REAL_PUBLIC_DATA",
            domain="company",
            industry="automotive",
            title="Ford Motor Company 2023 Form 10-K",
            source_url="https://example.com/ford-10k",
            citation="[Ford Motor Company 2023 Form 10-K (SRC-SEC-FORD-2023-10K), p. 48 — REAL_PUBLIC_DATA]",
        )
    ]

    update_auto = run_finance_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever_auto,
        llm_adapter=adapter,
        automotive_data_service=auto_service,
    )

    assert update_auto["agent_status"]["finance"] == "COMPLETED"
    finding_auto = update_auto["specialist_findings"]["finance"]
    assert finding_auto["status"] == "COMPLETED"
    assert "Ford Model e" in finding_auto["executive_summary"]
    assert "176,191" in finding_auto["executive_summary"] or "176,191.0M" in finding_auto["executive_summary"]
    assert "4,701" in finding_auto["executive_summary"] or "4,701.0M" in finding_auto["executive_summary"]

    # B. Walmart Execution (Preserves unchanged behavior when evidence provided)
    mock_retriever_wmt = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever_wmt.retrieve_for_finance.return_value = [
        RetrievedEvidence(
            chunk_id="chunk-wmt-1",
            document_id="doc-wmt-1",
            source_id="SRC-WMT-10K",
            text="Walmart total revenue was $648.1 billion, with net sales of $642.6 billion and operating income of $27.0 billion.",
            page_number=50,
            relevance_score=0.9,
            provenance_class="REAL_PUBLIC_DATA",
            domain="company",
            industry="retail",
            title="Walmart Form 10-K",
            source_url="https://example.com/wmt",
            citation="[Walmart Form 10-K]",
        )
    ]

    update_wmt = run_finance_agent_node(
        state=walmart_state,
        retrieval_service=mock_retriever_wmt,
        llm_adapter=adapter,
    )

    assert update_wmt["agent_status"]["finance"] == "COMPLETED"
    finding_wmt = update_wmt["specialist_findings"]["finance"]
    assert finding_wmt["status"] == "COMPLETED"
    assert "648.1B" in finding_wmt["executive_summary"]


# ============================================================================
# 2. Retrieval of Company- and Segment-Level Financial Records
# ============================================================================

def test_automotive_finance_company_and_segment_retrieval(
    automotive_state: DecisionState,
    auto_service: AutomotiveDataService,
):
    """2. Verify all 7 financial records (Ford consolidated & segments, Tesla, Rivian, GM) are retrieved."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_finance_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["finance"]
    metrics = finding["metrics"]

    # Verify presence of all entities
    assert "ford_consolidated_revenue_million_usd" in metrics
    assert "ford_model_e_revenue_million_usd" in metrics
    assert "ford_model_e_ebit_loss_million_usd" in metrics
    assert "ford_blue_revenue_million_usd" in metrics
    assert "ford_blue_ebit_million_usd" in metrics
    assert "ford_pro_revenue_million_usd" in metrics
    assert "ford_pro_ebit_million_usd" in metrics
    assert "tesla_revenue_million_usd" in metrics
    assert "rivian_revenue_million_usd" in metrics
    assert "gm_revenue_million_usd" in metrics

    # Verify exact known FY2023 values
    assert metrics["ford_consolidated_revenue_million_usd"] == 176191.0
    assert metrics["ford_model_e_revenue_million_usd"] == 5897.0
    assert metrics["ford_model_e_ebit_loss_million_usd"] == -4701.0
    assert metrics["ford_blue_ebit_million_usd"] == 7462.0
    assert metrics["ford_pro_ebit_million_usd"] == 7222.0
    assert metrics["tesla_consolidated_net_income_million_usd"] == 14974.0
    assert metrics["tesla_net_income_attributable_to_common_stockholders_million_usd"] == 14997.0
    assert metrics["rivian_net_loss_million_usd"] == -5432.0


# ============================================================================
# 3. Correct Reporting of Period, Measures, Units, and Provenance
# ============================================================================

def test_reporting_period_units_accounting_measure_and_provenance(
    automotive_state: DecisionState,
    auto_service: AutomotiveDataService,
):
    """3. Verify explicit reporting period (FY2023), units (USD Millions), and source provenance citations."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_finance_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["finance"]
    citations = finding["citations"]

    # Verify required source citations
    assert any("SRC-SEC-FORD-2023-10K" in c for c in citations)
    assert any("SRC-SEC-TSLA-2023-10K" in c for c in citations)
    assert any("SRC-SEC-RIVN-2023-10K" in c for c in citations)
    assert any("SRC-SEC-GM-2023-10K" in c for c in citations)

    # Check calculations units
    calcs = finding["calculations"]
    for c in calcs:
        assert "unit" in c
        assert c["unit"] in [
            "USD Millions",
            "Percentage (%)",
            "Comparison Multiple (x)",
            "Coverage Multiple (x)",
            "USD / Unit (Wholesale)",
            "NON_CALCULABLE",
        ]


# ============================================================================
# 4. Strict Separation of EBIT, Net Income, and Cash Flow (No "Cash Burn")
# ============================================================================

def test_strict_separation_of_ebit_net_income_and_cash_flow(
    automotive_state: DecisionState,
    auto_service: AutomotiveDataService,
):
    """4. Verify strict separation of EBIT, net income, and operating/free cash flow; reject 'cash burn'."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_finance_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["finance"]
    exec_summary = finding["executive_summary"]
    findings_text = "\n".join(finding["findings"])

    # Ford Consolidated: EBIT ($10,415M) != Net Income ($4,329M) != Operating Cash Flow ($14,918M)
    assert finding["metrics"]["ford_consolidated_ebit_million_usd"] == 10415.0
    assert finding["metrics"]["ford_consolidated_net_income_million_usd"] == 4329.0
    assert finding["metrics"]["ford_consolidated_operating_cash_flow_million_usd"] == 14918.0

    # Ensure "cash burn" is NEVER used
    assert "cash burn" not in exec_summary.lower()
    assert "cash burn" not in findings_text.lower()
    assert "capital burn" not in exec_summary.lower()
    assert "capital burn" not in findings_text.lower()

    # Rivian's result is reported as net loss and negative free cash outflow
    assert "net loss" in exec_summary
    assert finding["metrics"]["rivian_net_loss_million_usd"] == -5432.0


# ============================================================================
# 5. Prevention of Unsupported Model-Level Profitability or Margin Allocation
# ============================================================================

def test_prevention_of_unsupported_model_level_profitability_allocation(
    automotive_state: DecisionState,
    auto_service: AutomotiveDataService,
):
    """5. Verify Model e financials are strictly segment-level and model allocations are non-calculable."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_finance_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["finance"]
    calcs = finding["calculations"]

    # Verify explicit NON_CALCULABLE records for individual models
    model_calcs = [c for c in calcs if "individual_vehicle_profitability" in c["metric"]]
    assert len(model_calcs) >= 3
    for mc in model_calcs:
        assert mc["result"] == "NON_CALCULABLE"
        assert mc["unit"] == "NON_CALCULABLE"
        assert "not disclosed" in mc["formula"].lower()

    # Executive summary warns against individual vehicle inferences
    assert "individual vehicle" in finding["executive_summary"].lower()
    assert "cannot be inferred" in finding["executive_summary"].lower() or "not disclosed" in finding["executive_summary"].lower()


# ============================================================================
# 6. Correct Handling of Missing and NULL Financial Metrics
# ============================================================================

def test_correct_handling_of_missing_and_null_financial_metrics(
    automotive_state: DecisionState,
    auto_service: AutomotiveDataService,
):
    """6. Verify NULL and missing financial values remain None and are not replaced with 0.0."""
    metrics = auto_service.get_financial_metrics(fiscal_year=2023)
    model_e = next(m for m in metrics if m.disclosure_scope == "SEGMENT_FORD_MODEL_E")
    blue = next(m for m in metrics if m.disclosure_scope == "SEGMENT_FORD_BLUE")
    pro = next(m for m in metrics if m.disclosure_scope == "SEGMENT_FORD_PRO")

    # Segment GAAP disclosures do not provide net income or cash flow
    assert model_e.net_income_million_usd is None
    assert model_e.operating_cash_flow_million_usd is None
    assert blue.net_income_million_usd is None
    assert blue.operating_cash_flow_million_usd is None
    assert pro.net_income_million_usd is None
    assert pro.operating_cash_flow_million_usd is None

    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_finance_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["finance"]
    calcs = finding["calculations"]

    seg_net_income_calc = next(c for c in calcs if c["metric"] == "ford_model_e_segment_net_income")
    assert seg_net_income_calc["result"] == "NON_CALCULABLE"
    assert "GAAP segment reporting does not allocate" in seg_net_income_calc["formula"]


# ============================================================================
# 7. Rejection of Unsupported Forecasts & Investment-Return Calculations
# ============================================================================

def test_rejection_of_unsupported_forecasts_and_investment_return_calculations(
    automotive_state: DecisionState,
    auto_service: AutomotiveDataService,
):
    """7. Verify single-year limitation, rejection of forecasts, and non-calculable vehicle ROIC."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_finance_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["finance"]
    limitations = "\n".join(finding["limitations"])
    calcs = finding["calculations"]

    assert "fy2023" in limitations.lower() or "single year" in limitations.lower() or "historical" in limitations.lower()

    roic_calc = next(c for c in calcs if "invested_capital" in c["metric"] or "roic" in c["metric"].lower())
    assert roic_calc["result"] == "NON_CALCULABLE"

    sim_calc = next(c for c in calcs if "simulation" in c["metric"])
    assert sim_calc["result"] == "NON_CALCULABLE"


# ============================================================================
# 8. Preservation of Deterministic Finance & Simulation Engine
# ============================================================================

def test_preservation_of_deterministic_finance_and_simulation_engine():
    """8. Verify deterministic finance arithmetic and simulation engine work unchanged."""
    raw = ExtractedFinancialData(
        total_revenue_billion=648.1,
        net_sales_billion=642.6,
        operating_income_billion=27.0,
        walmart_us_net_sales_billion=441.8,
        walmart_international_net_sales_billion=114.6,
        sams_club_net_sales_billion=86.2,
    )
    calcs = compute_deterministic_financial_metrics(raw)
    assert len(calcs) == 4
    op_margin = next(c for c in calcs if c["metric"] == "Operating Margin")
    assert op_margin["result"] == 4.17

    baseline = BaselineFinancialMetrics(
        total_revenue_billion=648.125,
        operating_income_billion=27.011,
        operating_expense_billion=621.114,
        operating_margin_pct=4.1676,
    )
    inputs = [
        SimulationInputItem(
            variable_name="revenue_change_pct",
            assumed_value=5.0,
            unit="PERCENT",
        )
    ]
    sim_results = calculate_simulation_metrics(assumptions=inputs, baseline=baseline)
    rev_metric = next(m for m in sim_results if m.metric_name == "Revenue")
    assert round(rev_metric.simulated_value, 2) == 680.53
    assert round(rev_metric.delta_value, 2) == 32.41


# ============================================================================
# 9. Prevention of Silent Fallback to Walmart Knowledge Base
# ============================================================================

def test_automotive_finance_retrieval_rejects_walmart_collection_fallback(
    automotive_state: DecisionState,
    auto_service: AutomotiveDataService,
):
    """9. Verify automotive finance node fails explicitly if retriever targets walmart_knowledge_base."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "walmart_knowledge_base"

    update = _run_automotive_finance_agent(
        state=automotive_state,
        retriever=mock_retriever,
        automotive_data_service=auto_service,
    )

    assert update["agent_status"]["finance"] == "FAILED"
    finding = update["specialist_findings"]["finance"]
    assert finding["status"] == "FAILED"
    assert "Silent fallback to retail knowledge base is rejected" in finding["executive_summary"]
    assert finding["reason"] == "Mismatched Qdrant collection for automotive domain."


# ============================================================================
# 10. LangGraph Compatibility & SpecialistFinding Output Contract
# ============================================================================

def test_graph_execution_automotive_finance_path(
    automotive_state: DecisionState,
    auto_service: AutomotiveDataService,
):
    """10. Verify decision graph invokes automotive finance node and returns compliant SpecialistFinding."""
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

    final_state = graph.invoke(automotive_state)

    assert final_state["agent_status"]["finance"] == "COMPLETED"
    assert "finance" in final_state["specialist_findings"]
    finance_finding = final_state["specialist_findings"]["finance"]

    assert finance_finding["agent"] == "finance"
    assert finance_finding["status"] == "COMPLETED"
    assert isinstance(finance_finding["executive_summary"], str)
    assert isinstance(finance_finding["findings"], list)
    assert isinstance(finance_finding["citations"], list)
    assert isinstance(finance_finding["assumptions"], list)
    assert isinstance(finance_finding["limitations"], list)
    assert isinstance(finance_finding["metrics"], dict)
    assert isinstance(finance_finding["calculations"], list)


# ============================================================================
# 11. Phase 2F.6.1 Specific Guardrails
# ============================================================================

def test_ford_operating_cash_flow_and_derived_free_cash_flow_accuracy(
    automotive_state: DecisionState,
    auto_service: AutomotiveDataService,
):
    """11A. Verify Ford operating cash flow ($14,918M), capital spending ($8,236M), and derived FCF ($6,682M)."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_finance_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["finance"]
    metrics = finding["metrics"]
    calcs = finding["calculations"]

    # Exact verified values
    assert metrics["ford_consolidated_operating_cash_flow_million_usd"] == 14918.0
    assert metrics["ford_consolidated_capital_expenditures_million_usd"] == 8236.0
    assert metrics["ford_consolidated_free_cash_flow_million_usd"] == 6682.0
    assert metrics["ford_company_adjusted_free_cash_flow_million_usd"] == 6801.0

    # Calculation formula and basis
    fcf_calc = next(c for c in calcs if c["metric"] == "ford_consolidated_free_cash_flow_million_usd")
    assert fcf_calc["result"] == 6682.0
    assert "14,918" in fcf_calc["basis"] and "8,236" in fcf_calc["basis"]
    assert "Company Adjusted Free Cash Flow of $6,801M" in fcf_calc["description"]


def test_rivian_operating_cash_flow_and_derived_free_cash_flow_accuracy(
    automotive_state: DecisionState,
    auto_service: AutomotiveDataService,
):
    """11B. Verify Rivian net cash used in operating activities (-$4,866M) and derived FCF (-$5,892M)."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_finance_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["finance"]
    metrics = finding["metrics"]
    calcs = finding["calculations"]

    assert metrics["rivian_operating_cash_flow_million_usd"] == -4866.0
    assert metrics["rivian_capital_expenditures_million_usd"] == 1026.0
    assert metrics["rivian_free_cash_flow_million_usd"] == -5892.0
    assert metrics["rivian_net_loss_million_usd"] == -5432.0

    rivn_fcf_calc = next(c for c in calcs if c["metric"] == "rivian_free_cash_flow_million_usd")
    assert rivn_fcf_calc["result"] == -5892.0
    assert "4,866" in rivn_fcf_calc["basis"] and "1,026" in rivn_fcf_calc["basis"]


def test_tesla_consolidated_net_income_vs_common_stockholder_distinction(
    automotive_state: DecisionState,
    auto_service: AutomotiveDataService,
):
    """11C. Verify Tesla consolidated net income ($14,974M) is distinguished from common stockholder net income ($14,997M)."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_finance_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["finance"]
    metrics = finding["metrics"]
    findings_text = "\n".join(finding["findings"])

    assert metrics["tesla_consolidated_net_income_million_usd"] == 14974.0
    assert metrics["tesla_net_income_attributable_to_common_stockholders_million_usd"] == 14997.0

    # Verify distinction is documented in findings text
    assert "14,974" in findings_text
    assert "14,997" in findings_text
    assert "common stockholders" in findings_text


def test_rivian_cash_equivalents_vs_total_liquidity_distinction(
    automotive_state: DecisionState,
    auto_service: AutomotiveDataService,
):
    """11D. Verify Rivian $7,857M is labeled cash and cash equivalents, and total liquidity is $10,468M."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_finance_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["finance"]
    metrics = finding["metrics"]
    findings_text = "\n".join(finding["findings"])

    assert metrics["rivian_cash_and_cash_equivalents_million_usd"] == 7857.0
    assert metrics["rivian_short_term_investments_million_usd"] == 1511.0
    assert metrics["rivian_revolving_credit_facility_capacity_million_usd"] == 1100.0
    assert metrics["rivian_total_liquidity_million_usd"] == 10468.0

    # Ensure findings explain total liquidity breakdown
    assert "7,857" in findings_text
    assert "10,468" in findings_text
    assert "cash and cash equivalents" in findings_text
    assert "short-term investments" in findings_text


def test_ford_segment_ebit_comparison_is_arithmetic_only(
    automotive_state: DecisionState,
    auto_service: AutomotiveDataService,
):
    """11E. Verify combined Ford Blue and Ford Pro EBIT (3.12x) is strictly labeled an arithmetic comparison."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    update = run_finance_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )

    finding = update["specialist_findings"]["finance"]
    exec_summary = finding["executive_summary"]
    findings_text = "\n".join(finding["findings"])
    calcs = finding["calculations"]

    # Verify calculation metric name and multiple
    comparison_calc = next(c for c in calcs if "relative_to_model_e_ebit_loss" in c["metric"])
    assert comparison_calc["result"] == 3.12
    assert "arithmetic comparison" in comparison_calc["description"].lower()

    # Verify forbidden phrases are NOT present
    assert "non-ev operating profit" not in exec_summary.lower()
    assert "non-ev operating profit" not in findings_text.lower()
    assert "proven cash coverage" not in exec_summary.lower()
    assert "proven cash coverage" not in findings_text.lower()
    assert "funding capacity" not in exec_summary.lower()

    # Verify wholesale unit EBIT loss is described as segment aggregate, not model economics
    unit_calc = next(c for c in calcs if c["metric"] == "ford_model_e_ebit_loss_per_wholesale_unit_usd")
    assert unit_calc["result"] == -40525.86
    assert "segment-level aggregate calculation" in unit_calc["description"]
