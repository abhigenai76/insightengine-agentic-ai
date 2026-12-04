"""SQLAlchemy ORM models for InsightEngine.

Exports Tier A (domain), Tier B (infrastructure), and airline domain models.
"""

from app.models.domain import (
    CalendarEvent,
    Competitor,
    FinancialMetric,
    MarketDocument,
    Price,
    Product,
    Review,
    Sale,
    Store,
)
from app.models.infrastructure import (
    DocumentChunk,
    IngestionRun,
    ProvenanceRecord,
    Source,
    SourceDocument,
)
from app.models.decision import Decision, DecisionExecutionRecord
from app.models.recommendation import (
    Recommendation,
    RecommendationCriterionResult,
    RecommendationEvidence,
    RecommendationOption,
    RecommendationRisk,
)
from app.models.report import Report
from app.models.simulation import Simulation, SimulationInput, SimulationResult
from app.models.user import User, UserRole
from app.models.airline import (
    Airline,
    Airport,
    AirlineMarketMetric,
    AirlineOperationalMetric,
    AirlineCustomerMetric,
    AirlineFinancialMetric,
    DecisionSimulation,
    KnowledgeBaseExport,
)
from app.models.automotive import (
    AutomotiveModel,
    AutomotiveEpaConfiguration,
    AutomotiveSafetyRating,
    AutomotiveComplaint,
    AutomotiveRecall,
    AutomotiveSalesMetric,
    AutomotiveFinancialMetric,
)

__all__ = [
    # Infrastructure (Tier B)
    "Source",
    "SourceDocument",
    "DocumentChunk",
    "IngestionRun",
    "ProvenanceRecord",
    # Domain (Tier A - Retail)
    "Product",
    "Store",
    "Sale",
    "Price",
    "CalendarEvent",
    "Review",
    "FinancialMetric",
    "Competitor",
    "MarketDocument",
    # Auth & RBAC
    "User",
    "UserRole",
    # Decision Orchestration (Phase 3A)
    "Decision",
    "DecisionExecutionRecord",
    # Simulation Engine (Phase 4)
    "Simulation",
    "SimulationInput",
    "SimulationResult",
    # Recommendation Synthesis (Phase 5)
    "Recommendation",
    "RecommendationOption",
    "RecommendationCriterionResult",
    "RecommendationRisk",
    "RecommendationEvidence",
    # Executive Decision Reports (Phase 6)
    "Report",
    # Airline Domain (Phase 1 Step 2)
    "Airline",
    "Airport",
    "AirlineMarketMetric",
    "AirlineOperationalMetric",
    "AirlineCustomerMetric",
    "AirlineFinancialMetric",
    "DecisionSimulation",
    "KnowledgeBaseExport",
    # Automotive Domain (Phase 1 Step 2B)
    "AutomotiveModel",
    "AutomotiveEpaConfiguration",
    "AutomotiveSafetyRating",
    "AutomotiveComplaint",
    "AutomotiveRecall",
    "AutomotiveSalesMetric",
    "AutomotiveFinancialMetric",
]

