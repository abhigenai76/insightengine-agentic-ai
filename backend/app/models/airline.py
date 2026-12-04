"""Airline domain ORM models for InsightEngine Phase 1 Step 2.

Normalized structured tables:
- airlines: Carrier profiles (DAL, UAL, AAL)
- airports: Hub and station profiles (ATL, ORD, DFW, etc.)
- airline_market_metrics: Capacity and traffic metrics (BTS T-100, SEC Form 10-K)
- airline_operational_metrics: Reliability, A14 on-time, cancellations (DOT ATCR)
- airline_customer_metrics: Consumer submissions by category (DOT ATCR Submissions)
- airline_financial_metrics: Standardized carrier financial performance (SEC 10-K, BTS Form 41)
- decision_simulations: Deterministic scenario engine simulation records
- knowledge_base_exports: Auditable CSV manifest export ledger

All models inherit from Base (app.db.base.Base).
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Airline(Base):
    """Commercial air carrier profile."""

    __tablename__ = "airlines"

    airline_id: Mapped[str] = mapped_column(String(10), primary_key=True)
    source_id: Mapped[str] = mapped_column(
        String(100), ForeignKey("sources.source_id", ondelete="CASCADE"), nullable=False
    )
    airline_name: Mapped[str] = mapped_column(String(100), nullable=False)
    callsign: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    headquarters_city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    hub_airports: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON-encoded list of hubs
    provenance_class: Mapped[str] = mapped_column(
        String(50), nullable=False, default="REAL_PUBLIC_DATA"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )

    market_metrics: Mapped[List[AirlineMarketMetric]] = relationship(
        "AirlineMarketMetric", back_populates="airline", cascade="all, delete-orphan"
    )
    operational_metrics: Mapped[List[AirlineOperationalMetric]] = relationship(
        "AirlineOperationalMetric", back_populates="airline", cascade="all, delete-orphan"
    )
    customer_metrics: Mapped[List[AirlineCustomerMetric]] = relationship(
        "AirlineCustomerMetric", back_populates="airline", cascade="all, delete-orphan"
    )
    financial_metrics: Mapped[List[AirlineFinancialMetric]] = relationship(
        "AirlineFinancialMetric", back_populates="airline", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_airlines_source_id", "source_id"),
        Index("ix_airlines_airline_name", "airline_name"),
    )


class Airport(Base):
    """Primary hub and station airport profiles."""

    __tablename__ = "airports"

    airport_code: Mapped[str] = mapped_column(String(10), primary_key=True)
    airport_name: Mapped[str] = mapped_column(String(200), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    state: Mapped[str] = mapped_column(String(10), nullable=False)
    provenance_class: Mapped[str] = mapped_column(
        String(50), nullable=False, default="REAL_PUBLIC_DATA"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )

    __table_args__ = (
        Index("ix_airports_city_state", "city", "state"),
    )


class AirlineMarketMetric(Base):
    """Capacity and traffic demand statistics (BTS T-100, SEC 10-K reported facts)."""

    __tablename__ = "airline_market_metrics"

    metric_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    airline_id: Mapped[str] = mapped_column(
        String(10), ForeignKey("airlines.airline_id", ondelete="CASCADE"), nullable=False
    )
    source_id: Mapped[str] = mapped_column(
        String(100), ForeignKey("sources.source_id", ondelete="CASCADE"), nullable=False
    )
    reporting_period: Mapped[str] = mapped_column(String(20), nullable=False)
    available_seat_miles: Mapped[Decimal] = mapped_column(Numeric(20, 2), nullable=False)
    revenue_passenger_miles: Mapped[Decimal] = mapped_column(Numeric(20, 2), nullable=False)
    passenger_enplanements: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    departures_performed: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    average_stage_length_miles: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    provenance_class: Mapped[str] = mapped_column(
        String(50), nullable=False, default="REAL_PUBLIC_DATA"
    )
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )

    airline: Mapped[Airline] = relationship("Airline", back_populates="market_metrics")

    __table_args__ = (
        Index("ix_airline_market_metrics_airline_period", "airline_id", "reporting_period"),
        Index("ix_airline_market_metrics_source_id", "source_id"),
    )


class AirlineOperationalMetric(Base):
    """Flight schedule reliability and completion metrics (DOT ATCR reported facts)."""

    __tablename__ = "airline_operational_metrics"

    metric_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    airline_id: Mapped[str] = mapped_column(
        String(10), ForeignKey("airlines.airline_id", ondelete="CASCADE"), nullable=False
    )
    source_id: Mapped[str] = mapped_column(
        String(100), ForeignKey("sources.source_id", ondelete="CASCADE"), nullable=False
    )
    reporting_period: Mapped[str] = mapped_column(String(20), nullable=False)
    flights_scheduled: Mapped[int] = mapped_column(Integer, nullable=False)
    flights_cancelled: Mapped[int] = mapped_column(Integer, nullable=False)
    cancellation_rate_pct: Mapped[Decimal] = mapped_column(Numeric(6, 3), nullable=False)
    on_time_arrival_pct: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    mishandled_baggage_rate_per_1k: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(6, 3), nullable=True
    )
    involuntary_denied_boarding_per_10k: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(6, 3), nullable=True
    )
    provenance_class: Mapped[str] = mapped_column(
        String(50), nullable=False, default="REAL_PUBLIC_DATA"
    )
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )

    airline: Mapped[Airline] = relationship("Airline", back_populates="operational_metrics")

    __table_args__ = (
        Index("ix_airline_operational_metrics_airline_period", "airline_id", "reporting_period"),
        Index("ix_airline_operational_metrics_source_id", "source_id"),
    )


class AirlineCustomerMetric(Base):
    """Consumer submissions and complaint taxonomy (DOT ATCR Submissions reported facts)."""

    __tablename__ = "airline_customer_metrics"

    metric_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    airline_id: Mapped[str] = mapped_column(
        String(10), ForeignKey("airlines.airline_id", ondelete="CASCADE"), nullable=False
    )
    source_id: Mapped[str] = mapped_column(
        String(100), ForeignKey("sources.source_id", ondelete="CASCADE"), nullable=False
    )
    reporting_period: Mapped[str] = mapped_column(String(20), nullable=False)
    total_complaints: Mapped[int] = mapped_column(Integer, nullable=False)
    flight_problems_complaints: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    refund_complaints: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    baggage_complaints: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    customer_service_complaints: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    fares_ticketing_complaints: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    disability_complaints: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    reporting_notes: Mapped[str] = mapped_column(Text, nullable=False)
    provenance_class: Mapped[str] = mapped_column(
        String(50), nullable=False, default="REAL_PUBLIC_DATA"
    )
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )

    airline: Mapped[Airline] = relationship("Airline", back_populates="customer_metrics")

    __table_args__ = (
        Index("ix_airline_customer_metrics_airline_period", "airline_id", "reporting_period"),
        Index("ix_airline_customer_metrics_source_id", "source_id"),
    )


class AirlineFinancialMetric(Base):
    """Standardized carrier financial performance (SEC 10-K, BTS Form 41 reported facts)."""

    __tablename__ = "airline_financial_metrics"

    metric_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    airline_id: Mapped[str] = mapped_column(
        String(10), ForeignKey("airlines.airline_id", ondelete="CASCADE"), nullable=False
    )
    source_id: Mapped[str] = mapped_column(
        String(100), ForeignKey("sources.source_id", ondelete="CASCADE"), nullable=False
    )
    fiscal_year: Mapped[int] = mapped_column(Integer, nullable=False)
    operating_revenue_million: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    passenger_revenue_million: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    other_revenue_million: Mapped[Optional[Decimal]] = mapped_column(Numeric(15, 2), nullable=True)
    operating_expense_million: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    fuel_expense_million: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    salaries_benefits_million: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    operating_income_million: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    net_income_million: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    available_seat_miles_million: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(20, 2), nullable=True
    )
    provenance_class: Mapped[str] = mapped_column(
        String(50), nullable=False, default="REAL_PUBLIC_DATA"
    )
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )

    airline: Mapped[Airline] = relationship("Airline", back_populates="financial_metrics")

    __table_args__ = (
        Index("ix_airline_financial_metrics_airline_year", "airline_id", "fiscal_year"),
        Index("ix_airline_financial_metrics_source_id", "source_id"),
    )


class DecisionSimulation(Base):
    """Deterministic scenario simulation ledger."""

    __tablename__ = "decision_simulations"

    simulation_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    decision_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("decisions.id", ondelete="CASCADE"), nullable=False
    )
    option_id: Mapped[str] = mapped_column(String(100), nullable=False)
    scenario_name: Mapped[str] = mapped_column(String(120), nullable=False)
    input_parameters: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    simulated_metrics: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    delta_metrics: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    provenance_classification: Mapped[str] = mapped_column(
        String(50), nullable=False, default="SIMULATION_ASSUMPTION"
    )
    executed_by: Mapped[str] = mapped_column(
        String(50), nullable=False, default="DETERMINISTIC_PYTHON_ENGINE"
    )
    executed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )

    __table_args__ = (
        Index("ix_decision_simulations_decision_id", "decision_id"),
        Index("ix_decision_simulations_option_id", "option_id"),
    )


class KnowledgeBaseExport(Base):
    """Canonical CSV manifest export registry."""

    __tablename__ = "knowledge_base_exports"

    export_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    filename: Mapped[str] = mapped_column(
        String(255), nullable=False, default="airline_knowledge_base.csv"
    )
    record_count: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    exported_by: Mapped[str] = mapped_column(String(100), nullable=False)
    exported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )

    __table_args__ = (
        Index("ix_kb_exports_exported_at", "exported_at"),
    )
