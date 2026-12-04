"""Simulation API routes for creating, running, comparing, and deleting what-if scenarios."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import require_authenticated_user
from app.core.logging import logger
from app.db.session import get_db
from app.models.decision import Decision
from app.models.simulation import Simulation, SimulationInput, SimulationResult
from app.models.user import User
from app.schemas.simulation import (
    SimulationCreateRequest,
    SimulationDetailResponse,
    SimulationInputCreate,
    SimulationInputResponse,
    SimulationSummaryResponse,
)
from app.simulation.engine import SimulationEngine
from app.simulation.models import SimulationInputItem as EngineInputItem
from app.simulation.validators import SimulationValidationError

router = APIRouter(prefix="/simulations", tags=["Simulations"])


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _build_detail_response(
    sim: Simulation,
    engine: Optional[SimulationEngine] = None,
) -> SimulationDetailResponse:
    """Helper to assemble a SimulationDetailResponse including baseline context."""
    baseline = engine.resolve_baseline(decision_id=sim.decision_id) if engine else None

    return SimulationDetailResponse(
        id=sim.id,
        decision_id=sim.decision_id,
        user_id=sim.user_id,
        name=sim.name,
        description=sim.description,
        status=sim.status,
        base_currency=sim.base_currency,
        created_at=sim.created_at,
        updated_at=sim.updated_at,
        inputs=sim.inputs,
        results=sim.results,
        baseline_citation=baseline.source_citation if baseline else None,
        baseline_revenue=baseline.total_revenue_billion if baseline else None,
        baseline_operating_income=baseline.operating_income_billion if baseline else None,
        baseline_operating_expense=baseline.operating_expense_billion if baseline else None,
        baseline_operating_margin=baseline.operating_margin_pct if baseline else None,
    )


@router.post(
    "",
    response_model=SimulationDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new sandboxed simulation scenario",
)
def create_simulation(
    body: SimulationCreateRequest,
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> SimulationDetailResponse:
    """Create a new simulation scenario under an existing decision owned by the user."""
    # Verify that parent decision exists and belongs to current user
    decision = db.execute(
        select(Decision).where(Decision.id == body.decision_id)
    ).scalar_one_or_none()

    if not decision or decision.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Decision '{body.decision_id}' not found.",
        )

    # Create Simulation parent record
    new_simulation = Simulation(
        decision_id=body.decision_id,
        user_id=current_user.id,
        name=body.name.strip(),
        description=body.description.strip() if body.description else None,
        status="DRAFT",
        base_currency=body.base_currency.strip().upper(),
    )
    db.add(new_simulation)
    db.flush()

    # Create SimulationInput records
    for inp in body.inputs:
        sim_input = SimulationInput(
            simulation_id=new_simulation.id,
            variable_name=inp.variable_name.strip(),
            baseline_value=inp.baseline_value,
            assumed_value=inp.assumed_value,
            unit=inp.unit.strip(),
            source_type=inp.source_type or "SIMULATION_ASSUMPTION",
            rationale=inp.rationale.strip() if inp.rationale else None,
        )
        db.add(sim_input)

    db.commit()
    db.refresh(new_simulation)

    engine = SimulationEngine(db=db)
    return _build_detail_response(new_simulation, engine=engine)


@router.get(
    "",
    response_model=List[SimulationSummaryResponse],
    summary="List simulations belonging to the authenticated user",
)
def list_simulations(
    decision_id: Optional[str] = Query(None, description="Optional decision filter"),
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> List[SimulationSummaryResponse]:
    """Retrieve simulations belonging strictly to the authenticated user."""
    query = (
        select(Simulation)
        .where(Simulation.user_id == current_user.id)
        .order_by(desc(Simulation.created_at))
    )
    if decision_id:
        query = query.where(Simulation.decision_id == decision_id)

    simulations = db.execute(query).scalars().all()

    results = []
    for s in simulations:
        summary = SimulationSummaryResponse(
            id=s.id,
            decision_id=s.decision_id,
            user_id=s.user_id,
            name=s.name,
            description=s.description,
            status=s.status,
            base_currency=s.base_currency,
            created_at=s.created_at,
            updated_at=s.updated_at,
            input_count=len(s.inputs),
            result_count=len(s.results),
        )
        results.append(summary)

    return results


@router.get(
    "/{simulation_id}",
    response_model=SimulationDetailResponse,
    summary="Get complete simulation scenario detail and calculated metrics",
)
def get_simulation_detail(
    simulation_id: str,
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> SimulationDetailResponse:
    """Retrieve full detail for a simulation. Enforces strict user ownership isolation."""
    sim = db.execute(
        select(Simulation).where(Simulation.id == simulation_id)
    ).scalar_one_or_none()

    if not sim or sim.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulation '{simulation_id}' not found.",
        )

    engine = SimulationEngine(db=db)
    return _build_detail_response(sim, engine=engine)


@router.post(
    "/{simulation_id}/run",
    response_model=SimulationDetailResponse,
    summary="Execute sandboxed deterministic calculation engine for this scenario",
)
def run_simulation(
    simulation_id: str,
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> SimulationDetailResponse:
    """Run the deterministic calculation pipeline for user assumptions against baseline evidence."""
    sim = db.execute(
        select(Simulation).where(Simulation.id == simulation_id)
    ).scalar_one_or_none()

    if not sim or sim.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulation '{simulation_id}' not found.",
        )

    if not sim.inputs:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Cannot run simulation with zero assumption variables.",
        )

    # Convert ORM inputs to EngineInputItems
    engine_inputs: List[EngineInputItem] = [
        EngineInputItem(
            variable_name=inp.variable_name,
            baseline_value=inp.baseline_value,
            assumed_value=inp.assumed_value,
            unit=inp.unit,
            source_type=inp.source_type,
            rationale=inp.rationale,
        )
        for inp in sim.inputs
    ]

    engine = SimulationEngine(db=db)

    try:
        engine_output = engine.run_simulation(
            inputs=engine_inputs,
            decision_id=sim.decision_id,
        )
    except SimulationValidationError as ve:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"validation_error": ve.to_dict()},
        )

    # Clean existing results if re-running
    for existing_res in list(sim.results):
        db.delete(existing_res)
    db.flush()

    # Persist newly calculated results
    for m in engine_output.metrics:
        res = SimulationResult(
            simulation_id=sim.id,
            metric_name=m.metric_name,
            baseline_value=m.baseline_value,
            simulated_value=m.simulated_value,
            delta_value=m.delta_value,
            delta_percent=m.delta_percent,
            formula=m.formula,
            provenance=m.provenance,
        )
        db.add(res)

    sim.status = "COMPLETED"
    sim.updated_at = _utc_now()
    db.commit()
    db.refresh(sim)

    detail_resp = _build_detail_response(sim, engine=engine)
    detail_resp.validation_notes = engine_output.validation_notes
    return detail_resp


@router.delete(
    "/{simulation_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a simulation scenario and its calculated results",
)
def delete_simulation(
    simulation_id: str,
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Delete a simulation scenario. Strictly enforces user ownership. Never touches source records."""
    sim = db.execute(
        select(Simulation).where(Simulation.id == simulation_id)
    ).scalar_one_or_none()

    if not sim or sim.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulation '{simulation_id}' not found.",
        )

    db.delete(sim)
    db.commit()

    return {
        "status": "success",
        "message": f"Simulation '{simulation_id}' successfully deleted.",
        "simulation_id": simulation_id,
    }
