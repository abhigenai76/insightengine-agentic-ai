"""Validation rules for InsightEngine Decision Simulation Engine (Phase 4).

Strictly validates user hypothetical assumptions before simulation calculations execute.
Rejects invalid, impossible, conflicting, or malformed scenario definitions.
Does NOT silently repair user assumptions.
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional

from app.simulation.models import BaselineFinancialMetrics, SimulationInputItem


class SimulationValidationError(Exception):
    """Structured validation failure for simulation assumptions."""

    def __init__(self, field: str, message: str, code: str):
        super().__init__(message)
        self.field = field
        self.message = message
        self.code = code

    def to_dict(self) -> Dict[str, str]:
        return {
            "field": self.field,
            "message": self.message,
            "code": self.code,
        }


def validate_numeric(val: float, field_name: str) -> None:
    """Ensure value is a finite number (reject NaN, Inf)."""
    if not isinstance(val, (int, float)):
        raise SimulationValidationError(
            field=field_name,
            message=f"Variable '{field_name}' must be a valid number.",
            code="MALFORMED_NUMERIC",
        )
    if math.isnan(val) or math.isinf(val):
        raise SimulationValidationError(
            field=field_name,
            message=f"Variable '{field_name}' contains non-finite numerical value (NaN/Infinity).",
            code="NON_FINITE_NUMERIC",
        )


def validate_baseline(baseline: BaselineFinancialMetrics) -> None:
    """Validate that baseline financial metrics are present and mathematically valid."""
    if baseline.total_revenue_billion is None or baseline.total_revenue_billion <= 0:
        raise SimulationValidationError(
            field="baseline.total_revenue_billion",
            message="Baseline total revenue must be positive to perform scenario simulations.",
            code="INVALID_BASELINE_REVENUE",
        )
    if baseline.operating_expense_billion is None or baseline.operating_expense_billion < 0:
        raise SimulationValidationError(
            field="baseline.operating_expense_billion",
            message="Baseline operating expenses must be non-negative.",
            code="INVALID_BASELINE_OPEX",
        )


def validate_assumptions(
    assumptions: List[SimulationInputItem],
    baseline: BaselineFinancialMetrics,
) -> None:
    """Execute comprehensive domain validation rules on scenario inputs."""
    if not assumptions:
        raise SimulationValidationError(
            field="inputs",
            message="At least one scenario assumption variable must be defined to run simulation.",
            code="EMPTY_ASSUMPTIONS",
        )

    # 1. Validate baseline metrics
    validate_baseline(baseline)

    # Index assumptions by canonical variable name
    var_map: Dict[str, SimulationInputItem] = {}
    for item in assumptions:
        v_name = item.variable_name.strip().lower()
        validate_numeric(item.assumed_value, item.variable_name)

        if v_name in var_map:
            raise SimulationValidationError(
                field=item.variable_name,
                message=f"Duplicate assumption variable '{item.variable_name}' specified.",
                code="DUPLICATE_VARIABLE",
            )
        var_map[v_name] = item

    # 2. Variable-specific range validations
    # Revenue change %
    if "revenue_change_pct" in var_map:
        val = var_map["revenue_change_pct"].assumed_value
        if val < -100.0:
            raise SimulationValidationError(
                field="revenue_change_pct",
                message=f"Revenue change percentage cannot be less than -100% (got {val}%).",
                code="IMPOSSIBLE_PERCENTAGE",
            )
        if val > 500.0:
            raise SimulationValidationError(
                field="revenue_change_pct",
                message=f"Revenue growth assumption of {val}% exceeds reasonable retail bounds (>500%).",
                code="OUT_OF_BOUNDS_PERCENTAGE",
            )

    # Price change %
    if "price_change_pct" in var_map:
        val = var_map["price_change_pct"].assumed_value
        if val < -100.0:
            raise SimulationValidationError(
                field="price_change_pct",
                message=f"Price reduction cannot exceed -100% (got {val}%).",
                code="IMPOSSIBLE_PERCENTAGE",
            )
        if val > 300.0:
            raise SimulationValidationError(
                field="price_change_pct",
                message=f"Price increase of {val}% exceeds realistic enterprise retail scenario bounds.",
                code="OUT_OF_BOUNDS_PERCENTAGE",
            )

    # Volume change %
    if "volume_change_pct" in var_map:
        val = var_map["volume_change_pct"].assumed_value
        if val < -100.0:
            raise SimulationValidationError(
                field="volume_change_pct",
                message=f"Sales volume drop cannot exceed -100% (negative volume is impossible; got {val}%).",
                code="NEGATIVE_VOLUME",
            )

    # Operating expense change %
    if "operating_expense_change_pct" in var_map:
        val = var_map["operating_expense_change_pct"].assumed_value
        if val < -100.0:
            raise SimulationValidationError(
                field="operating_expense_change_pct",
                message=f"Operating expense reduction cannot exceed -100% (got {val}%).",
                code="IMPOSSIBLE_PERCENTAGE",
            )

    # Expense growth %
    if "expense_growth_pct" in var_map:
        val = var_map["expense_growth_pct"].assumed_value
        if val < -100.0:
            raise SimulationValidationError(
                field="expense_growth_pct",
                message=f"Expense reduction cannot exceed -100% (got {val}%).",
                code="IMPOSSIBLE_PERCENTAGE",
            )

    # Store count change % or delta
    if "store_count_change_pct" in var_map:
        val = var_map["store_count_change_pct"].assumed_value
        if val < -100.0:
            raise SimulationValidationError(
                field="store_count_change_pct",
                message=f"Store reduction cannot exceed -100% (got {val}%).",
                code="NEGATIVE_STORES",
            )

    # Direct revenue input
    if "assumed_revenue_billion" in var_map:
        val = var_map["assumed_revenue_billion"].assumed_value
        if val <= 0:
            raise SimulationValidationError(
                field="assumed_revenue_billion",
                message=f"Assumed revenue must be strictly positive (got {val}).",
                code="NEGATIVE_REVENUE",
            )

    # Direct operating expense input
    if "assumed_operating_expense_billion" in var_map:
        val = var_map["assumed_operating_expense_billion"].assumed_value
        if val < 0:
            raise SimulationValidationError(
                field="assumed_operating_expense_billion",
                message=f"Assumed operating expense cannot be negative (got {val}).",
                code="NEGATIVE_OPEX",
            )

    # 3. Conflicting assumptions detection
    # E.g., specifying both direct revenue and percentage change with diverging directives
    if "revenue_change_pct" in var_map and "assumed_revenue_billion" in var_map:
        pct_val = var_map["revenue_change_pct"].assumed_value
        abs_val = var_map["assumed_revenue_billion"].assumed_value
        calculated_from_pct = baseline.total_revenue_billion * (1.0 + pct_val / 100.0)
        if abs(calculated_from_pct - abs_val) > 0.5:
            raise SimulationValidationError(
                field="revenue_change_pct",
                message=(
                    f"Conflicting revenue assumptions: 'revenue_change_pct' implies "
                    f"${calculated_from_pct:.2f}B while 'assumed_revenue_billion' specifies "
                    f"${abs_val:.2f}B. Provide either percentage or direct value."
                ),
                code="CONFLICTING_ASSUMPTIONS",
            )

    # E.g., specifying both price & volume changes AND conflicting revenue change %
    if "revenue_change_pct" in var_map and ("price_change_pct" in var_map or "volume_change_pct" in var_map):
        p_pct = var_map.get("price_change_pct", SimulationInputItem("", 0.0, "%")).assumed_value
        v_pct = var_map.get("volume_change_pct", SimulationInputItem("", 0.0, "%")).assumed_value
        implied_rev_pct = ((1.0 + p_pct / 100.0) * (1.0 + v_pct / 100.0) - 1.0) * 100.0
        rev_pct = var_map["revenue_change_pct"].assumed_value
        if abs(implied_rev_pct - rev_pct) > 0.5:
            raise SimulationValidationError(
                field="revenue_change_pct",
                message=(
                    f"Conflicting revenue drivers: combined price ({p_pct}%) and volume ({v_pct}%) "
                    f"shifts imply {implied_rev_pct:.2f}% revenue change, but revenue_change_pct is "
                    f"explicitly set to {rev_pct}%. Provide either drivers or aggregate revenue change."
                ),
                code="CONFLICTING_ASSUMPTIONS",
            )
