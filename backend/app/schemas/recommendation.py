"""Pydantic schemas for InsightEngine Recommendation and Decision Synthesis API (Phase 5)."""

from __future__ import annotations

import math
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class RecommendationCriterionResultResponse(BaseModel):
    """Evaluation result for an individual scoring dimension."""

    id: str
    criterion_name: str
    weight: float
    raw_score: float
    weighted_score: float
    calculation: str
    input_evidence: str
    provenance: str

    model_config = ConfigDict(from_attributes=True)


class RecommendationOptionResponse(BaseModel):
    """Strategic option evaluated and compared during synthesis."""

    id: str
    option_id: str
    title: str
    description: str
    rationale: str
    is_recommended: bool
    rank: int
    composite_score: Optional[float] = Field(
        default=None,
        description="Deterministic multi-criteria composite score (0-100), or None if withheld",
    )
    score_status: str = Field(
        default="AVAILABLE",
        description="Score availability status ('AVAILABLE' or 'WITHHELD')",
    )
    score_reason: Optional[str] = Field(
        default=None,
        description="Explicit explanation when numerical composite score is withheld or unavailable",
    )
    required_actions: List[str]
    financial_implications: Dict[str, Any]
    customer_implications: Optional[str]
    market_implications: Optional[str]
    competitor_implications: Optional[str]
    operational_risks: List[str]
    assumptions: List[str]
    evidence_gaps: List[str]
    simulation_reference: Optional[Dict[str, Any]]
    criterion_results: List[RecommendationCriterionResultResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)

    @model_validator(mode="after")
    def handle_score_availability(self) -> RecommendationOptionResponse:
        """Validate score availability and enforce consistency between status and score.

        Rules:
        - Explicit WITHHELD: Persist/serialize composite_score as None/null, preserve WITHHELD status and reason.
        - Explicit AVAILABLE: Preserve validated numerical score (even with OPT-AUTO-* prefix).
          If composite_score is None or NaN, fail safely to WITHHELD.
        - Missing or unexpected status: Fail safely for 0.0 with known withheld prefix or null scores.
        """
        # 1. Explicit WITHHELD
        if self.score_status == "WITHHELD":
            self.composite_score = None
            if not self.score_reason:
                self.score_reason = (
                    "Available public evidence does not substantiate a defensible numerical composite score."
                )
            return self

        # 2. Explicit AVAILABLE
        if self.score_status == "AVAILABLE":
            if self.composite_score is None or (isinstance(self.composite_score, float) and math.isnan(self.composite_score)):
                self.score_status = "WITHHELD"
                self.composite_score = None
                if not self.score_reason:
                    self.score_reason = (
                        "Available public evidence does not substantiate a defensible numerical composite score."
                    )
            return self

        # 3. Missing or unexpected status
        if self.composite_score is None:
            self.score_status = "WITHHELD"
            if not self.score_reason:
                self.score_reason = (
                    "Available public evidence does not substantiate a defensible numerical composite score."
                )
        elif self.composite_score == 0.0 and self.option_id and self.option_id.startswith("OPT-AUTO-"):
            self.score_status = "WITHHELD"
            self.composite_score = None
            if not self.score_reason:
                self.score_reason = (
                    "Available public evidence does not substantiate a defensible numerical composite score."
                )
        else:
            self.score_status = "AVAILABLE"

        return self


class RecommendationRiskResponse(BaseModel):
    """Structured risk factor with severity and mitigation."""

    id: str
    risk_id: str
    category: str
    description: str
    severity: str
    evidence: str
    mitigation: str
    evidence_gap: Optional[str]

    model_config = ConfigDict(from_attributes=True)


class RecommendationEvidenceResponse(BaseModel):
    """Empirical citation linking recommendation claims to Knowledge Base chunks."""

    id: str
    chunk_id: Optional[str]
    source_id: str
    citation: str
    domain: str
    provenance_class: str
    relevance_note: Optional[str]

    model_config = ConfigDict(from_attributes=True)


class RecommendationDetailResponse(BaseModel):
    """Comprehensive auditable recommendation synthesis output."""

    id: str
    decision_id: str
    user_id: str
    recommended_option_id: Optional[str]
    recommendation_summary: str
    methodology_version: str
    confidence_level: str
    confidence_score: float
    evidence_coverage_pct: float
    score_status: Optional[str] = Field(
        default="AVAILABLE",
        description="Overall score availability status ('AVAILABLE', 'WITHHELD')",
    )
    score_reason: Optional[str] = Field(
        default=None,
        description="Explicit explanation when numerical recommendation score is withheld or unavailable",
    )
    supporting_factors: List[str]
    counterarguments: List[str]
    assumptions: List[str]
    evidence_gaps: List[str]
    uncertainties: List[str]
    created_at: datetime
    updated_at: datetime
    options: List[RecommendationOptionResponse] = Field(default_factory=list)
    risks: List[RecommendationRiskResponse] = Field(default_factory=list)
    evidence_items: List[RecommendationEvidenceResponse] = Field(default_factory=list)
    disclaimer: str = (
        "DECISION SUPPORT ONLY. This strategic assessment synthesizes verified public SEC disclosures "
        "and hypothetical simulation assumptions. It is not an autonomous directive and does not execute real-world changes."
    )

    model_config = ConfigDict(from_attributes=True)

    @model_validator(mode="after")
    def handle_detail_score_availability(self) -> RecommendationDetailResponse:
        """Surface withheld status if any option has a withheld composite score."""
        if any(opt.score_status == "WITHHELD" or opt.composite_score is None for opt in self.options):
            self.score_status = "WITHHELD"
            if not self.score_reason:
                self.score_reason = (
                    "Available public evidence does not substantiate a defensible numerical composite score."
                )
        return self


class RecommendationSynthesisRequest(BaseModel):
    """Request payload to initiate Phase 5 recommendation synthesis."""

    include_simulations: bool = Field(
        default=True,
        description="Whether to incorporate existing saved simulation outputs into strategic evaluation",
    )
    custom_strategic_focus: Optional[str] = Field(
        default=None,
        description="Optional executive focus area to emphasize during trade-off analysis",
    )
    domain: Optional[str] = Field(
        default=None,
        description="Optional domain identifier ('walmart_us' or 'automotive_bev')",
    )
