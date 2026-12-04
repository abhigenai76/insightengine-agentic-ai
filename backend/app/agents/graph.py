"""LangGraph Orchestration Graph for InsightEngine Decision Workflow.

Constructs and compiles the multi-agent decision state graph:
START
  |
CEO Planning
  |
  +--> Market Intelligence
  |
  +--> Customer Behavior
  |
  +--> Competitor Intelligence
  |
  +--> Finance Analysis
  |
Recommendation / Reconciliation (Contract Only)
  |
END
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from langgraph.graph import END, START, StateGraph

from app.agents.ceo_planning import run_ceo_planning_node
from app.agents.competitor import run_competitor_agent_node
from app.agents.customer import run_customer_agent_node
from app.agents.finance import run_finance_agent_node
from app.agents.llm import BaseLLMAdapter
from app.agents.market import run_market_agent_node
from app.agents.recommendation import run_recommendation_agent_node
from app.agents.state import DecisionState
from app.core.logging import logger
from app.services.automotive_data import AutomotiveDataService
from app.services.retrieval import KnowledgeBaseRetrievalService


def create_decision_graph(
    retrieval_service: Optional[KnowledgeBaseRetrievalService] = None,
    llm_adapter: Optional[BaseLLMAdapter] = None,
    automotive_data_service: Optional[AutomotiveDataService] = None,
):
    """Construct and compile the LangGraph StateGraph for multi-agent decision workflow."""

    def ceo_step(state: DecisionState) -> Dict[str, Any]:
        return run_ceo_planning_node(state, llm_adapter=llm_adapter)

    def market_step(state: DecisionState) -> Dict[str, Any]:
        active = state.get("active_agents", [])
        if active and "market" not in active:
            logger.info("[Market Agent] Skipped per active_agents selection.")
            return {"agent_status": {"market": "SKIPPED"}}
        return run_market_agent_node(
            state,
            retrieval_service=retrieval_service,
            llm_adapter=llm_adapter,
            automotive_data_service=automotive_data_service,
        )


    def customer_step(state: DecisionState) -> Dict[str, Any]:
        active = state.get("active_agents", [])
        if active and "customer" not in active:
            logger.info("[Customer Agent] Skipped per active_agents selection.")
            return {"agent_status": {"customer": "SKIPPED"}}
        return run_customer_agent_node(
            state,
            retrieval_service=retrieval_service,
            llm_adapter=llm_adapter,
            automotive_data_service=automotive_data_service,
        )


    def competitor_step(state: DecisionState) -> Dict[str, Any]:
        active = state.get("active_agents", [])
        if active and "competitor" not in active:
            logger.info("[Competitor Agent] Skipped per active_agents selection.")
            return {"agent_status": {"competitor": "SKIPPED"}}
        return run_competitor_agent_node(
            state,
            retrieval_service=retrieval_service,
            llm_adapter=llm_adapter,
            automotive_data_service=automotive_data_service,
        )

    def finance_step(state: DecisionState) -> Dict[str, Any]:
        active = state.get("active_agents", [])
        if active and "finance" not in active:
            logger.info("[Finance Agent] Skipped per active_agents selection.")
            return {"agent_status": {"finance": "SKIPPED"}}
        return run_finance_agent_node(
            state,
            retrieval_service=retrieval_service,
            llm_adapter=llm_adapter,
            automotive_data_service=automotive_data_service,
        )

    def reconciliation_step(state: DecisionState) -> Dict[str, Any]:
        return run_recommendation_agent_node(
            state,
            llm_adapter=llm_adapter,
            automotive_data_service=automotive_data_service,
        )

    builder = StateGraph(DecisionState)

    # Add 6 specialist agent nodes
    builder.add_node("ceo_planning", ceo_step)
    builder.add_node("market_intel", market_step)
    builder.add_node("customer_behavior", customer_step)
    builder.add_node("competitor_intel", competitor_step)
    builder.add_node("finance_analysis", finance_step)
    builder.add_node("reconciliation", reconciliation_step)

    # Build workflow topology
    builder.add_edge(START, "ceo_planning")

    # CEO Planning fans out in parallel to all 4 specialists
    builder.add_edge("ceo_planning", "market_intel")
    builder.add_edge("ceo_planning", "customer_behavior")
    builder.add_edge("ceo_planning", "competitor_intel")
    builder.add_edge("ceo_planning", "finance_analysis")

    # All 4 specialists fan in to reconciliation
    builder.add_edge("market_intel", "reconciliation")
    builder.add_edge("customer_behavior", "reconciliation")
    builder.add_edge("competitor_intel", "reconciliation")
    builder.add_edge("finance_analysis", "reconciliation")

    # Reconciliation completes the graph
    builder.add_edge("reconciliation", END)

    return builder.compile()
