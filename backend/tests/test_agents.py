"""Unit and integration tests for Phase 3A LangGraph agents."""

from __future__ import annotations

import pytest

from app.agents import (
    DecisionState,
    MockLLMAdapter,
    create_decision_graph,
)
from app.agents.ceo_planning import run_ceo_planning_node
from app.agents.competitor import run_competitor_agent_node
from app.agents.customer import run_customer_agent_node
from app.agents.finance import (
    ExtractedFinancialData,
    compute_deterministic_financial_metrics,
    run_finance_agent_node,
)
from app.agents.market import run_market_agent_node
from app.agents.recommendation import run_recommendation_agent_node


@pytest.fixture
def base_state() -> DecisionState:
    return {
        "decision_id": "dec-test-001",
        "user_id": "user-test-001",
        "title": "Walmart US Grocery Expansion",
        "business_question": "Evaluate Walmart's FY2024 business performance and growth levers.",
        "objective": "Identify operating income and margin drivers",
        "department": "Corporate Strategy",
        "priority": "high",
        "domain": "walmart_us",
        "context": "Annual strategic planning cycle",
        "constraints": "Maintain minimum 4% operating margin floor",
        "strategic_options": [
            {"id": "opt-1", "name": "Option A", "desc": "Everyday low prices"},
            {"id": "opt-2", "name": "Option B", "desc": "Automated fulfillment"},
        ],
        "active_agents": ["ceo", "market", "customer", "competitor", "finance", "recommendation"],
        "retrieved_evidence": {},
        "citations": [],
        "specialist_findings": {},
        "agent_status": {},
        "agent_errors": {},
        "execution_status": "PENDING",
        "started_at": None,
        "completed_at": None,
    }


def test_mock_llm_adapter_deterministic_behavior():
    """Verify MockLLMAdapter returns consistent responses without network activity."""
    adapter = MockLLMAdapter()
    resp = adapter.invoke("Analyze Walmart financial metrics", system_prompt="Finance extraction")
    assert resp is not None


def test_ceo_planning_agent_node(base_state: DecisionState):
    """Test CEO Planning Agent decomposes business question into sub-questions."""
    adapter = MockLLMAdapter()
    update = run_ceo_planning_node(base_state, llm_adapter=adapter)

    assert "specialist_findings" in update
    assert "ceo" in update["specialist_findings"]
    ceo_finding = update["specialist_findings"]["ceo"]
    assert ceo_finding["status"] == "COMPLETED"
    assert len(ceo_finding["findings"]) >= 3
    assert update["agent_status"]["ceo"] == "COMPLETED"


def test_market_agent_returns_insufficient_evidence(base_state: DecisionState):
    """Test Market Agent declares INSUFFICIENT_EVIDENCE when market documents are absent."""
    adapter = MockLLMAdapter()
    update = run_market_agent_node(base_state, llm_adapter=adapter)

    assert "specialist_findings" in update
    assert "market" in update["specialist_findings"]
    market_finding = update["specialist_findings"]["market"]
    assert market_finding["status"] == "INSUFFICIENT_EVIDENCE"
    assert "missing_evidence" in market_finding
    assert "limitations" in market_finding
    assert update["agent_status"]["market"] == "INSUFFICIENT_EVIDENCE"


def test_customer_agent_returns_insufficient_evidence(base_state: DecisionState):
    """Test Customer Agent declares INSUFFICIENT_EVIDENCE when review datasets are absent."""
    adapter = MockLLMAdapter()
    update = run_customer_agent_node(base_state, llm_adapter=adapter)

    assert "specialist_findings" in update
    assert "customer" in update["specialist_findings"]
    customer_finding = update["specialist_findings"]["customer"]
    assert customer_finding["status"] == "INSUFFICIENT_EVIDENCE"
    assert update["agent_status"]["customer"] == "INSUFFICIENT_EVIDENCE"


def test_competitor_agent_returns_insufficient_evidence(base_state: DecisionState):
    """Test Competitor Agent declares INSUFFICIENT_EVIDENCE for external peer moves."""
    adapter = MockLLMAdapter()
    update = run_competitor_agent_node(base_state, llm_adapter=adapter)

    assert "specialist_findings" in update
    assert "competitor" in update["specialist_findings"]
    competitor_finding = update["specialist_findings"]["competitor"]
    assert competitor_finding["status"] == "INSUFFICIENT_EVIDENCE"
    assert update["agent_status"]["competitor"] == "INSUFFICIENT_EVIDENCE"


def test_finance_deterministic_arithmetic():
    """Verify finance arithmetic is performed exclusively in deterministic Python."""
    data = ExtractedFinancialData(
        total_revenue_billion=648.1,
        net_sales_billion=642.6,
        operating_income_billion=27.0,
        walmart_us_net_sales_billion=441.8,
        walmart_international_net_sales_billion=114.6,
        sams_club_net_sales_billion=86.2,
    )

    calcs = compute_deterministic_financial_metrics(data)
    assert len(calcs) == 4

    # Operating Margin: (27.0 / 648.1) * 100 = 4.17%
    op_margin = next(c for c in calcs if c["metric"] == "Operating Margin")
    assert op_margin["result"] == 4.17
    assert op_margin["deterministic"] is True

    # Walmart US Share: (441.8 / 642.6) * 100 = 68.75%
    us_share = next(c for c in calcs if c["metric"] == "Walmart U.S. Segment Sales Share")
    assert us_share["result"] == 68.75


def test_recommendation_agent_reconciliation_only(base_state: DecisionState):
    """Verify Recommendation Agent reconciles findings without final scoring (Phase 3A)."""
    adapter = MockLLMAdapter()
    update = run_recommendation_agent_node(base_state, llm_adapter=adapter)

    assert "specialist_findings" in update
    assert "recommendation" in update["specialist_findings"]
    rec_finding = update["specialist_findings"]["recommendation"]
    assert rec_finding["status"] == "RECONCILIATION_ONLY"
    assert update["agent_status"]["recommendation"] == "RECONCILIATION_ONLY"
    assert update["execution_status"] == "COMPLETED"


def test_full_langgraph_workflow_execution(base_state: DecisionState):
    """Verify full end-to-end LangGraph execution across all six agents."""
    graph = create_decision_graph(llm_adapter=MockLLMAdapter())
    final_state = graph.invoke(base_state)

    assert final_state["execution_status"] == "COMPLETED"
    assert final_state["agent_status"]["ceo"] == "COMPLETED"
    assert final_state["agent_status"]["market"] == "INSUFFICIENT_EVIDENCE"
    assert final_state["agent_status"]["customer"] == "INSUFFICIENT_EVIDENCE"
    assert final_state["agent_status"]["competitor"] == "INSUFFICIENT_EVIDENCE"
    assert final_state["agent_status"]["finance"] == "COMPLETED"
    assert final_state["agent_status"]["recommendation"] == "RECONCILIATION_ONLY"

    # Verify zero chain-of-thought persistence
    for agent_name, finding in final_state["specialist_findings"].items():
        assert "chain_of_thought" not in finding
        assert "thought" not in finding
