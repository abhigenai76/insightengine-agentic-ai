"""Simulation and Scenario ORM models for InsightEngine (Phase 4).

Represents sandboxed "what-if" decision simulations, user-defined hypothetical
assumptions, and auditable deterministic calculation results.

Strictly enforces:
- Immutability of canonical Knowledge Base source records
- Explicit provenance tagging (REAL_PUBLIC_DATA, DERIVED_DATA, SIMULATION_ASSUMPTION)
- User ownership and decision linkage
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy import DateTime, Float, ForeignKey, Index, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Simulation(Base):
    """Sandboxed strategic simulation record belonging to a Decision and User."""

    __tablename__ = "simulations"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    decision_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("decisions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="DRAFT",
        index=True,
    )
    base_currency: Mapped[str] = mapped_column(String(10), nullable=False, default="USD")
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
    inputs: Mapped[List[SimulationInput]] = relationship(
        "SimulationInput",
        back_populates="simulation",
        cascade="all, delete-orphan",
        order_by="SimulationInput.variable_name",
    )
    results: Mapped[List[SimulationResult]] = relationship(
        "SimulationResult",
        back_populates="simulation",
        cascade="all, delete-orphan",
        order_by="SimulationResult.metric_name",
    )

    def __repr__(self) -> str:
        return f"<Simulation id={self.id} name='{self.name[:30]}' status={self.status}>"


class SimulationInput(Base):
    """User-defined hypothetical input assumption for a simulation scenario."""

    __tablename__ = "simulation_inputs"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    simulation_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("simulations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    variable_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    baseline_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    assumed_value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(50), nullable=False)
    source_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="SIMULATION_ASSUMPTION",
    )
    rationale: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationship back to parent Simulation
    simulation: Mapped[Simulation] = relationship("Simulation", back_populates="inputs")

    def __repr__(self) -> str:
        return (
            f"<SimulationInput id={self.id} variable='{self.variable_name}' "
            f"assumed={self.assumed_value} {self.unit} source_type={self.source_type}>"
        )


class SimulationResult(Base):
    """Auditable deterministic calculation output for a simulation scenario."""

    __tablename__ = "simulation_results"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    simulation_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("simulations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    metric_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    baseline_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    simulated_value: Mapped[float] = mapped_column(Float, nullable=False)
    delta_value: Mapped[float] = mapped_column(Float, nullable=False)
    delta_percent: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    formula: Mapped[str] = mapped_column(Text, nullable=False)
    provenance: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="DERIVED_DATA",
    )

    # Relationship back to parent Simulation
    simulation: Mapped[Simulation] = relationship("Simulation", back_populates="results")

    def __repr__(self) -> str:
        return (
            f"<SimulationResult id={self.id} metric='{self.metric_name}' "
            f"simulated={self.simulated_value} delta={self.delta_value}>"
        )
