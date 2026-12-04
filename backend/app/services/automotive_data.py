"""Read-Only Automotive Structured Data Service.

Provides typed, verified data-access methods across the seven PostgreSQL automotive tables:
1. automotive_models
2. automotive_epa_configurations
3. automotive_safety_ratings
4. automotive_complaints
5. automotive_recalls
6. automotive_sales_metrics
7. automotive_financial_metrics

Guarantees:
- Read-only execution: no inserts, updates, deletes, or commits.
- Strict provenance and metadata preservation: source_id, document citations, units, scopes.
- Distinction between 'Not Rated', numerical scores, and missing/null values.
- Distinction between aggregate company disclosures and individual model deliveries.
- Grouped complaint and recall counts categorized by temporal bracket (CY2023_HISTORICAL vs RETROSPECTIVE_LIFECYCLE).
- Reuses existing SQLAlchemy session conventions without leaking connections.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date
from decimal import Decimal
from typing import Any, Dict, List, Optional, Union

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.db.session import _require_session_factory
from app.models.automotive import (
    AutomotiveComplaint,
    AutomotiveEpaConfiguration,
    AutomotiveFinancialMetric,
    AutomotiveModel,
    AutomotiveRecall,
    AutomotiveSafetyRating,
    AutomotiveSalesMetric,
)


@dataclass(frozen=True)
class ModelRecord:
    """Catalog record for a registered vehicle model."""

    model_id: str
    make: str
    model_name: str
    model_year: int
    segment: str
    is_focal_company: bool
    powertrain_type: str
    source_id: str
    provenance_class: str


@dataclass(frozen=True)
class EpaConfigurationRecord:
    """Certified EPA powertrain and efficiency configuration variant."""

    config_id: str
    model_id: str
    configuration_name: str
    drive_type: str
    battery_capacity_kwh: Optional[Decimal]
    epa_range_miles: Optional[int]
    city_mpge: Optional[int]
    highway_mpge: Optional[int]
    combined_mpge: Optional[int]
    kwh_per_100_miles: Optional[Decimal]
    annual_fuel_cost_usd: Optional[Decimal]
    source_id: str
    provenance_class: str


@dataclass(frozen=True)
class SafetyRatingRecord:
    """NHTSA NCAP crash test rating record for a test vehicle variant."""

    rating_id: str
    model_id: str
    nhtsa_vehicle_id: int
    variant_description: str
    overall_rating: Optional[str]
    overall_front_crash_rating: Optional[str]
    front_crash_driverside_rating: Optional[str]
    front_crash_passengerside_rating: Optional[str]
    overall_side_crash_rating: Optional[str]
    side_crash_driverside_rating: Optional[str]
    side_crash_passengerside_rating: Optional[str]
    rollover_rating: Optional[str]
    rollover_possibility: Optional[Decimal]
    query_snapshot_complaints_count: Optional[int]
    query_snapshot_recalls_count: Optional[int]
    source_id: str
    provenance_class: str


@dataclass(frozen=True)
class ComplaintSummary:
    """Aggregated complaint counts by model and temporal bracket."""

    model_id: str
    model_name: str
    make: str
    source_id: str
    total_complaints: int
    cy2023_historical: int
    retrospective_lifecycle: int
    crashes: int
    fires: int
    injuries: int
    deaths: int
    provenance_class: str


@dataclass(frozen=True)
class RecallSummary:
    """Aggregated recall campaign counts by model and temporal bracket."""

    model_id: str
    model_name: str
    make: str
    source_id: str
    total_recalls: int
    cy2023_historical: int
    retrospective_lifecycle: int
    park_it_count: int
    park_outside_count: int
    ota_count: int
    provenance_class: str


@dataclass(frozen=True)
class SalesMetricRecord:
    """Disclosed sales volume or customer delivery metric."""

    metric_id: str
    model_id: Optional[str]
    make: str
    reported_entity_label: str
    reporting_period: str
    period_start: date
    period_end: date
    disclosure_level: str
    measure_type: str
    geographic_scope: str
    units_count: int
    yoy_growth_pct: Optional[Decimal]
    source_id: str
    provenance_class: str


@dataclass(frozen=True)
class FinancialMetricRecord:
    """Audited company- or segment-level financial disclosure from Form 10-K."""

    metric_id: str
    company_name: str
    ticker: str
    fiscal_year: int
    reporting_period: str
    disclosure_scope: str
    revenue_million_usd: Decimal
    net_income_million_usd: Optional[Decimal]
    ebit_or_operating_income_million_usd: Optional[Decimal]
    ebit_margin_pct: Optional[Decimal]
    operating_cash_flow_million_usd: Optional[Decimal]
    capital_expenditures_million_usd: Optional[Decimal]
    cash_and_liquidity_million_usd: Optional[Decimal]
    rd_expense_million_usd: Optional[Decimal]
    wholesale_units_thousands: Optional[Decimal]
    regulatory_credits_revenue_million_usd: Optional[Decimal]
    source_id: str
    provenance_class: str


class AutomotiveDataService:
    """Read-only access service for the seven automotive structured tables."""

    def __init__(self, session: Optional[Session] = None):
        """Initialize service with an existing session or lazy session management."""
        self._external_session = session

    def _get_session(self) -> Session:
        if self._external_session is not None:
            return self._external_session
        factory = _require_session_factory()
        return factory()

    # ── A. Model Catalogue ──────────────────────────────────────────────────

    def list_models(
        self,
        make: Optional[str] = None,
        segment: Optional[str] = None,
        is_focal_company: Optional[bool] = None,
    ) -> List[ModelRecord]:
        """List registered vehicle models with catalog identity and metadata."""
        stmt = select(AutomotiveModel).order_by(AutomotiveModel.make, AutomotiveModel.model_name)
        if make is not None:
            stmt = stmt.where(AutomotiveModel.make == make)
        if segment is not None:
            stmt = stmt.where(AutomotiveModel.segment == segment)
        if is_focal_company is not None:
            stmt = stmt.where(AutomotiveModel.is_focal_company == is_focal_company)

        session = self._get_session()
        try:
            results = session.execute(stmt).scalars().all()
            return [
                ModelRecord(
                    model_id=m.model_id,
                    make=m.make,
                    model_name=m.model_name,
                    model_year=m.model_year,
                    segment=m.segment,
                    is_focal_company=m.is_focal_company,
                    powertrain_type=m.powertrain_type,
                    source_id=m.source_id,
                    provenance_class=m.provenance_class,
                )
                for m in results
            ]
        finally:
            if self._external_session is None:
                session.close()

    def get_model(self, model_id: str) -> Optional[ModelRecord]:
        """Retrieve a single vehicle model by model_id."""
        stmt = select(AutomotiveModel).where(AutomotiveModel.model_id == model_id)
        session = self._get_session()
        try:
            m = session.execute(stmt).scalar_one_or_none()
            if not m:
                return None
            return ModelRecord(
                model_id=m.model_id,
                make=m.make,
                model_name=m.model_name,
                model_year=m.model_year,
                segment=m.segment,
                is_focal_company=m.is_focal_company,
                powertrain_type=m.powertrain_type,
                source_id=m.source_id,
                provenance_class=m.provenance_class,
            )
        finally:
            if self._external_session is None:
                session.close()

    # ── B. EPA Configurations ───────────────────────────────────────────────

    def get_epa_configurations(
        self,
        model_id: Optional[str] = None,
        drive_type: Optional[str] = None,
        min_range_miles: Optional[int] = None,
    ) -> List[EpaConfigurationRecord]:
        """Retrieve certified EPA configuration variants with range and MPGe facts."""
        stmt = select(AutomotiveEpaConfiguration).order_by(
            AutomotiveEpaConfiguration.model_id,
            AutomotiveEpaConfiguration.epa_range_miles.desc().nullslast(),
        )
        if model_id is not None:
            stmt = stmt.where(AutomotiveEpaConfiguration.model_id == model_id)
        if drive_type is not None:
            stmt = stmt.where(AutomotiveEpaConfiguration.drive_type == drive_type)
        if min_range_miles is not None:
            stmt = stmt.where(AutomotiveEpaConfiguration.epa_range_miles >= min_range_miles)

        session = self._get_session()
        try:
            results = session.execute(stmt).scalars().all()
            return [
                EpaConfigurationRecord(
                    config_id=c.config_id,
                    model_id=c.model_id,
                    configuration_name=c.configuration_name,
                    drive_type=c.drive_type,
                    battery_capacity_kwh=c.battery_capacity_kwh,
                    epa_range_miles=c.epa_range_miles,
                    city_mpge=c.city_mpge,
                    highway_mpge=c.highway_mpge,
                    combined_mpge=c.combined_mpge,
                    kwh_per_100_miles=c.kwh_per_100_miles,
                    annual_fuel_cost_usd=c.annual_fuel_cost_usd,
                    source_id=c.source_id,
                    provenance_class=c.provenance_class,
                )
                for c in results
            ]
        finally:
            if self._external_session is None:
                session.close()

    # ── C. Safety Ratings ───────────────────────────────────────────────────

    def get_safety_ratings(
        self,
        model_id: Optional[str] = None,
    ) -> List[SafetyRatingRecord]:
        """Retrieve NHTSA NCAP test vehicle ratings preserving 'Not Rated' and nulls."""
        stmt = select(AutomotiveSafetyRating).order_by(
            AutomotiveSafetyRating.model_id, AutomotiveSafetyRating.nhtsa_vehicle_id
        )
        if model_id is not None:
            stmt = stmt.where(AutomotiveSafetyRating.model_id == model_id)

        session = self._get_session()
        try:
            results = session.execute(stmt).scalars().all()
            return [
                SafetyRatingRecord(
                    rating_id=r.rating_id,
                    model_id=r.model_id,
                    nhtsa_vehicle_id=r.nhtsa_vehicle_id,
                    variant_description=r.variant_description,
                    overall_rating=r.overall_rating,
                    overall_front_crash_rating=r.overall_front_crash_rating,
                    front_crash_driverside_rating=r.front_crash_driverside_rating,
                    front_crash_passengerside_rating=r.front_crash_passengerside_rating,
                    overall_side_crash_rating=r.overall_side_crash_rating,
                    side_crash_driverside_rating=r.side_crash_driverside_rating,
                    side_crash_passengerside_rating=r.side_crash_passengerside_rating,
                    rollover_rating=r.rollover_rating,
                    rollover_possibility=r.rollover_possibility,
                    query_snapshot_complaints_count=r.query_snapshot_complaints_count,
                    query_snapshot_recalls_count=r.query_snapshot_recalls_count,
                    source_id=r.source_id,
                    provenance_class=r.provenance_class,
                )
                for r in results
            ]
        finally:
            if self._external_session is None:
                session.close()

    # ── D. Complaint Summaries ──────────────────────────────────────────────

    def get_complaint_summaries(
        self,
        model_id: Optional[str] = None,
    ) -> List[ComplaintSummary]:
        """Aggregate complaint counts grouped by model and temporal bracket.
        
        Preserves source attribution and strictly distinguishes CY2023_HISTORICAL
        from RETROSPECTIVE_LIFECYCLE filing dates.
        """
        stmt = (
            select(
                AutomotiveModel.model_id,
                AutomotiveModel.model_name,
                AutomotiveModel.make,
                AutomotiveComplaint.source_id,
                func.count(AutomotiveComplaint.complaint_id).label("total_complaints"),
                func.sum(
                    case(
                        (AutomotiveComplaint.temporal_bracket == "CY2023_HISTORICAL", 1),
                        else_=0,
                    )
                ).label("cy2023_historical"),
                func.sum(
                    case(
                        (AutomotiveComplaint.temporal_bracket == "RETROSPECTIVE_LIFECYCLE", 1),
                        else_=0,
                    )
                ).label("retrospective_lifecycle"),
                func.sum(case((AutomotiveComplaint.crash.is_(True), 1), else_=0)).label("crashes"),
                func.sum(case((AutomotiveComplaint.fire.is_(True), 1), else_=0)).label("fires"),
                func.sum(AutomotiveComplaint.number_of_injuries).label("injuries"),
                func.sum(AutomotiveComplaint.number_of_deaths).label("deaths"),
            )
            .join(AutomotiveComplaint, AutomotiveModel.model_id == AutomotiveComplaint.model_id)
            .group_by(
                AutomotiveModel.model_id,
                AutomotiveModel.model_name,
                AutomotiveModel.make,
                AutomotiveComplaint.source_id,
            )
            .order_by(AutomotiveModel.make, AutomotiveModel.model_name)
        )

        if model_id is not None:
            stmt = stmt.where(AutomotiveModel.model_id == model_id)

        session = self._get_session()
        try:
            results = session.execute(stmt).all()
            return [
                ComplaintSummary(
                    model_id=r.model_id,
                    model_name=r.model_name,
                    make=r.make,
                    source_id=r.source_id,
                    total_complaints=int(r.total_complaints or 0),
                    cy2023_historical=int(r.cy2023_historical or 0),
                    retrospective_lifecycle=int(r.retrospective_lifecycle or 0),
                    crashes=int(r.crashes or 0),
                    fires=int(r.fires or 0),
                    injuries=int(r.injuries or 0),
                    deaths=int(r.deaths or 0),
                    provenance_class="REAL_PUBLIC_DATA",
                )
                for r in results
            ]
        finally:
            if self._external_session is None:
                session.close()

    # ── E. Recall Summaries ─────────────────────────────────────────────────

    def get_recall_summaries(
        self,
        model_id: Optional[str] = None,
    ) -> List[RecallSummary]:
        """Aggregate safety recall counts grouped by model and temporal bracket."""
        stmt = (
            select(
                AutomotiveModel.model_id,
                AutomotiveModel.model_name,
                AutomotiveModel.make,
                AutomotiveRecall.source_id,
                func.count(AutomotiveRecall.recall_id).label("total_recalls"),
                func.sum(
                    case(
                        (AutomotiveRecall.temporal_bracket == "CY2023_HISTORICAL", 1),
                        else_=0,
                    )
                ).label("cy2023_historical"),
                func.sum(
                    case(
                        (AutomotiveRecall.temporal_bracket == "RETROSPECTIVE_LIFECYCLE", 1),
                        else_=0,
                    )
                ).label("retrospective_lifecycle"),
                func.sum(case((AutomotiveRecall.park_it.is_(True), 1), else_=0)).label("park_it_count"),
                func.sum(case((AutomotiveRecall.park_outside.is_(True), 1), else_=0)).label("park_outside_count"),
                func.sum(case((AutomotiveRecall.over_the_air_update.is_(True), 1), else_=0)).label("ota_count"),
            )
            .join(AutomotiveRecall, AutomotiveModel.model_id == AutomotiveRecall.model_id)
            .group_by(
                AutomotiveModel.model_id,
                AutomotiveModel.model_name,
                AutomotiveModel.make,
                AutomotiveRecall.source_id,
            )
            .order_by(AutomotiveModel.make, AutomotiveModel.model_name)
        )

        if model_id is not None:
            stmt = stmt.where(AutomotiveModel.model_id == model_id)

        session = self._get_session()
        try:
            results = session.execute(stmt).all()
            return [
                RecallSummary(
                    model_id=r.model_id,
                    model_name=r.model_name,
                    make=r.make,
                    source_id=r.source_id,
                    total_recalls=int(r.total_recalls or 0),
                    cy2023_historical=int(r.cy2023_historical or 0),
                    retrospective_lifecycle=int(r.retrospective_lifecycle or 0),
                    park_it_count=int(r.park_it_count or 0),
                    park_outside_count=int(r.park_outside_count or 0),
                    ota_count=int(r.ota_count or 0),
                    provenance_class="REAL_PUBLIC_DATA",
                )
                for r in results
            ]
        finally:
            if self._external_session is None:
                session.close()

    # ── F. Sales Metrics ────────────────────────────────────────────────────

    def get_sales_metrics(
        self,
        model_id: Optional[str] = None,
        make: Optional[str] = None,
        reporting_period: Optional[str] = None,
        disclosure_level: Optional[str] = None,
        geographic_scope: Optional[str] = None,
    ) -> List[SalesMetricRecord]:
        """Retrieve verified sales, delivery, and production volumes.
        
        Strictly preserves disclosure level (INDIVIDUAL_MODEL vs COMBINED_MODEL_GROUP vs COMPANY_PORTFOLIO_TOTAL)
        and geographic scope (US_DOMESTIC vs GLOBAL_WORLDWIDE).
        """
        stmt = select(AutomotiveSalesMetric).order_by(
            AutomotiveSalesMetric.reporting_period,
            AutomotiveSalesMetric.make,
            AutomotiveSalesMetric.units_count.desc(),
        )
        if model_id is not None:
            stmt = stmt.where(AutomotiveSalesMetric.model_id == model_id)
        if make is not None:
            stmt = stmt.where(AutomotiveSalesMetric.make == make)
        if reporting_period is not None:
            stmt = stmt.where(AutomotiveSalesMetric.reporting_period == reporting_period)
        if disclosure_level is not None:
            stmt = stmt.where(AutomotiveSalesMetric.disclosure_level == disclosure_level)
        if geographic_scope is not None:
            stmt = stmt.where(AutomotiveSalesMetric.geographic_scope == geographic_scope)

        session = self._get_session()
        try:
            results = session.execute(stmt).scalars().all()
            return [
                SalesMetricRecord(
                    metric_id=s.metric_id,
                    model_id=s.model_id,
                    make=s.make,
                    reported_entity_label=s.reported_entity_label,
                    reporting_period=s.reporting_period,
                    period_start=s.period_start,
                    period_end=s.period_end,
                    disclosure_level=s.disclosure_level,
                    measure_type=s.measure_type,
                    geographic_scope=s.geographic_scope,
                    units_count=s.units_count,
                    yoy_growth_pct=s.yoy_growth_pct,
                    source_id=s.source_id,
                    provenance_class=s.provenance_class,
                )
                for s in results
            ]
        finally:
            if self._external_session is None:
                session.close()

    # ── G. Financial Metrics ────────────────────────────────────────────────

    def get_financial_metrics(
        self,
        ticker: Optional[str] = None,
        fiscal_year: Optional[int] = None,
        disclosure_scope: Optional[str] = None,
    ) -> List[FinancialMetricRecord]:
        """Retrieve audited SEC Form 10-K financial disclosures.
        
        Preserves segment-level facts (Ford Model e, Blue, Pro) without conflating
        them with consolidated-company numbers or individual vehicle models.
        """
        stmt = select(AutomotiveFinancialMetric).order_by(
            AutomotiveFinancialMetric.ticker,
            AutomotiveFinancialMetric.disclosure_scope,
        )
        if ticker is not None:
            stmt = stmt.where(AutomotiveFinancialMetric.ticker == ticker)
        if fiscal_year is not None:
            stmt = stmt.where(AutomotiveFinancialMetric.fiscal_year == fiscal_year)
        if disclosure_scope is not None:
            stmt = stmt.where(AutomotiveFinancialMetric.disclosure_scope == disclosure_scope)

        session = self._get_session()
        try:
            results = session.execute(stmt).scalars().all()
            return [
                FinancialMetricRecord(
                    metric_id=f.metric_id,
                    company_name=f.company_name,
                    ticker=f.ticker,
                    fiscal_year=f.fiscal_year,
                    reporting_period=f.reporting_period,
                    disclosure_scope=f.disclosure_scope,
                    revenue_million_usd=f.revenue_million_usd,
                    net_income_million_usd=f.net_income_million_usd,
                    ebit_or_operating_income_million_usd=f.ebit_or_operating_income_million_usd,
                    ebit_margin_pct=f.ebit_margin_pct,
                    operating_cash_flow_million_usd=f.operating_cash_flow_million_usd,
                    capital_expenditures_million_usd=f.capital_expenditures_million_usd,
                    cash_and_liquidity_million_usd=f.cash_and_liquidity_million_usd,
                    rd_expense_million_usd=f.rd_expense_million_usd,
                    wholesale_units_thousands=f.wholesale_units_thousands,
                    regulatory_credits_revenue_million_usd=f.regulatory_credits_revenue_million_usd,
                    source_id=f.source_id,
                    provenance_class=f.provenance_class,
                )
                for f in results
            ]
        finally:
            if self._external_session is None:
                session.close()

    # ── H. Agent Fact Summary Helper ────────────────────────────────────────

    def get_focal_model_dossier(self, model_id: str) -> Dict[str, Any]:
        """Produce a complete read-only structured fact summary for an individual vehicle model.
        
        Designed for downstream specialist agent synthesis (Market, Customer, Finance).
        """
        model = self.get_model(model_id)
        if not model:
            return {}

        epa_cfgs = self.get_epa_configurations(model_id=model_id)
        safety = self.get_safety_ratings(model_id=model_id)
        complaints = self.get_complaint_summaries(model_id=model_id)
        recalls = self.get_recall_summaries(model_id=model_id)
        sales = self.get_sales_metrics(model_id=model_id)

        return {
            "model": asdict(model),
            "epa_configurations": [asdict(c) for c in epa_cfgs],
            "safety_ratings": [asdict(s) for s in safety],
            "complaint_summary": asdict(complaints[0]) if complaints else None,
            "recall_summary": asdict(recalls[0]) if recalls else None,
            "sales_metrics": [asdict(sm) for sm in sales],
        }
