"""Recommendation and Strategic Decision Synthesis API routes (Phase 5)."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.recommendation import synthesize_decision_recommendation
from app.api.deps import require_authenticated_user
from app.core.logging import logger
from app.db.session import get_db
from app.models.decision import Decision
from app.models.recommendation import Recommendation
from app.models.user import User
from app.schemas.recommendation import (
    RecommendationDetailResponse,
    RecommendationSynthesisRequest,
)

router = APIRouter(prefix="/decisions", tags=["Recommendations"])


@router.post(
    "/{decision_id}/recommendation",
    response_model=RecommendationDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Synthesize an evidence-grounded strategic recommendation for a decision",
)
def create_recommendation(
    decision_id: str,
    body: Optional[RecommendationSynthesisRequest] = None,
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> RecommendationDetailResponse:
    """Execute Phase 5 Decision Synthesis and generate transparent, auditable recommendation."""
    decision = db.execute(
        select(Decision).where(Decision.id == decision_id)
    ).scalar_one_or_none()

    if not decision or decision.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Decision '{decision_id}' not found.",
        )

    include_simulations = body.include_simulations if body else True
    custom_strategic_focus = body.custom_strategic_focus if body else None
    domain = body.domain if body else None

    try:
        rec = synthesize_decision_recommendation(
            decision_id=decision_id,
            user_id=current_user.id,
            db=db,
            include_simulations=include_simulations,
            custom_strategic_focus=custom_strategic_focus,
            domain=domain,
        )
    except Exception as exc:
        logger.error(f"Error synthesizing recommendation for decision {decision_id}: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to synthesize recommendation: {exc}",
        )

    return RecommendationDetailResponse.model_validate(rec)


@router.get(
    "/{decision_id}/recommendation",
    response_model=RecommendationDetailResponse,
    summary="Retrieve the synthesized strategic recommendation for a decision",
)
def get_recommendation(
    decision_id: str,
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> RecommendationDetailResponse:
    """Retrieve existing strategic recommendation with strict user ownership isolation."""
    decision = db.execute(
        select(Decision).where(Decision.id == decision_id)
    ).scalar_one_or_none()

    if not decision or decision.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Decision '{decision_id}' not found.",
        )

    rec = db.execute(
        select(Recommendation).where(Recommendation.decision_id == decision_id)
    ).scalar_one_or_none()

    if not rec:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No recommendation has been synthesized yet for decision '{decision_id}'.",
        )

    return RecommendationDetailResponse.model_validate(rec)
