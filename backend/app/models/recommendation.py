"""Recommendation and Decision Synthesis ORM models for InsightEngine (Phase 5).

Represents evidence-grounded strategic recommendations, alternative options,
transparent multi-criteria scores, risks, assumptions, and evidence gaps.

Strictly enforces:
- Immutability of canonical Knowledge Base source records
- Explicit provenance tagging (REAL_PUBLIC_DATA, DERIVED_DATA, SIMULATION_ASSUMPTION, INSUFFICIENT_EVIDENCE)
- Separation of observed empirical disclosures from hypothetical simulation assumptions
- Structured rationale persistence without private chain-of-thought
"""

from __future__ import annotations

import math
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.db.base import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Recommendation(Base):
    """Synthesized strategic recommendation for an executive decision."""

    __tablename__ = "recommendations"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    decision_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("decisions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    recommended_option_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        nullable=True,
    )
    recommendation_summary: Mapped[str] = mapped_column(Text, nullable=False)
    methodology_version: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="1.0.0-deterministic",
    )
    confidence_level: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="PRELIMINARY_EVIDENCE_LIMITED",
    )
    confidence_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=35.0,
    )
    evidence_coverage_pct: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=25.0,
    )
    supporting_factors: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    counterarguments: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    assumptions: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    evidence_gaps: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    uncertainties: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utc_now,
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utc_now,
        onupdate=_utc_now,
        nullable=False,
    )

    # Relationships
    options: Mapped[List[RecommendationOption]] = relationship(
        "RecommendationOption",
        back_populates="recommendation",
        cascade="all, delete-orphan",
        order_by="RecommendationOption.rank",
    )
    risks: Mapped[List[RecommendationRisk]] = relationship(
        "RecommendationRisk",
        back_populates="recommendation",
        cascade="all, delete-orphan",
        order_by="RecommendationRisk.severity",
    )
    evidence_items: Mapped[List[RecommendationEvidence]] = relationship(
        "RecommendationEvidence",
        back_populates="recommendation",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Recommendation id={self.id} decision_id={self.decision_id} confidence={self.confidence_level}>"

    @property
    def primary_option(self) -> Optional[RecommendationOption]:
        if self.options:
            for opt in self.options:
                if getattr(opt, "is_recommended", False) or getattr(opt, "rank", None) == 1:
                    return opt
            return self.options[0]
        return None

    @property
    def score_status(self) -> str:
        if hasattr(self, "_score_status") and self._score_status is not None:
            return self._score_status
        # Ensure the primary recommendation's status consistently reflects its actual primary option
        primary = self.primary_option
        if primary is not None:
            return primary.score_status
        return "AVAILABLE"

    @score_status.setter
    def score_status(self, value: str) -> None:
        self._score_status = value

    @property
    def score_reason(self) -> Optional[str]:
        if hasattr(self, "_score_reason") and self._score_reason is not None:
            return self._score_reason
        primary = self.primary_option
        if primary is not None:
            return primary.score_reason
        return None

    @score_reason.setter
    def score_reason(self, value: Optional[str]) -> None:
        self._score_reason = value


class RecommendationOption(Base):
    """Strategic option evaluated and compared during recommendation synthesis."""

    __tablename__ = "recommendation_options"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    recommendation_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("recommendations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    option_id: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    is_recommended: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    rank: Mapped[int] = mapped_column(Integer, default=1, nullable=False, index=True)
    composite_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True, default=None)
    required_actions: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    financial_implications: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    customer_implications: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    market_implications: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    competitor_implications: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    operational_risks: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    assumptions: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    evidence_gaps: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    simulation_reference: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)

    # Relationships
    recommendation: Mapped[Recommendation] = relationship(
        "Recommendation",
        back_populates="options",
    )
    criterion_results: Mapped[List[RecommendationCriterionResult]] = relationship(
        "RecommendationCriterionResult",
        back_populates="option",
        cascade="all, delete-orphan",
        order_by="RecommendationCriterionResult.criterion_name",
    )

    def __repr__(self) -> str:
        return f"<RecommendationOption id={self.id} title='{self.title[:30]}' rank={self.rank} recommended={self.is_recommended}>"

    @property
    def score_status(self) -> str:
        if hasattr(self, "_score_status") and self._score_status is not None:
            return self._score_status
        # Explicit stored status takes precedence over option ID inference
        if self.financial_implications and isinstance(self.financial_implications, dict) and "score_status" in self.financial_implications:
            explicit = self.financial_implications["score_status"]
            # Fail safely if explicit AVAILABLE has a missing or invalid numerical score
            if explicit == "AVAILABLE" and (self.composite_score is None or (isinstance(self.composite_score, float) and math.isnan(self.composite_score))):
                return "WITHHELD"
            return explicit
        if self.composite_score is None:
            return "WITHHELD"
        if self.composite_score == 0.0 and self.option_id and self.option_id.startswith("OPT-AUTO-"):
            return "WITHHELD"
        return "AVAILABLE"

    @score_status.setter
    def score_status(self, value: str) -> None:
        self._score_status = value

    @property
    def score_reason(self) -> Optional[str]:
        if hasattr(self, "_score_reason") and self._score_reason is not None:
            return self._score_reason
        if self.financial_implications and isinstance(self.financial_implications, dict) and "score_reason" in self.financial_implications:
            return self.financial_implications["score_reason"]
        if self.score_status == "WITHHELD":
            return "Available public evidence does not substantiate a defensible numerical composite score."
        return None

    @score_reason.setter
    def score_reason(self, value: Optional[str]) -> None:
        self._score_reason = value


class RecommendationCriterionResult(Base):
    """Transparent deterministic evaluation score for an individual criterion dimension."""

    __tablename__ = "recommendation_criterion_results"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    option_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("recommendation_options.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    criterion_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    weight: Mapped[float] = mapped_column(Float, nullable=False)
    raw_score: Mapped[float] = mapped_column(Float, nullable=False)
    weighted_score: Mapped[float] = mapped_column(Float, nullable=False)
    calculation: Mapped[str] = mapped_column(Text, nullable=False)
    input_evidence: Mapped[str] = mapped_column(Text, nullable=False)
    provenance: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="DERIVED_DATA",
    )

    # Relationship back to parent Option
    option: Mapped[RecommendationOption] = relationship(
        "RecommendationOption",
        back_populates="criterion_results",
    )

    def __repr__(self) -> str:
        return f"<RecommendationCriterionResult criterion={self.criterion_name} raw={self.raw_score} weighted={self.weighted_score}>"


class RecommendationRisk(Base):
    """Structured operational, financial, market, or data risk factor."""

    __tablename__ = "recommendation_risks"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    recommendation_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("recommendations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    risk_id: Mapped[str] = mapped_column(String(50), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    evidence: Mapped[str] = mapped_column(Text, nullable=False)
    mitigation: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_gap: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationship back to parent Recommendation
    recommendation: Mapped[Recommendation] = relationship(
        "Recommendation",
        back_populates="risks",
    )

    def __repr__(self) -> str:
        return f"<RecommendationRisk id={self.risk_id} category={self.category} severity={self.severity}>"


class RecommendationEvidence(Base):
    """Attached empirical citation or evidence baseline linking recommendation claims to source chunks."""

    __tablename__ = "recommendation_evidence"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    recommendation_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("recommendations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    chunk_id: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    source_id: Mapped[str] = mapped_column(String(100), nullable=False)
    citation: Mapped[str] = mapped_column(Text, nullable=False)
    domain: Mapped[str] = mapped_column(String(50), nullable=False)
    provenance_class: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="REAL_PUBLIC_DATA",
    )
    relevance_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationship back to parent Recommendation
    recommendation: Mapped[Recommendation] = relationship(
        "Recommendation",
        back_populates="evidence_items",
    )

    def __repr__(self) -> str:
        return f"<RecommendationEvidence id={self.id} domain={self.domain} prov={self.provenance_class}>"
