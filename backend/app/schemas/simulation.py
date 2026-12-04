"""Pydantic schemas for InsightEngine Simulation API (Phase 4)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class SimulationInputCreate(BaseModel):
    """Input payload for a hypothetical simulation variable."""

    variable_name: str = Field(
        ...,
        description="Driver variable name (e.g., revenue_change_pct, operating_expense_change_pct)",
    )
    assumed_value: float = Field(
        ...,
        description="User-defined hypothetical assumed value",
    )
    unit: str = Field(
        default="%",
        description="Unit of measurement (e.g., %, USD Billion, Count)",
    )
    baseline_value: Optional[float] = Field(
        default=None,
        description="Observed baseline value if applicable",
    )
    source_type: str = Field(
        default="SIMULATION_ASSUMPTION",
        description="Data provenance (SIMULATION_ASSUMPTION, REAL_PUBLIC_DATA, DERIVED_DATA)",
    )
    rationale: Optional[str] = Field(
        default=None,
        description="Strategic rationale or hypothesis explaining this assumption",
    )


class SimulationInputResponse(BaseModel):
    """Serialized representation of a simulation input record."""

    id: str
    variable_name: str
    baseline_value: Optional[float]
    assumed_value: float
    unit: str
    source_type: str
    rationale: Optional[str]

    model_config = ConfigDict(from_attributes=True)


class SimulationResultResponse(BaseModel):
    """Serialized representation of a calculated simulation result."""

    id: str
    metric_name: str
    baseline_value: Optional[float]
    simulated_value: float
    delta_value: float
    delta_percent: Optional[float]
    formula: str
    provenance: str

    model_config = ConfigDict(from_attributes=True)


class SimulationCreateRequest(BaseModel):
    """Request payload to create a new simulation record."""

    decision_id: str = Field(
        ...,
        description="ID of the parent decision this simulation evaluates",
    )
    name: str = Field(
        ...,
        min_length=3,
        max_length=255,
        description="Descriptive scenario name (e.g., Scenario A: +5% Revenue, +2% Opex)",
    )
    description: Optional[str] = Field(
        default=None,
        description="Scenario hypothesis and contextual notes",
    )
    base_currency: str = Field(
        default="USD",
        max_length=10,
        description="Base currency for financial metrics",
    )
    inputs: List[SimulationInputCreate] = Field(
        default_factory=list,
        description="List of hypothetical assumption variables",
    )


class SimulationSummaryResponse(BaseModel):
    """Summary representation of a simulation."""

    id: str
    decision_id: str
    user_id: str
    name: str
    description: Optional[str]
    status: str
    base_currency: str
    created_at: datetime
    updated_at: datetime
    input_count: int = 0
    result_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class SimulationDetailResponse(BaseModel):
    """Comprehensive detail representation of a simulation including inputs and results."""

    id: str
    decision_id: str
    user_id: str
    name: str
    description: Optional[str]
    status: str
    base_currency: str
    created_at: datetime
    updated_at: datetime
    inputs: List[SimulationInputResponse] = Field(default_factory=list)
    results: List[SimulationResultResponse] = Field(default_factory=list)
    baseline_citation: Optional[str] = None
    baseline_revenue: Optional[float] = None
    baseline_operating_income: Optional[float] = None
    baseline_operating_expense: Optional[float] = None
    baseline_operating_margin: Optional[float] = None
    validation_notes: List[str] = Field(default_factory=list)
    disclaimer: str = (
        "SIMULATION / HYPOTHETICAL / USER-DEFINED ASSUMPTION. "
        "Outputs are derived in an isolated sandbox and must never be represented as actual Walmart operational data."
    )

    model_config = ConfigDict(from_attributes=True)
