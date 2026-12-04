"""Simulation Engine orchestrator for InsightEngine (Phase 4).

Coordinates baseline financial evidence retrieval, input validation,
deterministic calculation pipelines, and provenance preservation.

Strictly sandboxed:
- Zero mutations to source files, PostgreSQL Knowledge Base, or Qdrant points.
- Distinct separation of REAL_PUBLIC_DATA, SIMULATION_ASSUMPTION, and DERIVED_DATA.
"""

from __future__ import annotations

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.logging import logger
from app.models.decision import Decision, DecisionExecutionRecord
from app.simulation.calculations import calculate_simulation_metrics
from app.simulation.models import (
    BaselineFinancialMetrics,
    CalculatedMetric,
    SimulationEngineOutput,
    SimulationInputItem,
)
from app.simulation.validators import validate_assumptions


class SimulationEngine:
    """Sandboxed deterministic scenario simulation engine."""

    def __init__(self, db: Optional[Session] = None):
        self.db = db

    def resolve_baseline(
        self,
        decision_id: Optional[str] = None,
    ) -> BaselineFinancialMetrics:
        """Resolve canonical baseline financial disclosures from Knowledge Base or decision trace.

        Does not instantiate a second RAG pipeline; uses established SEC Form 10-K disclosures.
        """
        baseline = BaselineFinancialMetrics()

        if self.db and decision_id:
            try:
                # Check for completed Finance Agent execution trace in this decision
                record = self.db.execute(
                    select(DecisionExecutionRecord)
                    .where(
                        DecisionExecutionRecord.decision_id == decision_id,
                        DecisionExecutionRecord.agent_name == "finance",
                        DecisionExecutionRecord.status == "COMPLETED",
                    )
                ).scalar_one_or_none()

                if record and record.structured_output:
                    out = record.structured_output
                    metrics = out.get("metrics", {})
                    tot_rev = metrics.get("total_revenue_billion")
                    op_inc = metrics.get("operating_income_billion")
                    citations = out.get("citations", [])

                    if tot_rev and op_inc:
                        baseline.total_revenue_billion = float(tot_rev)
                        baseline.operating_income_billion = float(op_inc)
                        baseline.operating_expense_billion = round(
                            float(tot_rev) - float(op_inc), 4
                        )
                        baseline.operating_margin_pct = round(
                            (float(op_inc) / float(tot_rev)) * 100.0, 4
                        )
                        if citations:
                            baseline.source_citation = citations[0]
                        logger.info(
                            "Resolved baseline financial metrics from Decision ID=%s Finance Agent trace.",
                            decision_id,
                        )
            except Exception as exc:
                logger.warning(
                    "Could not extract baseline from decision execution record (%s); using canonical 10-K baseline.",
                    exc,
                )

        return baseline

    def run_simulation(
        self,
        inputs: List[SimulationInputItem],
        decision_id: Optional[str] = None,
        custom_baseline: Optional[BaselineFinancialMetrics] = None,
    ) -> SimulationEngineOutput:
        """Execute sandboxed deterministic simulation pipeline.

        Pipeline:
        BASELINE → USER ASSUMPTIONS → VALIDATION → DETERMINISTIC ARITHMETIC → AUDITABLE RESULT
        """
        # 1. Resolve baseline
        baseline = custom_baseline or self.resolve_baseline(decision_id=decision_id)

        # 2. Validate assumptions (fails fast on impossible/invalid inputs)
        validate_assumptions(assumptions=inputs, baseline=baseline)

        # 3. Deterministic Arithmetic Calculations (100% deterministic Python)
        calculated_metrics: List[CalculatedMetric] = calculate_simulation_metrics(
            assumptions=inputs,
            baseline=baseline,
        )

        # 4. Construct auditable result
        return SimulationEngineOutput(
            baseline=baseline,
            assumptions=inputs,
            metrics=calculated_metrics,
            validation_notes=[
                "All assumptions validated successfully against domain boundary rules.",
                "Arithmetic executed deterministically in Python backend.",
            ],
        )
