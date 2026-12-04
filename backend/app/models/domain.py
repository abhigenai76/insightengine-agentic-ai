"""Domain ORM models for InsightEngine.

Tier A Tables:
- products: Product item catalog
- stores: Store location and division profiles
- sales: Historical daily unit sales (M5 normalization)
- prices: Product sell prices across stores and dates
- calendar_events: Event calendar, SNAP flags, holidays
- reviews: Customer product review sample records
- financial_metrics: Disclosed and derived financial metrics from SEC filings
- competitors: Competitor disclosures and public positioning data
- market_documents: Macroeconomic and retail industry indicators

All models inherit from Base (app.db.base.Base).
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    Boolean,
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


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Product(Base):
    """Walmart product catalog item."""

    __tablename__ = "products"

    product_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(100), ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False)
    product_name: Mapped[str] = mapped_column(Text, nullable=False)
    category_l1: Mapped[str] = mapped_column(String(200), nullable=False)
    category_l2: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    department: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    brand: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    captured_at: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    provenance_class: Mapped[str] = mapped_column(String(50), nullable=False, default="REAL_PUBLIC_DATA")
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    __table_args__ = (
        Index("ix_products_category_l1", "category_l1"),
        Index("ix_products_department", "department"),
        Index("ix_products_source_id", "source_id"),
    )


class Store(Base):
    """Walmart retail store profile."""

    __tablename__ = "stores"

    store_id: Mapped[str] = mapped_column(String(50), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(100), ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False)
    store_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    state: Mapped[str] = mapped_column(String(10), nullable=False)  # CA, TX, WI, etc.
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    provenance_class: Mapped[str] = mapped_column(String(50), nullable=False, default="REAL_PUBLIC_DATA")
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    __table_args__ = (
        Index("ix_stores_state", "state"),
        Index("ix_stores_source_id", "source_id"),
    )


class Sale(Base):
    """Daily unit sales record.

    Normalized from historical public datasets such as M5.
    Must never be represented as current Walmart internal operational sales data.
    """

    __tablename__ = "sales"

    sale_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(100), ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False)
    item_id: Mapped[str] = mapped_column(String(100), ForeignKey("products.product_id", ondelete="RESTRICT"), nullable=False)
    store_id: Mapped[str] = mapped_column(String(50), ForeignKey("stores.store_id", ondelete="RESTRICT"), nullable=False)
    sale_date: Mapped[date] = mapped_column(Date, nullable=False)
    unit_sales: Mapped[int] = mapped_column(Integer, nullable=False)
    sell_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    is_historical_m5: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_current_internal_data: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    historical_scope_label: Mapped[str] = mapped_column(
        Text,
        default="Walmart historical sales data (M5, 2011-2016, competition dataset)",
        nullable=False,
    )
    provenance_class: Mapped[str] = mapped_column(String(50), nullable=False, default="REAL_PUBLIC_DATA")
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    __table_args__ = (
        Index("ix_sales_item_store_date", "item_id", "store_id", "sale_date"),
        Index("ix_sales_date", "sale_date"),
        Index("ix_sales_store_id", "store_id"),
    )


class Price(Base):
    """Observed public sell price record."""

    __tablename__ = "prices"

    price_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(100), ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False)
    product_id: Mapped[str] = mapped_column(String(100), ForeignKey("products.product_id", ondelete="RESTRICT"), nullable=False)
    store_id: Mapped[Optional[str]] = mapped_column(String(50), ForeignKey("stores.store_id", ondelete="RESTRICT"), nullable=True)
    sell_price: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    captured_at: Mapped[date] = mapped_column(Date, nullable=False)
    provenance_class: Mapped[str] = mapped_column(String(50), nullable=False, default="REAL_PUBLIC_DATA")
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    __table_args__ = (
        Index("ix_prices_product_store", "product_id", "store_id"),
        Index("ix_prices_captured_at", "captured_at"),
    )


class CalendarEvent(Base):
    """Calendar dates and promotional/event metadata aligned with retail sales."""

    __tablename__ = "calendar_events"

    date: Mapped[date] = mapped_column(Date, primary_key=True)
    source_id: Mapped[str] = mapped_column(String(100), ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False)
    wm_year: Mapped[int] = mapped_column(Integer, nullable=False)
    event_name_1: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    event_type_1: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    snap_ca: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    snap_tx: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    snap_wi: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    provenance_class: Mapped[str] = mapped_column(String(50), nullable=False, default="REAL_PUBLIC_DATA")
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class Review(Base):
    """Public customer product review sample record."""

    __tablename__ = "reviews"

    review_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(100), ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False)
    product_id: Mapped[Optional[str]] = mapped_column(String(100), ForeignKey("products.product_id", ondelete="SET NULL"), nullable=True)
    rating: Mapped[Optional[Decimal]] = mapped_column(Numeric(3, 1), nullable=True)
    review_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    review_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    verified_purchase: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    sentiment_label: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    sample_limitation: Mapped[str] = mapped_column(
        Text,
        default="Public review sample; non-representative self-selected feedback, not an operational census",
        nullable=False,
    )
    provenance_class: Mapped[str] = mapped_column(String(50), nullable=False, default="REAL_PUBLIC_DATA")
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    __table_args__ = (
        Index("ix_reviews_product_id", "product_id"),
        Index("ix_reviews_rating", "rating"),
    )


class FinancialMetric(Base):
    """Disclosed and derived financial metrics from SEC 10-K, 10-Q, and annual reports."""

    __tablename__ = "financial_metrics"

    metric_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(100), ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False)
    fiscal_year: Mapped[int] = mapped_column(Integer, nullable=False)
    fiscal_quarter: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    period_end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    segment: Mapped[str] = mapped_column(String(100), nullable=False)
    metric_name: Mapped[str] = mapped_column(String(200), nullable=False)
    metric_value: Mapped[Decimal] = mapped_column(Numeric(20, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="USD", nullable=False)
    unit: Mapped[str] = mapped_column(String(50), nullable=False)  # millions_usd, percentage, count
    is_derived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    derivation_formula: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    provenance_class: Mapped[str] = mapped_column(String(50), nullable=False)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    __table_args__ = (
        Index("ix_financial_metrics_year_segment", "fiscal_year", "segment"),
        Index("ix_financial_metrics_name", "metric_name"),
    )


class Competitor(Base):
    """Public competitor intelligence records from public filings and reports."""

    __tablename__ = "competitors"

    record_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(100), ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False)
    competitor_name: Mapped[str] = mapped_column(String(200), nullable=False)
    data_type: Mapped[str] = mapped_column(String(50), nullable=False)
    metric_name: Mapped[str] = mapped_column(String(200), nullable=False)
    metric_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    currency: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    period_covered: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    data_source_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cannot_be_inferred: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    provenance_class: Mapped[str] = mapped_column(String(50), nullable=False, default="REAL_PUBLIC_DATA")
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    __table_args__ = (
        Index("ix_competitors_name", "competitor_name"),
        Index("ix_competitors_type", "data_type"),
    )


class MarketDocument(Base):
    """Macroeconomic indicators and retail industry context records."""

    __tablename__ = "market_documents"

    record_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(100), ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False)
    indicator_name: Mapped[str] = mapped_column(String(200), nullable=False)
    indicator_value: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    unit: Mapped[str] = mapped_column(String(50), nullable=False)
    period_date: Mapped[date] = mapped_column(Date, nullable=False)
    geography: Mapped[str] = mapped_column(String(100), nullable=False)
    sector: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    seasonally_adjusted: Mapped[Optional[bool]] = mapped_column(Boolean, default=False, nullable=True)
    provenance_class: Mapped[str] = mapped_column(String(50), nullable=False, default="REAL_PUBLIC_DATA")
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    __table_args__ = (
        Index("ix_market_documents_indicator", "indicator_name"),
        Index("ix_market_documents_period", "period_date"),
    )
