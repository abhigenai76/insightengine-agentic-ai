"""Decision API routes for initiating, tracking, and retrieving multi-agent decision workflows."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.agents.graph import create_decision_graph
from app.agents.state import DecisionState
from app.api.deps import require_authenticated_user
from app.core.config import settings
from app.core.logging import logger
from app.db.session import _require_session_factory, get_db
from app.models.decision import Decision, DecisionExecutionRecord
from app.models.user import User
from app.services.retrieval import KnowledgeBaseRetrievalService
from app.schemas.decision import (
    AgentExecutionResponse,
    DecisionCreateRequest,
    DecisionDetailResponse,
    DecisionSummaryResponse,
)

router = APIRouter(prefix="/decisions", tags=["Decisions"])


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def execute_decision_pipeline_background(
    decision_id: str,
    options: List[Dict[str, str]],
    selected_agents: List[str],
    domain: str = "walmart_us",
) -> None:
    """Asynchronous background worker executing the LangGraph agent pipeline."""
    logger.info(f"[Worker] Starting background LangGraph execution for Decision ID={decision_id} (Domain={domain})")
    session_factory = _require_session_factory()
    db: Session = session_factory()

    try:
        decision = db.execute(
            select(Decision).where(Decision.id == decision_id)
        ).scalar_one_or_none()

        if not decision:
            logger.error(f"[Worker] Decision ID={decision_id} not found.")
            return

        # Mark Decision as RUNNING
        decision.status = "RUNNING"
        start_time = _utc_now()

        # Update initial agent execution records to RUNNING
        for rec in decision.execution_records:
            rec.status = "RUNNING"
            rec.started_at = start_time

        db.commit()

        # Resolve collection name based on domain
        norm_domain = (domain or "walmart_us").strip().lower()
        if norm_domain in ("automotive_bev", "automotive"):
            collection_name = getattr(settings, "automotive_qdrant_collection_name", "automotive_knowledge_base")
            normalized_domain_state = "automotive_bev"
        else:
            collection_name = getattr(settings, "qdrant_collection_name", "walmart_knowledge_base")
            normalized_domain_state = "walmart_us"

        retrieval_service = KnowledgeBaseRetrievalService(collection_name=collection_name)

        # Prepare initial state for LangGraph
        initial_state: DecisionState = {
            "decision_id": decision.id,
            "user_id": decision.user_id,
            "title": decision.title,
            "business_question": decision.business_question,
            "objective": decision.objective,
            "department": decision.department,
            "priority": decision.priority,
            "domain": normalized_domain_state,
            "context": decision.context,
            "constraints": decision.constraints,
            "strategic_options": options,
            "active_agents": selected_agents,
            "retrieved_evidence": {},
            "citations": [],
            "specialist_findings": {},
            "agent_status": {},
            "agent_errors": {},
            "execution_status": "RUNNING",
            "started_at": start_time.isoformat(),
            "completed_at": None,
        }

        # Build and invoke graph with domain-routed retrieval service
        graph = create_decision_graph(retrieval_service=retrieval_service)
        final_state: DecisionState = graph.invoke(initial_state)

        completion_time = _utc_now()
        decision.status = final_state.get("execution_status", "COMPLETED")
        decision.updated_at = completion_time

        # Update execution records with structured outputs
        existing_records = {r.agent_name: r for r in decision.execution_records}
        specialist_findings = final_state.get("specialist_findings", {})
        agent_statuses = final_state.get("agent_status", {})
        agent_errors = final_state.get("agent_errors", {})

        for agent_name in selected_agents:
            finding = specialist_findings.get(agent_name, {})
            status_val = agent_statuses.get(agent_name, "COMPLETED")
            error_val = agent_errors.get(agent_name)

            if agent_name in existing_records:
                rec = existing_records[agent_name]
                rec.status = status_val
                rec.completed_at = completion_time
                rec.structured_output = finding
                rec.error_message = error_val
            else:
                new_rec = DecisionExecutionRecord(
                    decision_id=decision.id,
                    agent_name=agent_name,
                    status=status_val,
                    started_at=start_time,
                    completed_at=completion_time,
                    structured_output=finding,
                    error_message=error_val,
                )
                db.add(new_rec)

        db.commit()
        logger.info(f"[Worker] LangGraph execution completed for Decision ID={decision_id} (Status={decision.status})")
    except Exception as e:
        logger.error(f"[Worker] Unexpected error executing Decision ID={decision_id}: {e}")
        db.rollback()
        try:
            decision = db.execute(
                select(Decision).where(Decision.id == decision_id)
            ).scalar_one_or_none()
            if decision:
                decision.status = "FAILED"
                decision.updated_at = _utc_now()
                for rec in decision.execution_records:
                    if rec.status in ("PENDING", "RUNNING"):
                        rec.status = "FAILED"
                        rec.error_message = str(e)
                db.commit()
        except Exception as inner_e:
            logger.error(f"[Worker] Failed to update error state: {inner_e}")
    finally:
        db.close()


@router.post(
    "",
    response_model=DecisionSummaryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new strategic decision request and dispatch LangGraph workflow",
)
def create_decision(
    body: DecisionCreateRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> DecisionSummaryResponse:
    """Create a new decision belonging strictly to the authenticated user and begin execution."""
    new_decision = Decision(
        user_id=current_user.id,
        title=body.title.strip(),
        business_question=body.business_question.strip(),
        objective=body.objective.strip(),
        department=body.department.strip(),
        priority=body.priority.strip(),
        context=body.context.strip() if body.context else None,
        constraints=body.constraints.strip() if body.constraints else None,
        status="PENDING",
    )

    db.add(new_decision)
    db.flush()

    # Pre-create execution records in PENDING status
    for agent_name in body.selected_agents:
        rec = DecisionExecutionRecord(
            decision_id=new_decision.id,
            agent_name=agent_name,
            status="PENDING",
        )
        db.add(rec)

    db.commit()
    db.refresh(new_decision)

    # Dispatch asynchronous background execution
    options_payload = [opt.model_dump() for opt in body.options]
    background_tasks.add_task(
        execute_decision_pipeline_background,
        decision_id=new_decision.id,
        options=options_payload,
        selected_agents=body.selected_agents,
        domain=body.domain,
    )

    return DecisionSummaryResponse.model_validate(new_decision)


@router.get(
    "",
    response_model=List[DecisionSummaryResponse],
    summary="List strategic decisions belonging to the authenticated user",
)
def list_decisions(
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> List[DecisionSummaryResponse]:
    """Retrieve only the decisions belonging to the authenticated user, ordered newest first."""
    decisions = db.execute(
        select(Decision)
        .where(Decision.user_id == current_user.id)
        .order_by(desc(Decision.created_at))
    ).scalars().all()

    return [DecisionSummaryResponse.model_validate(d) for d in decisions]


@router.get(
    "/{decision_id}",
    response_model=DecisionDetailResponse,
    summary="Get complete decision detail, execution traces, and specialist findings",
)
def get_decision_detail(
    decision_id: str,
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> DecisionDetailResponse:
    """Retrieve full detail for a decision. Enforces strict ownership: caller cannot view other users' decisions."""
    decision = db.execute(
        select(Decision).where(Decision.id == decision_id)
    ).scalar_one_or_none()

    if not decision:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Decision '{decision_id}' not found.",
        )

    # Strict user ownership check
    if decision.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Decision '{decision_id}' not found.",
        )

    # Collate citations and findings from execution records
    all_citations: List[str] = []
    findings_map: Dict[str, Any] = {}

    for rec in decision.execution_records:
        if rec.structured_output:
            findings_map[rec.agent_name] = rec.structured_output
            for cit in rec.structured_output.get("citations", []):
                if cit not in all_citations:
                    all_citations.append(cit)

    return DecisionDetailResponse(
        id=decision.id,
        user_id=decision.user_id,
        title=decision.title,
        business_question=decision.business_question,
        objective=decision.objective,
        department=decision.department,
        priority=decision.priority,
        context=decision.context,
        constraints=decision.constraints,
        status=decision.status,
        created_at=decision.created_at,
        updated_at=decision.updated_at,
        execution_records=[
            AgentExecutionResponse.model_validate(r) for r in decision.execution_records
        ],
        citations=all_citations,
        findings=findings_map,
    )
