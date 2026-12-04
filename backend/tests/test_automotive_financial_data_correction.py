"""Tests for Phase 2F.6.3: Canonical Financial Data Correction & Cross-Agent Consistency.

Verifies:
1. Corrected canonical database values after migration against seeded PostgreSQL database.
2. Correct ingestion seed values for the four corrected financial fields.
3. Idempotent behavior when migration values are already corrected.
4. Explicit failure on unexpected existing values rather than overwriting them.
5. Finance Analysis calculations use canonical corrected records.
6. Ford and Rivian derived free cash-flow formulas and their input values.
7. Tesla consolidated net income and common-stockholder-attributable net income remain distinct.
8. Competitor findings use consistent Tesla financial terminology.
9. Rivian cash plus short-term investments equals $9,368M; total liquidity remains $10,468M.
10. The Walmart finance and competitor workflows remain unchanged.
"""

from __future__ import annotations

import os
from decimal import Decimal
from typing import Any, Dict, List, Optional
from unittest.mock import MagicMock, patch

import pytest
import sqlalchemy as sa
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.agents.competitor import run_competitor_agent_node
from app.agents.finance import run_finance_agent_node
from app.agents.state import DecisionState
from app.core.config import settings
from app.ingestion.processors.automotive import AutomotiveDataProcessor
from app.models.automotive import AutomotiveFinancialMetric
from app.services.automotive_data import AutomotiveDataService
from app.services.retrieval import KnowledgeBaseRetrievalService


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
def automotive_state() -> DecisionState:
    """Fixture for Automotive BEV decision state."""
    return {
        "decision_id": "dec-test-auto-fin-patch",
        "user_id": "user-test-auto",
        "title": "Ford BEV Financial Disclosures & Investment Capacity",
        "business_question": "Evaluate Ford Model e segment deficit against company-wide cash flow and competitor financial capacity.",
        "objective": "Assess financial feasibility and capital allocation across Ford BEV portfolio",
        "department": "Finance",
        "priority": "high",
        "domain": "automotive_bev",
        "context": "Audited FY2023 SEC Form 10-K financial disclosures",
        "constraints": "Deterministic arithmetic, strict accounting definitions, no fabricated margins",
        "strategic_options": [],
        "active_agents": ["finance", "competitor"],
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
def walmart_state() -> DecisionState:
    """Fixture for Walmart retail decision state."""
    return {
        "decision_id": "dec-test-wmt-fin-patch",
        "user_id": "user-test-wmt",
        "title": "Walmart Retail Financial Capacity",
        "business_question": "Evaluate Walmart financial capacity and retail margins.",
        "objective": "Assess grocery and retail performance",
        "department": "Finance",
        "priority": "medium",
        "domain": "walmart_us",
        "context": "Annual retail landscape review",
        "constraints": None,
        "strategic_options": [],
        "active_agents": ["finance", "competitor"],
        "retrieved_evidence": {},
        "citations": [],
        "specialist_findings": {},
        "agent_status": {},
        "agent_errors": {},
        "execution_status": "RUNNING",
        "started_at": "2026-10-26T12:00:00Z",
        "completed_at": None,
    }


import importlib.util
from pathlib import Path

def _load_migration_0010():
    migration_path = Path(__file__).parent.parent / "alembic" / "versions" / "0010_correct_automotive_financial_metrics.py"
    spec = importlib.util.spec_from_file_location("migration_0010", str(migration_path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ============================================================================
# 1. Corrected Canonical Database Values After Migration
# ============================================================================

def test_corrected_canonical_database_values(auto_service: AutomotiveDataService):
    """1. Verify corrected canonical database values in PostgreSQL after migration 0010."""
    metrics = auto_service.get_financial_metrics(fiscal_year=2023)
    records_by_key = {f"{m.ticker}:{m.disclosure_scope}": m for m in metrics}

    # Ford Consolidated FY2023: operating cash flow = 14,918.0 and CapEx = 8,236.0
    ford_corp = records_by_key.get("F:CONSOLIDATED_COMPANY")
    assert ford_corp is not None
    assert float(ford_corp.operating_cash_flow_million_usd) == 14918.0
    assert float(ford_corp.capital_expenditures_million_usd) == 8236.0

    # Rivian Consolidated FY2023: operating cash flow = -4,866.0
    rivn_corp = records_by_key.get("RIVN:CONSOLIDATED_COMPANY")
    assert rivn_corp is not None
    assert float(rivn_corp.operating_cash_flow_million_usd) == -4866.0
    assert float(rivn_corp.capital_expenditures_million_usd) == 1026.0

    # Tesla Consolidated FY2023: consolidated net income = 14,974.0
    tsla_corp = records_by_key.get("TSLA:CONSOLIDATED_COMPANY")
    assert tsla_corp is not None
    assert float(tsla_corp.net_income_million_usd) == 14974.0


# ============================================================================
# 2. Ingestion Seed Values for Corrected Fields
# ============================================================================

def test_ingestion_seed_values_for_corrected_fields():
    """2. Verify AutomotiveDataProcessor seed definitions produce canonical corrected values."""
    processor = AutomotiveDataProcessor(raw_dir="data/raw/automotive")
    financial_seeds = processor.parse_financial_metrics()
    seeds_by_id = {s["metric_id"]: s for s in financial_seeds}

    # Ford Consolidated
    ford_seed = seeds_by_id["FIN-FORD-CONSOLIDATED-FY2023"]
    assert ford_seed["operating_cash_flow_million_usd"] == Decimal("14918.00")
    assert ford_seed["capital_expenditures_million_usd"] == Decimal("8236.00")

    # Rivian Consolidated
    rivn_seed = seeds_by_id["FIN-RIVN-CONSOLIDATED-FY2023"]
    assert rivn_seed["operating_cash_flow_million_usd"] == Decimal("-4866.00")
    assert rivn_seed["capital_expenditures_million_usd"] == Decimal("1026.00")

    # Tesla Consolidated
    tsla_seed = seeds_by_id["FIN-TSLA-CONSOLIDATED-FY2023"]
    assert tsla_seed["net_income_million_usd"] == Decimal("14974.00")


# ============================================================================
# 3. Idempotent Migration Behavior
# ============================================================================

def test_migration_idempotent_behavior():
    """3. Verify migration upgrade logic is fully idempotent when values are already corrected."""
    migration_0010 = _load_migration_0010()

    # Running upgrade() when values are already corrected must not raise ValueError
    mock_bind = MagicMock()

    # Mock execute return values for select queries
    ford_row = MagicMock()
    ford_row.operating_cash_flow_million_usd = 14918.0
    ford_row.capital_expenditures_million_usd = 8236.0

    rivn_row = MagicMock()
    rivn_row.operating_cash_flow_million_usd = -4866.0

    tsla_row = MagicMock()
    tsla_row.net_income_million_usd = 14974.0

    mock_bind.execute.return_value.fetchone.side_effect = [ford_row, rivn_row, tsla_row]

    with patch("alembic.op.get_bind", return_value=mock_bind):
        # Must execute cleanly without exception
        migration_0010.upgrade()


# ============================================================================
# 4. Explicit Failure on Unexpected Existing Values
# ============================================================================

def test_migration_fails_on_unexpected_existing_values():
    """4. Verify migration raises clear ValueError if an unexpected value exists rather than overwriting."""
    migration_0010 = _load_migration_0010()

    # Test unexpected Ford operating cash flow
    mock_bind = MagicMock()
    bad_ford_row = MagicMock()
    bad_ford_row.operating_cash_flow_million_usd = 99999.0
    bad_ford_row.capital_expenditures_million_usd = 8236.0
    mock_bind.execute.return_value.fetchone.return_value = bad_ford_row

    with patch("alembic.op.get_bind", return_value=mock_bind):
        with pytest.raises(ValueError, match="unexpected operating_cash_flow_million_usd: 99999.0"):
            migration_0010.upgrade()


# ============================================================================
# 5. Finance Analysis Calculations Use Canonical Corrected Records
# ============================================================================

def test_finance_agent_reads_canonical_corrected_records(
    automotive_state: DecisionState,
    auto_service: AutomotiveDataService,
):
    """5. Verify Finance Analysis reads canonical database values instead of hard-coded overrides."""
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

    assert metrics["ford_consolidated_operating_cash_flow_million_usd"] == 14918.0
    assert metrics["ford_consolidated_capital_expenditures_million_usd"] == 8236.0
    assert metrics["rivian_operating_cash_flow_million_usd"] == -4866.0
    assert metrics["tesla_consolidated_net_income_million_usd"] == 14974.0


# ============================================================================
# 6. Ford and Rivian Derived Free Cash Flow Formulas & Inputs
# ============================================================================

def test_ford_and_rivian_derived_fcf_formulas_and_inputs(
    automotive_state: DecisionState,
    auto_service: AutomotiveDataService,
):
    """6. Verify deterministic FCF formulas: Ford (14918 - 8236 = 6682) and Rivian (-4866 - 1026 = -5892)."""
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
    calcs = {c["metric"]: c for c in finding["calculations"]}

    # Ford FCF
    ford_calc = calcs["ford_consolidated_free_cash_flow_million_usd"]
    assert ford_calc["result"] == 6682.0
    assert ford_calc["inputs"]["operating_cash_flow"] == 14918.0
    assert ford_calc["inputs"]["capital_spending"] == 8236.0
    assert "$14,918.0M - $8,236.0M = $6,682.0M" in ford_calc["basis"]

    # Rivian FCF
    rivn_calc = calcs["rivian_free_cash_flow_million_usd"]
    assert rivn_calc["result"] == -5892.0
    assert rivn_calc["inputs"]["net_cash_used_in_operating_activities"] == -4866.0
    assert rivn_calc["inputs"]["capital_expenditures"] == 1026.0
    assert "-$4,866.0M - $1,026.0M = -$5,892.0M" in rivn_calc["basis"]


# ============================================================================
# 7. Tesla Consolidated vs Common Stockholder Net Income Distinction
# ============================================================================

def test_tesla_consolidated_vs_common_stockholder_net_income_distinction(
    automotive_state: DecisionState,
    auto_service: AutomotiveDataService,
):
    """7. Verify Tesla consolidated ($14,974M) and common stockholder ($14,997M) net income remain distinct."""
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
    exec_summary = finding["executive_summary"]

    assert metrics["tesla_consolidated_net_income_million_usd"] == 14974.0
    assert metrics["tesla_net_income_attributable_to_common_stockholders_million_usd"] == 14997.0
    assert "14,974.0M in consolidated net income" in exec_summary
    assert "14,997.0M attributable to common stockholders" in exec_summary


# ============================================================================
# 8. Competitor Findings Use Consistent Tesla Financial Terminology
# ============================================================================

def test_competitor_findings_use_consistent_tesla_financial_terminology(
    automotive_state: DecisionState,
    auto_service: AutomotiveDataService,
):
    """8. Verify Competitor Agent findings use consistent Tesla consolidated net income ($14,974M)."""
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

    # Tesla company profitability in competitor findings must reflect consolidated net income ($14,974.0M)
    assert "14,974.0M consolidated net income" in exec_summary
    assert "consolidated net income of $14,974.0 million" in findings_text
    assert "14,997.0 million attributable to common stockholders" in findings_text
    assert finding["metrics"]["tesla_consolidated_net_income_million_usd"] == 14974.0


# ============================================================================
# 9. Rivian Cash & Short-Term Investments ($9,368M) & Total Liquidity ($10,468M)
# ============================================================================

def test_rivian_cash_and_investments_and_total_liquidity_consistency(
    automotive_state: DecisionState,
    auto_service: AutomotiveDataService,
):
    """9. Verify Rivian cash + short-term investments equals $9,368M and total liquidity is $10,468M."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "automotive_knowledge_base"
    mock_retriever.retrieve_for_automotive.return_value = []

    # Check Competitor Agent
    comp_update = run_competitor_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )
    comp_finding = comp_update["specialist_findings"]["competitor"]
    comp_findings_text = "\n".join(comp_finding["findings"])

    assert "$9,368.0 million in cash, cash equivalents, and short-term investments" in comp_findings_text
    assert "$10,468M" in comp_findings_text
    assert "$7,857M cash and cash equivalents" in comp_findings_text
    assert "$1,511M short-term investments" in comp_findings_text
    assert "$1,100M undrawn revolving credit facility capacity" in comp_findings_text
    assert comp_finding["metrics"]["rivian_cash_and_short_term_investments_million_usd"] == 9368.0
    assert comp_finding["metrics"]["rivian_total_liquidity_million_usd"] == 10468.0

    # Check Finance Agent
    fin_update = run_finance_agent_node(
        state=automotive_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )
    fin_finding = fin_update["specialist_findings"]["finance"]
    fin_metrics = fin_finding["metrics"]

    assert fin_metrics["rivian_cash_and_cash_equivalents_million_usd"] == 7857.0
    assert fin_metrics["rivian_short_term_investments_million_usd"] == 1511.0
    assert fin_metrics["rivian_revolving_credit_facility_capacity_million_usd"] == 1100.0
    assert fin_metrics["rivian_total_liquidity_million_usd"] == 10468.0


# ============================================================================
# 10. Walmart Finance and Competitor Workflows Unchanged
# ============================================================================

def test_walmart_finance_and_competitor_workflows_unchanged(
    walmart_state: DecisionState,
    auto_service: AutomotiveDataService,
):
    """10. Verify Walmart retail finance and competitor workflows remain completely functional."""
    mock_retriever = MagicMock(spec=KnowledgeBaseRetrievalService)
    mock_retriever.vector_store = MagicMock()
    mock_retriever.vector_store.collection_name = "walmart_knowledge_base"

    evidence_chunk = MagicMock()
    evidence_chunk.chunk_id = "chunk-wmt-1"
    evidence_chunk.document_id = "doc-wmt-1"
    evidence_chunk.source_id = "SRC-WMT-10K-2024"
    evidence_chunk.text = "Walmart FY2024 consolidated revenue was $648.1 billion."
    evidence_chunk.page_number = 15
    evidence_chunk.relevance_score = 0.95
    evidence_chunk.provenance_class = "REAL_PUBLIC_DATA"
    evidence_chunk.domain = "company"
    evidence_chunk.citation = "[Walmart Inc. Form 10-K FY2024]"

    mock_retriever.retrieve_for_finance.return_value = [evidence_chunk]
    mock_retriever.retrieve_for_competitor.return_value = []

    # Finance Agent on Walmart state
    fin_update = run_finance_agent_node(
        state=walmart_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )
    assert fin_update["agent_status"]["finance"] == "COMPLETED"
    assert "648.1B" in fin_update["specialist_findings"]["finance"]["executive_summary"]

    # Competitor Agent on Walmart state
    comp_update = run_competitor_agent_node(
        state=walmart_state,
        retrieval_service=mock_retriever,
        automotive_data_service=auto_service,
    )
    assert comp_update["agent_status"]["competitor"] == "INSUFFICIENT_EVIDENCE"
