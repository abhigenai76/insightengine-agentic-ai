"""Automotive BEV domain ORM models for InsightEngine Phase 1 Step 2B.

Normalized structured tables corresponding to approved design v1.1.2:
- automotive_models: Stable identities at vehicle-model / model-year level
- automotive_epa_configurations: EPA-certified powertrain, battery, range, efficiency variants
- automotive_safety_ratings: NHTSA NCAP 5-Star crash safety test ratings by test variant
- automotive_complaints: Event-level consumer safety complaints filed with NHTSA ODI
- automotive_recalls: Event-level official safety recall campaigns reported to NHTSA
- automotive_sales_metrics: Disclosed sales, customer deliveries, and production metrics
- automotive_financial_metrics: Audited company-level and segment-level financial disclosures

All models inherit from Base (app.db.base.Base).
"""

from __future__ import annotations

import datetime
from datetime import timezone
from decimal import Decimal
from typing import List, Optional

import sqlalchemy as sa
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def _utc_now() -> datetime.datetime:
    return datetime.datetime.now(timezone.utc)


class AutomotiveModel(Base):
    """Stable vehicle model registry at model-year level."""

    __tablename__ = "automotive_models"

    model_id: Mapped[str] = mapped_column(String(60), primary_key=True)
    source_id: Mapped[str] = mapped_column(
        String(100), ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False
    )
    make: Mapped[str] = mapped_column(String(50), nullable=False)
    model_name: Mapped[str] = mapped_column(String(80), nullable=False)
    model_year: Mapped[int] = mapped_column(Integer, nullable=False)
    segment: Mapped[str] = mapped_column(String(50), nullable=False)
    is_focal_company: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=sa.text("false"), nullable=False
    )
    powertrain_type: Mapped[str] = mapped_column(
        String(20), default="BEV", server_default="BEV", nullable=False
    )
    provenance_class: Mapped[str] = mapped_column(
        String(50), default="REAL_PUBLIC_DATA", server_default="REAL_PUBLIC_DATA", nullable=False
    )
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, server_default=sa.func.now(), nullable=False
    )

    epa_configurations: Mapped[List[AutomotiveEpaConfiguration]] = relationship(
        "AutomotiveEpaConfiguration", back_populates="model"
    )
    safety_ratings: Mapped[List[AutomotiveSafetyRating]] = relationship(
        "AutomotiveSafetyRating", back_populates="model"
    )
    complaints: Mapped[List[AutomotiveComplaint]] = relationship(
        "AutomotiveComplaint", back_populates="model"
    )
    recalls: Mapped[List[AutomotiveRecall]] = relationship(
        "AutomotiveRecall", back_populates="model"
    )
    sales_metrics: Mapped[List[AutomotiveSalesMetric]] = relationship(
        "AutomotiveSalesMetric", back_populates="model"
    )

    __table_args__ = (
        CheckConstraint(
            "segment IN ('ELECTRIC_SUV', 'ELECTRIC_PICKUP', 'ELECTRIC_COMMERCIAL_VAN')",
            name="chk_auto_models_segment",
        ),
        Index("ix_auto_models_make_year", "make", "model_year"),
        Index("ix_auto_models_segment", "segment"),
        Index("ix_auto_models_focal", "is_focal_company", "segment"),
        Index("ix_auto_models_source_id", "source_id"),
    )


class AutomotiveEpaConfiguration(Base):
    """EPA-certified powertrain, battery capacity, range, and efficiency variants."""

    __tablename__ = "automotive_epa_configurations"

    config_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    model_id: Mapped[str] = mapped_column(
        String(60), ForeignKey("automotive_models.model_id", ondelete="RESTRICT"), nullable=False
    )
    source_id: Mapped[str] = mapped_column(
        String(100), ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False
    )
    configuration_name: Mapped[str] = mapped_column(String(120), nullable=False)
    drive_type: Mapped[str] = mapped_column(String(20), nullable=False)
    battery_capacity_kwh: Mapped[Optional[Decimal]] = mapped_column(Numeric(6, 1), nullable=True)
    epa_range_miles: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    city_mpge: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    highway_mpge: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    combined_mpge: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    kwh_per_100_miles: Mapped[Optional[Decimal]] = mapped_column(Numeric(6, 2), nullable=True)
    annual_fuel_cost_usd: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    provenance_class: Mapped[str] = mapped_column(
        String(50), default="REAL_PUBLIC_DATA", server_default="REAL_PUBLIC_DATA", nullable=False
    )
    ingested_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, server_default=sa.func.now(), nullable=False
    )

    model: Mapped[AutomotiveModel] = relationship("AutomotiveModel", back_populates="epa_configurations")

    __table_args__ = (
        CheckConstraint(
            "drive_type IN ('RWD', 'AWD', '4WD', 'FWD')",
            name="chk_auto_epa_drive",
        ),
        Index("ix_auto_epa_cfg_model_id", "model_id"),
        Index("ix_auto_epa_cfg_range", "epa_range_miles"),
        Index("ix_auto_epa_cfg_source_id", "source_id"),
    )


class AutomotiveSafetyRating(Base):
    """NHTSA 5-Star crash safety test ratings by physical test vehicle variant."""

    __tablename__ = "automotive_safety_ratings"

    rating_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    model_id: Mapped[str] = mapped_column(
        String(60), ForeignKey("automotive_models.model_id", ondelete="RESTRICT"), nullable=False
    )
    source_id: Mapped[str] = mapped_column(
        String(100), ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False
    )
    nhtsa_vehicle_id: Mapped[int] = mapped_column(Integer, nullable=False)
    variant_description: Mapped[str] = mapped_column(String(150), nullable=False)
    overall_rating: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    overall_front_crash_rating: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    front_crash_driverside_rating: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    front_crash_passengerside_rating: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    overall_side_crash_rating: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    side_crash_driverside_rating: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    side_crash_passengerside_rating: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    rollover_rating: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    rollover_possibility: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 4), nullable=True)
    electronic_stability_control: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    forward_collision_warning: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    lane_departure_warning: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    query_snapshot_complaints_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    query_snapshot_recalls_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    provenance_class: Mapped[str] = mapped_column(
        String(50), default="REAL_PUBLIC_DATA", server_default="REAL_PUBLIC_DATA", nullable=False
    )
    ingested_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, server_default=sa.func.now(), nullable=False
    )

    model: Mapped[AutomotiveModel] = relationship("AutomotiveModel", back_populates="safety_ratings")

    __table_args__ = (
        Index("ix_auto_safety_model_id", "model_id"),
        Index("ix_auto_safety_nhtsa_id", "nhtsa_vehicle_id"),
        Index("ix_auto_safety_source_id", "source_id"),
    )


class AutomotiveComplaint(Base):
    """Event-level consumer safety complaints filed with NHTSA ODI."""

    __tablename__ = "automotive_complaints"

    complaint_id: Mapped[str] = mapped_column(String(60), primary_key=True)
    odi_number: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    model_id: Mapped[str] = mapped_column(
        String(60), ForeignKey("automotive_models.model_id", ondelete="RESTRICT"), nullable=False
    )
    source_id: Mapped[str] = mapped_column(
        String(100), ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False
    )
    filing_date: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    incident_date: Mapped[Optional[datetime.date]] = mapped_column(Date, nullable=True)
    is_cy2023_event: Mapped[bool] = mapped_column(Boolean, nullable=False)
    temporal_bracket: Mapped[str] = mapped_column(String(40), nullable=False)
    components: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    crash: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=sa.text("false"), nullable=False
    )
    fire: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=sa.text("false"), nullable=False
    )
    number_of_injuries: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )
    number_of_deaths: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )
    vin_prefix: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    provenance_class: Mapped[str] = mapped_column(
        String(50), default="REAL_PUBLIC_DATA", server_default="REAL_PUBLIC_DATA", nullable=False
    )
    ingested_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, server_default=sa.func.now(), nullable=False
    )

    model: Mapped[AutomotiveModel] = relationship("AutomotiveModel", back_populates="complaints")

    __table_args__ = (
        CheckConstraint(
            "temporal_bracket IN ('CY2023_HISTORICAL', 'RETROSPECTIVE_LIFECYCLE')",
            name="chk_auto_complaints_temporal_bracket",
        ),
        CheckConstraint(
            "((filing_date <= '2023-12-31' AND is_cy2023_event = true AND temporal_bracket = 'CY2023_HISTORICAL') "
            "OR (filing_date > '2023-12-31' AND is_cy2023_event = false AND temporal_bracket = 'RETROSPECTIVE_LIFECYCLE'))",
            name="chk_auto_complaints_temporal_integrity",
        ),
        Index("ix_auto_complaints_model_date", "model_id", "filing_date"),
        Index("ix_auto_complaints_temporal", "is_cy2023_event", "model_id"),
        Index("ix_auto_complaints_bracket", "temporal_bracket", "model_id"),
        Index("ix_auto_complaints_source_id", "source_id"),
    )


class AutomotiveRecall(Base):
    """Event-level official safety recall campaigns reported to NHTSA."""

    __tablename__ = "automotive_recalls"

    recall_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    nhtsa_campaign_number: Mapped[str] = mapped_column(String(20), nullable=False)
    model_id: Mapped[str] = mapped_column(
        String(60), ForeignKey("automotive_models.model_id", ondelete="RESTRICT"), nullable=False
    )
    source_id: Mapped[str] = mapped_column(
        String(100), ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False
    )
    report_received_date: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    is_cy2023_event: Mapped[bool] = mapped_column(Boolean, nullable=False)
    temporal_bracket: Mapped[str] = mapped_column(String(40), nullable=False)
    component: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    consequence: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    remedy: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    park_it: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=sa.text("false"), nullable=False
    )
    park_outside: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=sa.text("false"), nullable=False
    )
    over_the_air_update: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=sa.text("false"), nullable=False
    )
    provenance_class: Mapped[str] = mapped_column(
        String(50), default="REAL_PUBLIC_DATA", server_default="REAL_PUBLIC_DATA", nullable=False
    )
    ingested_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, server_default=sa.func.now(), nullable=False
    )

    model: Mapped[AutomotiveModel] = relationship("AutomotiveModel", back_populates="recalls")

    __table_args__ = (
        CheckConstraint(
            "temporal_bracket IN ('CY2023_HISTORICAL', 'RETROSPECTIVE_LIFECYCLE')",
            name="chk_auto_recalls_temporal_bracket",
        ),
        CheckConstraint(
            "((report_received_date <= '2023-12-31' AND is_cy2023_event = true AND temporal_bracket = 'CY2023_HISTORICAL') "
            "OR (report_received_date > '2023-12-31' AND is_cy2023_event = false AND temporal_bracket = 'RETROSPECTIVE_LIFECYCLE'))",
            name="chk_auto_recalls_temporal_integrity",
        ),
        Index("ix_auto_recalls_model_date", "model_id", "report_received_date"),
        Index("ix_auto_recalls_campaign", "nhtsa_campaign_number"),
        Index("ix_auto_recalls_temporal", "is_cy2023_event", "model_id"),
        Index("ix_auto_recalls_source_id", "source_id"),
    )


class AutomotiveSalesMetric(Base):
    """Disclosed sales, delivery, and production volumes."""

    __tablename__ = "automotive_sales_metrics"

    metric_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    model_id: Mapped[Optional[str]] = mapped_column(
        String(60), ForeignKey("automotive_models.model_id", ondelete="RESTRICT"), nullable=True
    )
    source_id: Mapped[str] = mapped_column(
        String(100), ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False
    )
    make: Mapped[str] = mapped_column(String(50), nullable=False)
    reported_entity_label: Mapped[str] = mapped_column(String(100), nullable=False)
    reporting_period: Mapped[str] = mapped_column(String(20), nullable=False)
    period_start: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    period_end: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    disclosure_level: Mapped[str] = mapped_column(String(40), nullable=False)
    measure_type: Mapped[str] = mapped_column(String(40), nullable=False)
    geographic_scope: Mapped[str] = mapped_column(String(30), nullable=False)
    units_count: Mapped[int] = mapped_column(Integer, nullable=False)
    yoy_growth_pct: Mapped[Optional[Decimal]] = mapped_column(Numeric(6, 2), nullable=True)
    provenance_class: Mapped[str] = mapped_column(
        String(50), default="REAL_PUBLIC_DATA", server_default="REAL_PUBLIC_DATA", nullable=False
    )
    ingested_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, server_default=sa.func.now(), nullable=False
    )

    model: Mapped[Optional[AutomotiveModel]] = relationship("AutomotiveModel", back_populates="sales_metrics")

    __table_args__ = (
        CheckConstraint(
            "disclosure_level IN ('INDIVIDUAL_MODEL', 'COMBINED_MODEL_GROUP', 'COMPANY_PORTFOLIO_TOTAL')",
            name="chk_auto_sales_disclosure_level",
        ),
        CheckConstraint(
            "measure_type IN ('RETAIL_COMMERCIAL_SALES', 'CUSTOMER_DELIVERIES', 'VEHICLE_PRODUCTION')",
            name="chk_auto_sales_measure_type",
        ),
        CheckConstraint(
            "geographic_scope IN ('US_DOMESTIC', 'GLOBAL_WORLDWIDE')",
            name="chk_auto_sales_geo_scope",
        ),
        CheckConstraint(
            "((disclosure_level = 'INDIVIDUAL_MODEL' AND model_id IS NOT NULL) "
            "OR (disclosure_level IN ('COMBINED_MODEL_GROUP', 'COMPANY_PORTFOLIO_TOTAL') AND model_id IS NULL))",
            name="chk_auto_sales_model_id_alignment",
        ),
        Index("ix_auto_sales_period_level", "reporting_period", "disclosure_level"),
        Index("ix_auto_sales_model_period", "model_id", "reporting_period"),
        Index("ix_auto_sales_source_id", "source_id"),
    )


class AutomotiveFinancialMetric(Base):
    """Audited company-level and segment-level financial facts from SEC Form 10-K filings."""

    __tablename__ = "automotive_financial_metrics"

    metric_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    source_id: Mapped[str] = mapped_column(
        String(100), ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False
    )
    company_name: Mapped[str] = mapped_column(String(80), nullable=False)
    ticker: Mapped[str] = mapped_column(String(10), nullable=False)
    fiscal_year: Mapped[int] = mapped_column(Integer, nullable=False)
    reporting_period: Mapped[str] = mapped_column(String(20), nullable=False)
    disclosure_scope: Mapped[str] = mapped_column(String(60), nullable=False)
    revenue_million_usd: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    net_income_million_usd: Mapped[Optional[Decimal]] = mapped_column(Numeric(15, 2), nullable=True)
    ebit_or_operating_income_million_usd: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(15, 2), nullable=True
    )
    ebit_margin_pct: Mapped[Optional[Decimal]] = mapped_column(Numeric(6, 2), nullable=True)
    operating_cash_flow_million_usd: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(15, 2), nullable=True
    )
    capital_expenditures_million_usd: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(15, 2), nullable=True
    )
    cash_and_liquidity_million_usd: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(15, 2), nullable=True
    )
    rd_expense_million_usd: Mapped[Optional[Decimal]] = mapped_column(Numeric(15, 2), nullable=True)
    wholesale_units_thousands: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 1), nullable=True)
    regulatory_credits_revenue_million_usd: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(15, 2), nullable=True
    )
    provenance_class: Mapped[str] = mapped_column(
        String(50), default="REAL_PUBLIC_DATA", server_default="REAL_PUBLIC_DATA", nullable=False
    )
    ingested_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, server_default=sa.func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "disclosure_scope IN ('CONSOLIDATED_COMPANY', 'SEGMENT_FORD_MODEL_E', 'SEGMENT_FORD_BLUE', 'SEGMENT_FORD_PRO')",
            name="chk_auto_fin_disclosure_scope",
        ),
        CheckConstraint(
            "(regulatory_credits_revenue_million_usd IS NULL OR disclosure_scope = 'CONSOLIDATED_COMPANY')",
            name="chk_auto_fin_regulatory_credits_scope",
        ),
        Index("ix_auto_fin_ticker_year_scope", "ticker", "fiscal_year", "disclosure_scope"),
        Index("ix_auto_fin_source_id", "source_id"),
    )
