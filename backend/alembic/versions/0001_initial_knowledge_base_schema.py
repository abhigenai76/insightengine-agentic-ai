"""Initial knowledge base schema for InsightEngine.

Creates Tier B Knowledge-Base Infrastructure tables:
- sources
- source_documents
- document_chunks
- ingestion_runs
- provenance_records

Creates Tier A Domain tables:
- products
- stores
- sales
- prices
- calendar_events
- reviews
- financial_metrics
- competitors
- market_documents

Revision ID: 0001_initial_kb
Revises: None
Create Date: 2026-09-09 12:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial_kb"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── Tier B: Infrastructure ──────────────────────────────────────────
    op.create_table(
        "sources",
        sa.Column("source_id", sa.String(100), primary_key=True),
        sa.Column("source_name", sa.String(255), nullable=False),
        sa.Column("source_type", sa.String(100), nullable=False),
        sa.Column("company", sa.String(100), nullable=False),
        sa.Column("dataset_or_document", sa.String(255), nullable=True),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("publisher", sa.String(255), nullable=False),
        sa.Column("publication_date", sa.String(50), nullable=True),
        sa.Column("accessed_date", sa.String(50), nullable=True),
        sa.Column("license_or_usage_notes", sa.Text(), nullable=True),
        sa.Column("provenance_class", sa.String(50), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("intended_agents", sa.String(255), nullable=True),
        sa.Column("status", sa.String(50), nullable=False, server_default="APPROVED_NOT_YET_INGESTED"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_sources_status", "sources", ["status"])
    op.create_index("ix_sources_provenance_class", "sources", ["provenance_class"])

    op.create_table(
        "source_documents",
        sa.Column("document_id", sa.String(100), primary_key=True),
        sa.Column("source_id", sa.String(100), sa.ForeignKey("sources.source_id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("document_type", sa.String(100), nullable=False),
        sa.Column("file_format", sa.String(20), nullable=False),
        sa.Column("raw_file_path", sa.Text(), nullable=False),
        sa.Column("raw_file_sha256", sa.String(64), nullable=False),
        sa.Column("page_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("publication_date", sa.String(50), nullable=True),
        sa.Column("covered_period_start", sa.String(50), nullable=True),
        sa.Column("covered_period_end", sa.String(50), nullable=True),
        sa.Column("provenance_class", sa.String(50), nullable=False),
        sa.Column("domain", sa.String(50), nullable=False),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_source_documents_source_id", "source_documents", ["source_id"])
    op.create_index("ix_source_documents_domain", "source_documents", ["domain"])
    op.create_index("ix_source_documents_provenance_class", "source_documents", ["provenance_class"])

    op.create_table(
        "document_chunks",
        sa.Column("chunk_id", sa.String(120), primary_key=True),
        sa.Column("document_id", sa.String(100), sa.ForeignKey("source_documents.document_id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_id", sa.String(100), sa.ForeignKey("sources.source_id", ondelete="CASCADE"), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=True),
        sa.Column("text_content", sa.Text(), nullable=False),
        sa.Column("token_count", sa.Integer(), nullable=True),
        sa.Column("vector_id", sa.String(100), nullable=True),
        sa.Column("provenance_class", sa.String(50), nullable=False),
        sa.Column("domain", sa.String(50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_document_chunks_doc_idx", "document_chunks", ["document_id", "chunk_index"])
    op.create_index("ix_document_chunks_source_id", "document_chunks", ["source_id"])
    op.create_index("ix_document_chunks_domain", "document_chunks", ["domain"])
    op.create_index("ix_document_chunks_vector_id", "document_chunks", ["vector_id"])

    op.create_table(
        "ingestion_runs",
        sa.Column("run_id", sa.String(100), primary_key=True),
        sa.Column("source_id", sa.String(100), sa.ForeignKey("sources.source_id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(50), nullable=False),
        sa.Column("raw_file_path", sa.Text(), nullable=False),
        sa.Column("raw_file_sha256", sa.String(64), nullable=False),
        sa.Column("records_processed", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("chunks_created", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_ingestion_runs_source_id", "ingestion_runs", ["source_id"])
    op.create_index("ix_ingestion_runs_status", "ingestion_runs", ["status"])

    op.create_table(
        "provenance_records",
        sa.Column("record_id", sa.String(100), primary_key=True),
        sa.Column("entity_table", sa.String(100), nullable=False),
        sa.Column("entity_id", sa.String(100), nullable=False),
        sa.Column("source_id", sa.String(100), sa.ForeignKey("sources.source_id", ondelete="CASCADE"), nullable=False),
        sa.Column("provenance_class", sa.String(50), nullable=False),
        sa.Column("is_current_internal_data", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("historical_scope_label", sa.Text(), nullable=True),
        sa.Column("derivation_formula", sa.Text(), nullable=True),
        sa.Column("input_source_ids", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_provenance_records_entity", "provenance_records", ["entity_table", "entity_id"])
    op.create_index("ix_provenance_records_source_id", "provenance_records", ["source_id"])
    op.create_index("ix_provenance_records_class", "provenance_records", ["provenance_class"])

    # ── Tier A: Domain Tables ───────────────────────────────────────────
    op.create_table(
        "products",
        sa.Column("product_id", sa.String(100), primary_key=True),
        sa.Column("source_id", sa.String(100), sa.ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False),
        sa.Column("product_name", sa.Text(), nullable=False),
        sa.Column("category_l1", sa.String(200), nullable=False),
        sa.Column("category_l2", sa.String(200), nullable=True),
        sa.Column("department", sa.String(100), nullable=True),
        sa.Column("brand", sa.String(200), nullable=True),
        sa.Column("captured_at", sa.Date(), nullable=True),
        sa.Column("provenance_class", sa.String(50), nullable=False, server_default="REAL_PUBLIC_DATA"),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_products_category_l1", "products", ["category_l1"])
    op.create_index("ix_products_department", "products", ["department"])
    op.create_index("ix_products_source_id", "products", ["source_id"])

    op.create_table(
        "stores",
        sa.Column("store_id", sa.String(50), primary_key=True),
        sa.Column("source_id", sa.String(100), sa.ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False),
        sa.Column("store_name", sa.String(200), nullable=True),
        sa.Column("state", sa.String(10), nullable=False),
        sa.Column("city", sa.String(100), nullable=True),
        sa.Column("provenance_class", sa.String(50), nullable=False, server_default="REAL_PUBLIC_DATA"),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_stores_state", "stores", ["state"])
    op.create_index("ix_stores_source_id", "stores", ["source_id"])

    op.create_table(
        "sales",
        sa.Column("sale_id", sa.String(120), primary_key=True),
        sa.Column("source_id", sa.String(100), sa.ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False),
        sa.Column("item_id", sa.String(100), sa.ForeignKey("products.product_id", ondelete="RESTRICT"), nullable=False),
        sa.Column("store_id", sa.String(50), sa.ForeignKey("stores.store_id", ondelete="RESTRICT"), nullable=False),
        sa.Column("sale_date", sa.Date(), nullable=False),
        sa.Column("unit_sales", sa.Integer(), nullable=False),
        sa.Column("sell_price", sa.Numeric(10, 4), nullable=True),
        sa.Column("is_historical_m5", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("is_current_internal_data", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("historical_scope_label", sa.Text(), nullable=False, server_default="Walmart historical sales data (M5, 2011-2016, competition dataset)"),
        sa.Column("provenance_class", sa.String(50), nullable=False, server_default="REAL_PUBLIC_DATA"),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_sales_item_store_date", "sales", ["item_id", "store_id", "sale_date"])
    op.create_index("ix_sales_date", "sales", ["sale_date"])
    op.create_index("ix_sales_store_id", "sales", ["store_id"])

    op.create_table(
        "prices",
        sa.Column("price_id", sa.String(120), primary_key=True),
        sa.Column("source_id", sa.String(100), sa.ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False),
        sa.Column("product_id", sa.String(100), sa.ForeignKey("products.product_id", ondelete="RESTRICT"), nullable=False),
        sa.Column("store_id", sa.String(50), sa.ForeignKey("stores.store_id", ondelete="RESTRICT"), nullable=True),
        sa.Column("sell_price", sa.Numeric(10, 4), nullable=False),
        sa.Column("captured_at", sa.Date(), nullable=False),
        sa.Column("provenance_class", sa.String(50), nullable=False, server_default="REAL_PUBLIC_DATA"),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_prices_product_store", "prices", ["product_id", "store_id"])
    op.create_index("ix_prices_captured_at", "prices", ["captured_at"])

    op.create_table(
        "calendar_events",
        sa.Column("date", sa.Date(), primary_key=True),
        sa.Column("source_id", sa.String(100), sa.ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False),
        sa.Column("wm_year", sa.Integer(), nullable=False),
        sa.Column("event_name_1", sa.String(100), nullable=True),
        sa.Column("event_type_1", sa.String(100), nullable=True),
        sa.Column("snap_ca", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("snap_tx", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("snap_wi", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("provenance_class", sa.String(50), nullable=False, server_default="REAL_PUBLIC_DATA"),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "reviews",
        sa.Column("review_id", sa.String(120), primary_key=True),
        sa.Column("source_id", sa.String(100), sa.ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False),
        sa.Column("product_id", sa.String(100), sa.ForeignKey("products.product_id", ondelete="SET NULL"), nullable=True),
        sa.Column("rating", sa.Numeric(3, 1), nullable=True),
        sa.Column("review_text", sa.Text(), nullable=True),
        sa.Column("review_date", sa.Date(), nullable=True),
        sa.Column("verified_purchase", sa.Boolean(), nullable=True),
        sa.Column("sentiment_label", sa.String(20), nullable=True),
        sa.Column("sample_limitation", sa.Text(), nullable=False, server_default="Public review sample; non-representative self-selected feedback, not an operational census"),
        sa.Column("provenance_class", sa.String(50), nullable=False, server_default="REAL_PUBLIC_DATA"),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_reviews_product_id", "reviews", ["product_id"])
    op.create_index("ix_reviews_rating", "reviews", ["rating"])

    op.create_table(
        "financial_metrics",
        sa.Column("metric_id", sa.String(120), primary_key=True),
        sa.Column("source_id", sa.String(100), sa.ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False),
        sa.Column("fiscal_year", sa.Integer(), nullable=False),
        sa.Column("fiscal_quarter", sa.Integer(), nullable=True),
        sa.Column("period_end_date", sa.Date(), nullable=True),
        sa.Column("segment", sa.String(100), nullable=False),
        sa.Column("metric_name", sa.String(200), nullable=False),
        sa.Column("metric_value", sa.Numeric(20, 2), nullable=False),
        sa.Column("currency", sa.String(10), nullable=False, server_default="USD"),
        sa.Column("unit", sa.String(50), nullable=False),
        sa.Column("is_derived", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("derivation_formula", sa.Text(), nullable=True),
        sa.Column("provenance_class", sa.String(50), nullable=False),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_financial_metrics_year_segment", "financial_metrics", ["fiscal_year", "segment"])
    op.create_index("ix_financial_metrics_name", "financial_metrics", ["metric_name"])

    op.create_table(
        "competitors",
        sa.Column("record_id", sa.String(120), primary_key=True),
        sa.Column("source_id", sa.String(100), sa.ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False),
        sa.Column("competitor_name", sa.String(200), nullable=False),
        sa.Column("data_type", sa.String(50), nullable=False),
        sa.Column("metric_name", sa.String(200), nullable=False),
        sa.Column("metric_value", sa.Text(), nullable=True),
        sa.Column("currency", sa.String(10), nullable=True),
        sa.Column("period_covered", sa.Date(), nullable=True),
        sa.Column("data_source_description", sa.Text(), nullable=True),
        sa.Column("cannot_be_inferred", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("provenance_class", sa.String(50), nullable=False, server_default="REAL_PUBLIC_DATA"),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_competitors_name", "competitors", ["competitor_name"])
    op.create_index("ix_competitors_type", "competitors", ["data_type"])

    op.create_table(
        "market_documents",
        sa.Column("record_id", sa.String(120), primary_key=True),
        sa.Column("source_id", sa.String(100), sa.ForeignKey("sources.source_id", ondelete="RESTRICT"), nullable=False),
        sa.Column("indicator_name", sa.String(200), nullable=False),
        sa.Column("indicator_value", sa.Numeric(20, 4), nullable=False),
        sa.Column("unit", sa.String(50), nullable=False),
        sa.Column("period_date", sa.Date(), nullable=False),
        sa.Column("geography", sa.String(100), nullable=False),
        sa.Column("sector", sa.String(200), nullable=True),
        sa.Column("seasonally_adjusted", sa.Boolean(), nullable=True, server_default=sa.text("false")),
        sa.Column("provenance_class", sa.String(50), nullable=False, server_default="REAL_PUBLIC_DATA"),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_market_documents_indicator", "market_documents", ["indicator_name"])
    op.create_index("ix_market_documents_period", "market_documents", ["period_date"])


def downgrade() -> None:
    # Drop domain tables
    op.drop_table("market_documents")
    op.drop_table("competitors")
    op.drop_table("financial_metrics")
    op.drop_table("reviews")
    op.drop_table("calendar_events")
    op.drop_table("prices")
    op.drop_table("sales")
    op.drop_table("stores")
    op.drop_table("products")

    # Drop infrastructure tables
    op.drop_table("provenance_records")
    op.drop_table("ingestion_runs")
    op.drop_table("document_chunks")
    op.drop_table("source_documents")
    op.drop_table("sources")
