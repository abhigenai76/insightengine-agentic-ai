"""Simulation Engine data models and structures for InsightEngine (Phase 4).

Represents baseline financial evidence, user hypothetical assumptions,
and deterministic calculation outputs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class BaselineFinancialMetrics:
    """Canonical observed baseline financial metrics from audited SEC Form 10-K disclosures."""

    total_revenue_billion: float = 648.125
    operating_income_billion: float = 27.011
    operating_expense_billion: float = 621.114
    operating_margin_pct: float = 4.1676
    net_sales_billion: Optional[float] = 642.637
    source_citation: str = (
        "Walmart Inc. Form 10-K for Fiscal Year Ended January 31, 2024 "
        "(Item 8 - Consolidated Statements of Income, p. 54)"
    )
    provenance_class: str = "REAL_PUBLIC_DATA"
    period: str = "FY2024"


@dataclass
class SimulationInputItem:
    """User-defined hypothetical input assumption."""

    variable_name: str
    assumed_value: float
    unit: str
    baseline_value: Optional[float] = None
    source_type: str = "SIMULATION_ASSUMPTION"
    rationale: Optional[str] = None


@dataclass
class CalculatedMetric:
    """Auditable calculated metric output retaining baseline, simulated value, delta, and formula."""

    metric_name: str
    baseline_value: Optional[float]
    simulated_value: float
    delta_value: float
    delta_percent: Optional[float]
    formula: str
    unit: str
    provenance: str = "DERIVED_DATA"


@dataclass
class SimulationEngineOutput:
    """Auditable result of a simulation run containing metrics and provenance metadata."""

    baseline: BaselineFinancialMetrics
    assumptions: List[SimulationInputItem]
    metrics: List[CalculatedMetric]
    validation_notes: List[str] = field(default_factory=list)
    scenario_type: str = "HYPOTHETICAL_SIMULATION"
    is_forecast: bool = False
    disclaimer: str = (
        "SIMULATION / HYPOTHETICAL / USER-DEFINED ASSUMPTION. "
        "These calculated figures represent synthetic scenario evaluations and "
        "must never be represented as actual Walmart operational results or guidance."
    )
