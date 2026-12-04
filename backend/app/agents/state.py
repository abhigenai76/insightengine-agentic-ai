"""Decision State schema for LangGraph agentic AI workflow.

Maintains strictly typed execution channels across the six specialist agents:
- CEO Planning
- Market Intelligence
- Customer Behavior
- Competitor Intelligence
- Finance Analysis
- Recommendation / Reconciliation

Uses Annotated reducers to allow parallel execution of specialist workstreams
without conflicting concurrent state updates.

Guarantees zero chain-of-thought persistence. Only structured findings,
deterministic calculations, citations, assumptions, and limitations are stored.
"""

from __future__ import annotations

from typing import Annotated, Any, Dict, List, Optional, TypedDict


def merge_dict(a: Optional[Dict[str, Any]], b: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Merge dictionary updates across parallel LangGraph execution branches."""
    res = dict(a or {})
    res.update(b or {})
    return res


def merge_list(a: Optional[List[Any]], b: Optional[List[Any]]) -> List[Any]:
    """Merge and deduplicate lists across parallel LangGraph execution branches."""
    res = list(a or [])
    for item in (b or []):
        if item not in res:
            res.append(item)
    return res


class EvidenceItem(TypedDict):
    """Structured evidence passage retrieved from the Knowledge Base."""

    chunk_id: str
    document_id: str
    source_id: str
    text: str
    page_number: Optional[int]
    relevance_score: float
    provenance_class: str
    domain: str
    citation: str


class SpecialistFinding(TypedDict, total=False):
    """Structured output emitted by a specialist agent."""

    agent: str
    status: str  # PENDING, RUNNING, COMPLETED, INSUFFICIENT_EVIDENCE, FAILED
    executive_summary: str
    findings: List[str]
    citations: List[str]
    assumptions: List[str]
    limitations: List[str]
    metrics: Optional[Dict[str, Any]]
    calculations: Optional[List[Dict[str, Any]]]
    reason: Optional[str]
    evidence_searched: Optional[str]
    missing_evidence: Optional[str]


class StrategicOption(TypedDict):
    """Alternative business action under evaluation."""

    id: str
    name: str
    desc: str


class DecisionState(TypedDict):
    """Core state object passed across LangGraph channels."""

    # Decision identity & context
    decision_id: str
    user_id: str
    title: str
    business_question: str
    objective: str
    department: str
    priority: str
    domain: str
    context: Optional[str]
    constraints: Optional[str]

    # Strategic alternatives & active agent selection
    strategic_options: List[StrategicOption]
    active_agents: List[str]

    # Shared evidence & citation channels (parallel-safe via merge reducers)
    retrieved_evidence: Annotated[Dict[str, List[EvidenceItem]], merge_dict]
    citations: Annotated[List[str], merge_list]

    # Specialist outputs & statuses (parallel-safe via merge reducers)
    specialist_findings: Annotated[Dict[str, SpecialistFinding], merge_dict]
    agent_status: Annotated[Dict[str, str], merge_dict]  # agent_name -> status
    agent_errors: Annotated[Dict[str, str], merge_dict]  # agent_name -> error_message

    # Workflow lifecycle metadata
    execution_status: str  # PENDING, RUNNING, COMPLETED, FAILED
    started_at: Optional[str]
    completed_at: Optional[str]
