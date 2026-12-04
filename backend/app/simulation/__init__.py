"""InsightEngine Sandboxed Decision Simulation Engine (Phase 4).

Provides deterministic what-if scenario simulations with immutable provenance
tracking and strict separation of observed baseline data from hypothetical assumptions.
"""

from app.simulation.calculations import calculate_simulation_metrics
from app.simulation.engine import SimulationEngine
from app.simulation.models import (
    BaselineFinancialMetrics,
    CalculatedMetric,
    SimulationEngineOutput,
    SimulationInputItem,
)
from app.simulation.validators import SimulationValidationError, validate_assumptions

__all__ = [
    "SimulationEngine",
    "BaselineFinancialMetrics",
    "SimulationInputItem",
    "CalculatedMetric",
    "SimulationEngineOutput",
    "SimulationValidationError",
    "validate_assumptions",
    "calculate_simulation_metrics",
]
