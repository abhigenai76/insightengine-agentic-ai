"""Add airline domain tables and industry support for Phase 1 Step 2.

Revision ID: 0008_add_airline_domain_tables
Revises: 0007_add_reports_table
Create Date: 2026-10-05 12:00:00.000000
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0008_add_airline_domain_tables"
down_revision = "0007_add_reports_table"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── 1. Add industry provenance column to existing KB infrastructure tables ──
    op.add_column(
        "sources",
        sa.Column("industry", sa.String(50), nullable=False, server_default="retail"),
    )
    op.create_index("ix_sources_industry", "sources", ["industry"])

    op.add_column(
        "source_documents",
        sa.Column("industry", sa.String(50), nullable=False, server_default="retail"),
    )
    op.create_index("ix_source_documents_industry", "source_documents", ["industry"])

    op.add_column(
        "document_chunks",
        sa.Column("industry", sa.String(50), nullable=False, server_default="retail"),
    )
    op.create_index("ix_document_chunks_industry", "document_chunks", ["industry"])

    # ── 2. Add derived metric columns to provenance_records ──────────────────
    op.add_column(
        "provenance_records",
        sa.Column("record_type", sa.String(50), nullable=True),
    )
    op.add_column(
        "provenance_records",
        sa.Column("entity_type", sa.String(50), nullable=True),
    )
    op.add_column(
        "provenance_records",
        sa.Column("metric_name", sa.String(100), nullable=True),
    )
    op.add_column(
        "provenance_records",
        sa.Column("derived_value", sa.Numeric(15, 4), nullable=True),
    )
    op.add_column(
        "provenance_records",
        sa.Column("unit", sa.String(30), nullable=True),
    )
    op.add_column(
        "provenance_records",
        sa.Column("calculation_formula", sa.Text(), nullable=True),
    )
    op.add_column(
        "provenance_records",
        sa.Column("input_record_ids", sa.JSON(), nullable=True),
    )
    op.add_column(
        "provenance_records",
        sa.Column("source_lineage", sa.JSON(), nullable=True),
    )
    op.create_index("ix_provenance_records_metric_name", "provenance_records", ["metric_name"])
    op.create_index("ix_provenance_records_entity_type_id", "provenance_records", ["entity_type", "entity_id"])

    # ── 3. Table 1: airlines ──────────────────────────────────────────────────
    op.create_table(
        "airlines",
        sa.Column("airline_id", sa.String(10), primary_key=True, nullable=False),
        sa.Column(
            "source_id",
            sa.String(100),
            sa.ForeignKey("sources.source_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("airline_name", sa.String(100), nullable=False),
        sa.Column("callsign", sa.String(50), nullable=True),
        sa.Column("headquarters_city", sa.String(100), nullable=True),
        sa.Column("hub_airports", sa.Text(), nullable=True),
        sa.Column("provenance_class", sa.String(50), nullable=False, server_default="REAL_PUBLIC_DATA"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_airlines_source_id", "airlines", ["source_id"])
    op.create_index("ix_airlines_airline_name", "airlines", ["airline_name"])

    # ── 4. Table 2: airports ──────────────────────────────────────────────────
    op.create_table(
        "airports",
        sa.Column("airport_code", sa.String(10), primary_key=True, nullable=False),
        sa.Column("airport_name", sa.String(200), nullable=False),
        sa.Column("city", sa.String(100), nullable=False),
        sa.Column("state", sa.String(10), nullable=False),
        sa.Column("provenance_class", sa.String(50), nullable=False, server_default="REAL_PUBLIC_DATA"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_airports_city_state", "airports", ["city", "state"])

    # ── 5. Table 3: airline_market_metrics ───────────────────────────────────
    op.create_table(
        "airline_market_metrics",
        sa.Column("metric_id", sa.String(120), primary_key=True, nullable=False),
        sa.Column(
            "airline_id",
            sa.String(10),
            sa.ForeignKey("airlines.airline_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "source_id",
            sa.String(100),
            sa.ForeignKey("sources.source_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("reporting_period", sa.String(20), nullable=False),
        sa.Column("available_seat_miles", sa.Numeric(20, 2), nullable=False),
        sa.Column("revenue_passenger_miles", sa.Numeric(20, 2), nullable=False),
        sa.Column("passenger_enplanements", sa.BigInteger(), nullable=True),
        sa.Column("departures_performed", sa.Integer(), nullable=True),
        sa.Column("average_stage_length_miles", sa.Integer(), nullable=True),
        sa.Column("provenance_class", sa.String(50), nullable=False, server_default="REAL_PUBLIC_DATA"),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_airline_market_metrics_airline_period", "airline_market_metrics", ["airline_id", "reporting_period"])
    op.create_index("ix_airline_market_metrics_source_id", "airline_market_metrics", ["source_id"])

    # ── 6. Table 4: airline_operational_metrics ──────────────────────────────
    op.create_table(
        "airline_operational_metrics",
        sa.Column("metric_id", sa.String(120), primary_key=True, nullable=False),
        sa.Column(
            "airline_id",
            sa.String(10),
            sa.ForeignKey("airlines.airline_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "source_id",
            sa.String(100),
            sa.ForeignKey("sources.source_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("reporting_period", sa.String(20), nullable=False),
        sa.Column("flights_scheduled", sa.Integer(), nullable=False),
        sa.Column("flights_cancelled", sa.Integer(), nullable=False),
        sa.Column("cancellation_rate_pct", sa.Numeric(6, 3), nullable=False),
        sa.Column("on_time_arrival_pct", sa.Numeric(6, 2), nullable=False),
        sa.Column("mishandled_baggage_rate_per_1k", sa.Numeric(6, 3), nullable=True),
        sa.Column("involuntary_denied_boarding_per_10k", sa.Numeric(6, 3), nullable=True),
        sa.Column("provenance_class", sa.String(50), nullable=False, server_default="REAL_PUBLIC_DATA"),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_airline_operational_metrics_airline_period", "airline_operational_metrics", ["airline_id", "reporting_period"])
    op.create_index("ix_airline_operational_metrics_source_id", "airline_operational_metrics", ["source_id"])

    # ── 7. Table 5: airline_customer_metrics ─────────────────────────────────
    op.create_table(
        "airline_customer_metrics",
        sa.Column("metric_id", sa.String(120), primary_key=True, nullable=False),
        sa.Column(
            "airline_id",
            sa.String(10),
            sa.ForeignKey("airlines.airline_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "source_id",
            sa.String(100),
            sa.ForeignKey("sources.source_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("reporting_period", sa.String(20), nullable=False),
        sa.Column("total_complaints", sa.Integer(), nullable=False),
        sa.Column("flight_problems_complaints", sa.Integer(), nullable=True),
        sa.Column("refund_complaints", sa.Integer(), nullable=True),
        sa.Column("baggage_complaints", sa.Integer(), nullable=True),
        sa.Column("customer_service_complaints", sa.Integer(), nullable=True),
        sa.Column("fares_ticketing_complaints", sa.Integer(), nullable=True),
        sa.Column("disability_complaints", sa.Integer(), nullable=True),
        sa.Column("reporting_notes", sa.Text(), nullable=False),
        sa.Column("provenance_class", sa.String(50), nullable=False, server_default="REAL_PUBLIC_DATA"),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_airline_customer_metrics_airline_period", "airline_customer_metrics", ["airline_id", "reporting_period"])
    op.create_index("ix_airline_customer_metrics_source_id", "airline_customer_metrics", ["source_id"])

    # ── 8. Table 6: airline_financial_metrics ────────────────────────────────
    op.create_table(
        "airline_financial_metrics",
        sa.Column("metric_id", sa.String(120), primary_key=True, nullable=False),
        sa.Column(
            "airline_id",
            sa.String(10),
            sa.ForeignKey("airlines.airline_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "source_id",
            sa.String(100),
            sa.ForeignKey("sources.source_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("fiscal_year", sa.Integer(), nullable=False),
        sa.Column("operating_revenue_million", sa.Numeric(15, 2), nullable=False),
        sa.Column("passenger_revenue_million", sa.Numeric(15, 2), nullable=False),
        sa.Column("other_revenue_million", sa.Numeric(15, 2), nullable=True),
        sa.Column("operating_expense_million", sa.Numeric(15, 2), nullable=False),
        sa.Column("fuel_expense_million", sa.Numeric(15, 2), nullable=False),
        sa.Column("salaries_benefits_million", sa.Numeric(15, 2), nullable=False),
        sa.Column("operating_income_million", sa.Numeric(15, 2), nullable=False),
        sa.Column("net_income_million", sa.Numeric(15, 2), nullable=False),
        sa.Column("available_seat_miles_million", sa.Numeric(20, 2), nullable=True),
        sa.Column("provenance_class", sa.String(50), nullable=False, server_default="REAL_PUBLIC_DATA"),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_airline_financial_metrics_airline_year", "airline_financial_metrics", ["airline_id", "fiscal_year"])
    op.create_index("ix_airline_financial_metrics_source_id", "airline_financial_metrics", ["source_id"])

    # ── 9. Table 8: decision_simulations ─────────────────────────────────────
    op.create_table(
        "decision_simulations",
        sa.Column("simulation_id", sa.String(120), primary_key=True, nullable=False),
        sa.Column(
            "decision_id",
            sa.String(36),
            sa.ForeignKey("decisions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("option_id", sa.String(100), nullable=False),
        sa.Column("scenario_name", sa.String(120), nullable=False),
        sa.Column("input_parameters", sa.JSON(), nullable=False),
        sa.Column("simulated_metrics", sa.JSON(), nullable=False),
        sa.Column("delta_metrics", sa.JSON(), nullable=False),
        sa.Column("provenance_classification", sa.String(50), nullable=False, server_default="SIMULATION_ASSUMPTION"),
        sa.Column("executed_by", sa.String(50), nullable=False, server_default="DETERMINISTIC_PYTHON_ENGINE"),
        sa.Column(
            "executed_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_decision_simulations_decision_id", "decision_simulations", ["decision_id"])
    op.create_index("ix_decision_simulations_option_id", "decision_simulations", ["option_id"])

    # ── 10. Table 9: knowledge_base_exports ──────────────────────────────────
    op.create_table(
        "knowledge_base_exports",
        sa.Column("export_id", sa.String(120), primary_key=True, nullable=False),
        sa.Column("filename", sa.String(255), nullable=False, server_default="airline_knowledge_base.csv"),
        sa.Column("record_count", sa.Integer(), nullable=False),
        sa.Column("sha256_hash", sa.String(64), nullable=False),
        sa.Column("exported_by", sa.String(100), nullable=False),
        sa.Column(
            "exported_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_kb_exports_exported_at", "knowledge_base_exports", ["exported_at"])


def downgrade() -> None:
    # 1. Drop new tables in reverse dependency order
    op.drop_index("ix_kb_exports_exported_at", table_name="knowledge_base_exports")
    op.drop_table("knowledge_base_exports")

    op.drop_index("ix_decision_simulations_option_id", table_name="decision_simulations")
    op.drop_index("ix_decision_simulations_decision_id", table_name="decision_simulations")
    op.drop_table("decision_simulations")

    op.drop_index("ix_airline_financial_metrics_source_id", table_name="airline_financial_metrics")
    op.drop_index("ix_airline_financial_metrics_airline_year", table_name="airline_financial_metrics")
    op.drop_table("airline_financial_metrics")

    op.drop_index("ix_airline_customer_metrics_source_id", table_name="airline_customer_metrics")
    op.drop_index("ix_airline_customer_metrics_airline_period", table_name="airline_customer_metrics")
    op.drop_table("airline_customer_metrics")

    op.drop_index("ix_airline_operational_metrics_source_id", table_name="airline_operational_metrics")
    op.drop_index("ix_airline_operational_metrics_airline_period", table_name="airline_operational_metrics")
    op.drop_table("airline_operational_metrics")

    op.drop_index("ix_airline_market_metrics_source_id", table_name="airline_market_metrics")
    op.drop_index("ix_airline_market_metrics_airline_period", table_name="airline_market_metrics")
    op.drop_table("airline_market_metrics")

    op.drop_index("ix_airports_city_state", table_name="airports")
    op.drop_table("airports")

    op.drop_index("ix_airlines_airline_name", table_name="airlines")
    op.drop_index("ix_airlines_source_id", table_name="airlines")
    op.drop_table("airlines")

    # 2. Drop added columns from provenance_records
    op.drop_index("ix_provenance_records_entity_type_id", table_name="provenance_records")
    op.drop_index("ix_provenance_records_metric_name", table_name="provenance_records")
    op.drop_column("provenance_records", "source_lineage")
    op.drop_column("provenance_records", "input_record_ids")
    op.drop_column("provenance_records", "calculation_formula")
    op.drop_column("provenance_records", "unit")
    op.drop_column("provenance_records", "derived_value")
    op.drop_column("provenance_records", "metric_name")
    op.drop_column("provenance_records", "entity_type")
    op.drop_column("provenance_records", "record_type")

    # 3. Drop industry columns from existing KB infrastructure tables
    op.drop_index("ix_document_chunks_industry", table_name="document_chunks")
    op.drop_column("document_chunks", "industry")

    op.drop_index("ix_source_documents_industry", table_name="source_documents")
    op.drop_column("source_documents", "industry")

    op.drop_index("ix_sources_industry", table_name="sources")
    op.drop_column("sources", "industry")
