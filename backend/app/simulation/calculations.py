"""Deterministic calculation routines for InsightEngine Simulation Engine (Phase 4).

All arithmetic calculations are strictly executed in deterministic Python.
Zero LLM arithmetic is trusted or executed in this module.

Provides mathematically transparent formulas, deltas, percentage changes,
and explicit provenance tracing (DERIVED_DATA).
"""

from __future__ import annotations

from typing import Dict, List, Optional

from app.simulation.models import (
    BaselineFinancialMetrics,
    CalculatedMetric,
    SimulationInputItem,
)


def calculate_simulation_metrics(
    assumptions: List[SimulationInputItem],
    baseline: BaselineFinancialMetrics,
) -> List[CalculatedMetric]:
    """Execute deterministic calculation pipeline for scenario assumptions against baseline."""
    var_map: Dict[str, SimulationInputItem] = {
        item.variable_name.strip().lower(): item for item in assumptions
    }

    # 1. Determine Simulated Revenue
    base_rev = baseline.total_revenue_billion
    sim_rev: float = base_rev
    rev_formula = "baseline_revenue"

    if "assumed_revenue_billion" in var_map:
        sim_rev = float(var_map["assumed_revenue_billion"].assumed_value)
        rev_formula = "assumed_revenue_billion"
    elif "revenue_change_pct" in var_map:
        pct = float(var_map["revenue_change_pct"].assumed_value)
        sim_rev = base_rev * (1.0 + pct / 100.0)
        rev_formula = f"baseline_revenue * (1 + {pct}% / 100)"
    elif "price_change_pct" in var_map or "volume_change_pct" in var_map:
        p_pct = float(var_map.get("price_change_pct", SimulationInputItem("", 0.0, "%")).assumed_value)
        v_pct = float(var_map.get("volume_change_pct", SimulationInputItem("", 0.0, "%")).assumed_value)
        sim_rev = base_rev * (1.0 + p_pct / 100.0) * (1.0 + v_pct / 100.0)
        rev_formula = f"baseline_revenue * (1 + price_delta {p_pct}%) * (1 + volume_delta {v_pct}%)"

    sim_rev = round(sim_rev, 4)
    rev_delta = round(sim_rev - base_rev, 4)
    rev_delta_pct = round((rev_delta / base_rev) * 100.0, 2) if base_rev > 0 else None

    # 2. Determine Simulated Operating Expense
    base_opex = baseline.operating_expense_billion
    sim_opex: float = base_opex
    opex_formula = "baseline_operating_expense"

    opex_pct_key = "operating_expense_change_pct" if "operating_expense_change_pct" in var_map else "expense_growth_pct"
    if "assumed_operating_expense_billion" in var_map:
        sim_opex = float(var_map["assumed_operating_expense_billion"].assumed_value)
        opex_formula = "assumed_operating_expense_billion"
    elif opex_pct_key in var_map:
        pct = float(var_map[opex_pct_key].assumed_value)
        sim_opex = base_opex * (1.0 + pct / 100.0)
        opex_formula = f"baseline_operating_expense * (1 + {pct}% / 100)"

    # Add optional investment / spending increment
    investment = 0.0
    if "investment_spending_billion" in var_map:
        investment = float(var_map["investment_spending_billion"].assumed_value)
        sim_opex += investment
        opex_formula += f" + investment_spending ({investment}B)"

    sim_opex = round(sim_opex, 4)
    opex_delta = round(sim_opex - base_opex, 4)
    opex_delta_pct = round((opex_delta / base_opex) * 100.0, 2) if base_opex > 0 else None

    # 3. Determine Simulated Operating Income
    base_op_inc = baseline.operating_income_billion
    sim_op_inc = round(sim_rev - sim_opex, 4)
    op_inc_formula = "simulated_revenue - simulated_operating_expense"
    op_inc_delta = round(sim_op_inc - base_op_inc, 4)
    op_inc_delta_pct = (
        round((op_inc_delta / abs(base_op_inc)) * 100.0, 2) if base_op_inc != 0 else None
    )

    # 4. Determine Simulated Operating Margin
    base_op_margin = baseline.operating_margin_pct
    sim_op_margin = (
        round((sim_op_inc / sim_rev) * 100.0, 4) if sim_rev > 0 else 0.0
    )
    op_margin_formula = "(simulated_operating_income / simulated_revenue) * 100"
    op_margin_delta = round(sim_op_margin - base_op_margin, 4)
    op_margin_delta_pct = (
        round((op_margin_delta / abs(base_op_margin)) * 100.0, 2) if base_op_margin != 0 else None
    )

    # 5. Determine Revenue Growth (Scenario vs Baseline)
    rev_growth_val = round(((sim_rev - base_rev) / base_rev) * 100.0, 2) if base_rev > 0 else 0.0
    rev_growth_formula = "((simulated_revenue - baseline_revenue) / baseline_revenue) * 100"

    # 6. Scenario Delta (Net Strategic Profit Shock)
    scenario_delta_val = op_inc_delta
    scenario_delta_formula = "simulated_operating_income - baseline_operating_income"

    results: List[CalculatedMetric] = [
        CalculatedMetric(
            metric_name="Revenue",
            baseline_value=base_rev,
            simulated_value=sim_rev,
            delta_value=rev_delta,
            delta_percent=rev_delta_pct,
            formula=rev_formula,
            unit="USD Billion",
            provenance="DERIVED_DATA",
        ),
        CalculatedMetric(
            metric_name="Operating Expense",
            baseline_value=base_opex,
            simulated_value=sim_opex,
            delta_value=opex_delta,
            delta_percent=opex_delta_pct,
            formula=opex_formula,
            unit="USD Billion",
            provenance="DERIVED_DATA",
        ),
        CalculatedMetric(
            metric_name="Operating Income",
            baseline_value=base_op_inc,
            simulated_value=sim_op_inc,
            delta_value=op_inc_delta,
            delta_percent=op_inc_delta_pct,
            formula=op_inc_formula,
            unit="USD Billion",
            provenance="DERIVED_DATA",
        ),
        CalculatedMetric(
            metric_name="Operating Margin",
            baseline_value=base_op_margin,
            simulated_value=sim_op_margin,
            delta_value=op_margin_delta,
            delta_percent=op_margin_delta_pct,
            formula=op_margin_formula,
            unit="Percentage (%)",
            provenance="DERIVED_DATA",
        ),
        CalculatedMetric(
            metric_name="Revenue Growth",
            baseline_value=0.0,
            simulated_value=rev_growth_val,
            delta_value=rev_growth_val,
            delta_percent=None,
            formula=rev_growth_formula,
            unit="Percentage (%)",
            provenance="DERIVED_DATA",
        ),
        CalculatedMetric(
            metric_name="Scenario Delta",
            baseline_value=0.0,
            simulated_value=scenario_delta_val,
            delta_value=scenario_delta_val,
            delta_percent=op_inc_delta_pct,
            formula=scenario_delta_formula,
            unit="USD Billion",
            provenance="DERIVED_DATA",
        ),
    ]

    return results
