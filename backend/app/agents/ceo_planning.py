"""CEO Planning Agent node for LangGraph decision workflow.

Decomposes strategic business questions into specialist workstreams and evidence requirements.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.agents.llm import BaseLLMAdapter, get_llm_adapter
from app.agents.prompts.ceo import CEO_PLANNING_SYSTEM_PROMPT
from app.agents.state import DecisionState, SpecialistFinding
from app.core.logging import logger


class CEOPlanSchema(BaseModel):
    """Structured Pydantic schema for CEO Planning response."""

    sub_questions: List[str] = Field(
        description="3-4 targeted sub-questions for specialist agents"
    )
    recommended_specialists: List[str] = Field(
        description="Recommended specialist agents: market, customer, competitor, finance"
    )
    focus_areas: List[str] = Field(
        description="Key focus areas and evidence requirements"
    )
    expected_scope: str = Field(
        description="High-level definition of strategic analytical scope"
    )


def run_ceo_planning_node(
    state: DecisionState,
    llm_adapter: Optional[BaseLLMAdapter] = None,
) -> Dict[str, Any]:
    """Execute CEO Planning node within LangGraph."""
    logger.info(f"[CEO Planning] Initiating decomposition for Decision ID={state['decision_id']}")
    llm = llm_adapter or get_llm_adapter()

    prompt = (
        f"Business Title: {state['title']}\n"
        f"Core Question: {state['business_question']}\n"
        f"Objective: {state['objective']}\n"
        f"Department: {state['department']}\n"
        f"Domain Scope: {state['domain']}\n"
        f"Context: {state.get('context') or 'Not specified'}\n"
        f"Constraints: {state.get('constraints') or 'Standard corporate fiduciary constraints'}\n\n"
        "Provide a structured decomposition for this strategic decision."
    )

    try:
        plan: CEOPlanSchema = llm.invoke(
            prompt=prompt,
            system_prompt=CEO_PLANNING_SYSTEM_PROMPT,
            response_schema=CEOPlanSchema,
        )

        finding: SpecialistFinding = {
            "agent": "ceo_planning",
            "status": "COMPLETED",
            "executive_summary": plan.expected_scope,
            "findings": [
                f"Sub-question {i+1}: {q}" for i, q in enumerate(plan.sub_questions)
            ] + [f"Focus area: {fa}" for fa in plan.focus_areas],
            "citations": [],
            "assumptions": ["Specialist agents will ground findings strictly in verified Knowledge Base data."],
            "limitations": ["Planning stage; empirical evidence to be collected by specialists."],
            "metrics": {
                "sub_question_count": len(plan.sub_questions),
                "recommended_specialists": plan.recommended_specialists,
            },
        }

        agent_status = dict(state.get("agent_status", {}))
        agent_status["ceo_planning"] = "COMPLETED"
        agent_status["ceo"] = "COMPLETED"

        specialist_findings = dict(state.get("specialist_findings", {}))
        specialist_findings["ceo_planning"] = finding
        specialist_findings["ceo"] = finding

        return {
            "specialist_findings": specialist_findings,
            "agent_status": agent_status,
        }
    except Exception as e:
        logger.error(f"[CEO Planning] Error during execution: {e}")
        agent_status = dict(state.get("agent_status", {}))
        agent_status["ceo_planning"] = "FAILED"
        agent_status["ceo"] = "FAILED"
        agent_errors = dict(state.get("agent_errors", {}))
        agent_errors["ceo_planning"] = str(e)
        agent_errors["ceo"] = str(e)

        return {
            "agent_status": agent_status,
            "agent_errors": agent_errors,
        }
