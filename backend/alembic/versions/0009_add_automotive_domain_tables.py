"""Add automotive domain tables for Phase 1 Step 2B.

Revision ID: 0009_add_automotive_domain_tables
Revises: 0008_add_airline_domain_tables
Create Date: 2026-10-18 21:30:00.000000
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0009_add_automotive_domain_tables"
down_revision = "0008_add_airline_domain_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── 0. Widen alembic_version.version_num to support revision IDs > 32 chars ──
    op.alter_column(
        "alembic_version",
        "version_num",
        type_=sa.String(64),
        existing_type=sa.String(32),
    )

    # ── 1. Table 1: automotive_models ─────────────────────────────────────────
    op.create_table(
        "automotive_models",
        sa.Column("model_id", sa.String(60), primary_key=True, nullable=False),
        sa.Column(
            "source_id",
            sa.String(100),
            sa.ForeignKey("sources.source_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("make", sa.String(50), nullable=False),
        sa.Column("model_name", sa.String(80), nullable=False),
        sa.Column("model_year", sa.Integer(), nullable=False),
        sa.Column("segment", sa.String(50), nullable=False),
        sa.Column(
            "is_focal_company",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "powertrain_type",
            sa.String(20),
            nullable=False,
            server_default="BEV",
        ),
        sa.Column(
            "provenance_class",
            sa.String(50),
            nullable=False,
            server_default="REAL_PUBLIC_DATA",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "segment IN ('ELECTRIC_SUV', 'ELECTRIC_PICKUP', 'ELECTRIC_COMMERCIAL_VAN')",
            name="chk_auto_models_segment",
        ),
    )
    op.create_index(
        "ix_auto_models_make_year", "automotive_models", ["make", "model_year"]
    )
    op.create_index("ix_auto_models_segment", "automotive_models", ["segment"])
    op.create_index(
        "ix_auto_models_focal",
        "automotive_models",
        ["is_focal_company", "segment"],
    )
    op.create_index(
        "ix_auto_models_source_id", "automotive_models", ["source_id"]
    )

    # ── 2. Table 2: automotive_epa_configurations ─────────────────────────────
    op.create_table(
        "automotive_epa_configurations",
        sa.Column("config_id", sa.String(100), primary_key=True, nullable=False),
        sa.Column(
            "model_id",
            sa.String(60),
            sa.ForeignKey("automotive_models.model_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "source_id",
            sa.String(100),
            sa.ForeignKey("sources.source_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("configuration_name", sa.String(120), nullable=False),
        sa.Column("drive_type", sa.String(20), nullable=False),
        sa.Column("battery_capacity_kwh", sa.Numeric(6, 1), nullable=True),
        sa.Column("epa_range_miles", sa.Integer(), nullable=True),
        sa.Column("city_mpge", sa.Integer(), nullable=True),
        sa.Column("highway_mpge", sa.Integer(), nullable=True),
        sa.Column("combined_mpge", sa.Integer(), nullable=True),
        sa.Column("kwh_per_100_miles", sa.Numeric(6, 2), nullable=True),
        sa.Column("annual_fuel_cost_usd", sa.Numeric(10, 2), nullable=True),
        sa.Column(
            "provenance_class",
            sa.String(50),
            nullable=False,
            server_default="REAL_PUBLIC_DATA",
        ),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "drive_type IN ('RWD', 'AWD', '4WD', 'FWD')",
            name="chk_auto_epa_drive",
        ),
    )
    op.create_index(
        "ix_auto_epa_cfg_model_id",
        "automotive_epa_configurations",
        ["model_id"],
    )
    op.create_index(
        "ix_auto_epa_cfg_range",
        "automotive_epa_configurations",
        ["epa_range_miles"],
    )
    op.create_index(
        "ix_auto_epa_cfg_source_id",
        "automotive_epa_configurations",
        ["source_id"],
    )

    # ── 3. Table 3: automotive_safety_ratings ─────────────────────────────────
    op.create_table(
        "automotive_safety_ratings",
        sa.Column("rating_id", sa.String(80), primary_key=True, nullable=False),
        sa.Column(
            "model_id",
            sa.String(60),
            sa.ForeignKey("automotive_models.model_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "source_id",
            sa.String(100),
            sa.ForeignKey("sources.source_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("nhtsa_vehicle_id", sa.Integer(), nullable=False),
        sa.Column("variant_description", sa.String(150), nullable=False),
        sa.Column("overall_rating", sa.String(20), nullable=True),
        sa.Column("overall_front_crash_rating", sa.String(20), nullable=True),
        sa.Column("front_crash_driverside_rating", sa.String(20), nullable=True),
        sa.Column(
            "front_crash_passengerside_rating", sa.String(20), nullable=True
        ),
        sa.Column("overall_side_crash_rating", sa.String(20), nullable=True),
        sa.Column("side_crash_driverside_rating", sa.String(20), nullable=True),
        sa.Column("side_crash_passengerside_rating", sa.String(20), nullable=True),
        sa.Column("rollover_rating", sa.String(20), nullable=True),
        sa.Column("rollover_possibility", sa.Numeric(5, 4), nullable=True),
        sa.Column(
            "electronic_stability_control", sa.String(50), nullable=True
        ),
        sa.Column("forward_collision_warning", sa.String(50), nullable=True),
        sa.Column("lane_departure_warning", sa.String(50), nullable=True),
        sa.Column("query_snapshot_complaints_count", sa.Integer(), nullable=True),
        sa.Column("query_snapshot_recalls_count", sa.Integer(), nullable=True),
        sa.Column(
            "provenance_class",
            sa.String(50),
            nullable=False,
            server_default="REAL_PUBLIC_DATA",
        ),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index(
        "ix_auto_safety_model_id", "automotive_safety_ratings", ["model_id"]
    )
    op.create_index(
        "ix_auto_safety_nhtsa_id",
        "automotive_safety_ratings",
        ["nhtsa_vehicle_id"],
    )
    op.create_index(
        "ix_auto_safety_source_id", "automotive_safety_ratings", ["source_id"]
    )

    # ── 4. Table 4: automotive_complaints ─────────────────────────────────────
    op.create_table(
        "automotive_complaints",
        sa.Column("complaint_id", sa.String(60), primary_key=True, nullable=False),
        sa.Column("odi_number", sa.Integer(), nullable=False, unique=True),
        sa.Column(
            "model_id",
            sa.String(60),
            sa.ForeignKey("automotive_models.model_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "source_id",
            sa.String(100),
            sa.ForeignKey("sources.source_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("filing_date", sa.Date(), nullable=False),
        sa.Column("incident_date", sa.Date(), nullable=True),
        sa.Column("is_cy2023_event", sa.Boolean(), nullable=False),
        sa.Column("temporal_bracket", sa.String(40), nullable=False),
        sa.Column("components", sa.Text(), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column(
            "crash",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "fire",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "number_of_injuries",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
        sa.Column(
            "number_of_deaths",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
        sa.Column("vin_prefix", sa.String(20), nullable=True),
        sa.Column(
            "provenance_class",
            sa.String(50),
            nullable=False,
            server_default="REAL_PUBLIC_DATA",
        ),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "temporal_bracket IN ('CY2023_HISTORICAL', 'RETROSPECTIVE_LIFECYCLE')",
            name="chk_auto_complaints_temporal_bracket",
        ),
        sa.CheckConstraint(
            "(filing_date <= DATE '2023-12-31' AND is_cy2023_event = TRUE AND temporal_bracket = 'CY2023_HISTORICAL') "
            "OR (filing_date > DATE '2023-12-31' AND is_cy2023_event = FALSE AND temporal_bracket = 'RETROSPECTIVE_LIFECYCLE')",
            name="chk_auto_complaints_temporal_integrity",
        ),
    )
    op.create_index(
        "ix_auto_complaints_model_date",
        "automotive_complaints",
        ["model_id", "filing_date"],
    )
    op.create_index(
        "ix_auto_complaints_temporal",
        "automotive_complaints",
        ["is_cy2023_event", "model_id"],
    )
    op.create_index(
        "ix_auto_complaints_bracket",
        "automotive_complaints",
        ["temporal_bracket", "model_id"],
    )
    op.create_index(
        "ix_auto_complaints_source_id", "automotive_complaints", ["source_id"]
    )

    # ── 5. Table 5: automotive_recalls ────────────────────────────────────────
    op.create_table(
        "automotive_recalls",
        sa.Column("recall_id", sa.String(80), primary_key=True, nullable=False),
        sa.Column("nhtsa_campaign_number", sa.String(20), nullable=False),
        sa.Column(
            "model_id",
            sa.String(60),
            sa.ForeignKey("automotive_models.model_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "source_id",
            sa.String(100),
            sa.ForeignKey("sources.source_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("report_received_date", sa.Date(), nullable=False),
        sa.Column("is_cy2023_event", sa.Boolean(), nullable=False),
        sa.Column("temporal_bracket", sa.String(40), nullable=False),
        sa.Column("component", sa.Text(), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("consequence", sa.Text(), nullable=True),
        sa.Column("remedy", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "park_it",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "park_outside",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "over_the_air_update",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "provenance_class",
            sa.String(50),
            nullable=False,
            server_default="REAL_PUBLIC_DATA",
        ),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "temporal_bracket IN ('CY2023_HISTORICAL', 'RETROSPECTIVE_LIFECYCLE')",
            name="chk_auto_recalls_temporal_bracket",
        ),
        sa.CheckConstraint(
            "(report_received_date <= DATE '2023-12-31' AND is_cy2023_event = TRUE AND temporal_bracket = 'CY2023_HISTORICAL') "
            "OR (report_received_date > DATE '2023-12-31' AND is_cy2023_event = FALSE AND temporal_bracket = 'RETROSPECTIVE_LIFECYCLE')",
            name="chk_auto_recalls_temporal_integrity",
        ),
    )
    op.create_index(
        "ix_auto_recalls_model_date",
        "automotive_recalls",
        ["model_id", "report_received_date"],
    )
    op.create_index(
        "ix_auto_recalls_campaign",
        "automotive_recalls",
        ["nhtsa_campaign_number"],
    )
    op.create_index(
        "ix_auto_recalls_temporal",
        "automotive_recalls",
        ["is_cy2023_event", "model_id"],
    )
    op.create_index(
        "ix_auto_recalls_source_id", "automotive_recalls", ["source_id"]
    )

    # ── 6. Table 6: automotive_sales_metrics ──────────────────────────────────
    op.create_table(
        "automotive_sales_metrics",
        sa.Column("metric_id", sa.String(100), primary_key=True, nullable=False),
        sa.Column(
            "model_id",
            sa.String(60),
            sa.ForeignKey("automotive_models.model_id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column(
            "source_id",
            sa.String(100),
            sa.ForeignKey("sources.source_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("make", sa.String(50), nullable=False),
        sa.Column("reported_entity_label", sa.String(100), nullable=False),
        sa.Column("reporting_period", sa.String(20), nullable=False),
        sa.Column("period_start", sa.Date(), nullable=False),
        sa.Column("period_end", sa.Date(), nullable=False),
        sa.Column("disclosure_level", sa.String(40), nullable=False),
        sa.Column("measure_type", sa.String(40), nullable=False),
        sa.Column("geographic_scope", sa.String(30), nullable=False),
        sa.Column("units_count", sa.Integer(), nullable=False),
        sa.Column("yoy_growth_pct", sa.Numeric(6, 2), nullable=True),
        sa.Column(
            "provenance_class",
            sa.String(50),
            nullable=False,
            server_default="REAL_PUBLIC_DATA",
        ),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "disclosure_level IN ('INDIVIDUAL_MODEL', 'COMBINED_MODEL_GROUP', 'COMPANY_PORTFOLIO_TOTAL')",
            name="chk_auto_sales_disclosure_level",
        ),
        sa.CheckConstraint(
            "measure_type IN ('RETAIL_COMMERCIAL_SALES', 'CUSTOMER_DELIVERIES', 'VEHICLE_PRODUCTION')",
            name="chk_auto_sales_measure_type",
        ),
        sa.CheckConstraint(
            "geographic_scope IN ('US_DOMESTIC', 'GLOBAL_WORLDWIDE')",
            name="chk_auto_sales_geo_scope",
        ),
        sa.CheckConstraint(
            "((disclosure_level = 'INDIVIDUAL_MODEL' AND model_id IS NOT NULL) "
            "OR (disclosure_level IN ('COMBINED_MODEL_GROUP', 'COMPANY_PORTFOLIO_TOTAL') AND model_id IS NULL))",
            name="chk_auto_sales_model_id_alignment",
        ),
    )
    op.create_index(
        "ix_auto_sales_period_level",
        "automotive_sales_metrics",
        ["reporting_period", "disclosure_level"],
    )
    op.create_index(
        "ix_auto_sales_model_period",
        "automotive_sales_metrics",
        ["model_id", "reporting_period"],
    )
    op.create_index(
        "ix_auto_sales_source_id", "automotive_sales_metrics", ["source_id"]
    )

    # ── 7. Table 7: automotive_financial_metrics ──────────────────────────────
    op.create_table(
        "automotive_financial_metrics",
        sa.Column("metric_id", sa.String(100), primary_key=True, nullable=False),
        sa.Column(
            "source_id",
            sa.String(100),
            sa.ForeignKey("sources.source_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("company_name", sa.String(80), nullable=False),
        sa.Column("ticker", sa.String(10), nullable=False),
        sa.Column("fiscal_year", sa.Integer(), nullable=False),
        sa.Column("reporting_period", sa.String(20), nullable=False),
        sa.Column("disclosure_scope", sa.String(60), nullable=False),
        sa.Column("revenue_million_usd", sa.Numeric(15, 2), nullable=False),
        sa.Column("net_income_million_usd", sa.Numeric(15, 2), nullable=True),
        sa.Column(
            "ebit_or_operating_income_million_usd",
            sa.Numeric(15, 2),
            nullable=True,
        ),
        sa.Column("ebit_margin_pct", sa.Numeric(6, 2), nullable=True),
        sa.Column(
            "operating_cash_flow_million_usd", sa.Numeric(15, 2), nullable=True
        ),
        sa.Column(
            "capital_expenditures_million_usd", sa.Numeric(15, 2), nullable=True
        ),
        sa.Column(
            "cash_and_liquidity_million_usd", sa.Numeric(15, 2), nullable=True
        ),
        sa.Column("rd_expense_million_usd", sa.Numeric(15, 2), nullable=True),
        sa.Column(
            "wholesale_units_thousands", sa.Numeric(10, 1), nullable=True
        ),
        sa.Column(
            "regulatory_credits_revenue_million_usd",
            sa.Numeric(15, 2),
            nullable=True,
        ),
        sa.Column(
            "provenance_class",
            sa.String(50),
            nullable=False,
            server_default="REAL_PUBLIC_DATA",
        ),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "disclosure_scope IN ('CONSOLIDATED_COMPANY', 'SEGMENT_FORD_MODEL_E', 'SEGMENT_FORD_BLUE', 'SEGMENT_FORD_PRO')",
            name="chk_auto_fin_disclosure_scope",
        ),
        sa.CheckConstraint(
            "(regulatory_credits_revenue_million_usd IS NULL OR disclosure_scope = 'CONSOLIDATED_COMPANY')",
            name="chk_auto_fin_regulatory_credits_scope",
        ),
    )
    op.create_index(
        "ix_auto_fin_ticker_year_scope",
        "automotive_financial_metrics",
        ["ticker", "fiscal_year", "disclosure_scope"],
    )
    op.create_index(
        "ix_auto_fin_source_id", "automotive_financial_metrics", ["source_id"]
    )


def downgrade() -> None:
    # Drop new tables in reverse dependency order
    op.drop_index(
        "ix_auto_fin_source_id", table_name="automotive_financial_metrics"
    )
    op.drop_index(
        "ix_auto_fin_ticker_year_scope", table_name="automotive_financial_metrics"
    )
    op.drop_table("automotive_financial_metrics")

    op.drop_index(
        "ix_auto_sales_source_id", table_name="automotive_sales_metrics"
    )
    op.drop_index(
        "ix_auto_sales_model_period", table_name="automotive_sales_metrics"
    )
    op.drop_index(
        "ix_auto_sales_period_level", table_name="automotive_sales_metrics"
    )
    op.drop_table("automotive_sales_metrics")

    op.drop_index("ix_auto_recalls_source_id", table_name="automotive_recalls")
    op.drop_index("ix_auto_recalls_temporal", table_name="automotive_recalls")
    op.drop_index("ix_auto_recalls_campaign", table_name="automotive_recalls")
    op.drop_index("ix_auto_recalls_model_date", table_name="automotive_recalls")
    op.drop_table("automotive_recalls")

    op.drop_index(
        "ix_auto_complaints_source_id", table_name="automotive_complaints"
    )
    op.drop_index(
        "ix_auto_complaints_bracket", table_name="automotive_complaints"
    )
    op.drop_index(
        "ix_auto_complaints_temporal", table_name="automotive_complaints"
    )
    op.drop_index(
        "ix_auto_complaints_model_date", table_name="automotive_complaints"
    )
    op.drop_table("automotive_complaints")

    op.drop_index(
        "ix_auto_safety_source_id", table_name="automotive_safety_ratings"
    )
    op.drop_index(
        "ix_auto_safety_nhtsa_id", table_name="automotive_safety_ratings"
    )
    op.drop_index(
        "ix_auto_safety_model_id", table_name="automotive_safety_ratings"
    )
    op.drop_table("automotive_safety_ratings")

    op.drop_index(
        "ix_auto_epa_cfg_source_id", table_name="automotive_epa_configurations"
    )
    op.drop_index(
        "ix_auto_epa_cfg_range", table_name="automotive_epa_configurations"
    )
    op.drop_index(
        "ix_auto_epa_cfg_model_id", table_name="automotive_epa_configurations"
    )
    op.drop_table("automotive_epa_configurations")

    op.drop_index("ix_auto_models_source_id", table_name="automotive_models")
    op.drop_index("ix_auto_models_focal", table_name="automotive_models")
    op.drop_index("ix_auto_models_segment", table_name="automotive_models")
    op.drop_index("ix_auto_models_make_year", table_name="automotive_models")
    op.drop_table("automotive_models")
