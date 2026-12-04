"""Add recommendations tables for Phase 5.

Revision ID: 0006_add_recommendations_tables
Revises: 0005_add_simulations_tables
Create Date: 2026-09-20 19:50:00.000000
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0006_add_recommendations_tables"
down_revision = "0005_add_simulations_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Create recommendations table
    op.create_table(
        "recommendations",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column(
            "decision_id",
            sa.String(36),
            sa.ForeignKey("decisions.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column(
            "user_id",
            sa.String(36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("recommended_option_id", sa.String(36), nullable=True),
        sa.Column("recommendation_summary", sa.Text(), nullable=False),
        sa.Column("methodology_version", sa.String(50), nullable=False, server_default="1.0.0-deterministic"),
        sa.Column("confidence_level", sa.String(50), nullable=False, server_default="PRELIMINARY_EVIDENCE_LIMITED"),
        sa.Column("confidence_score", sa.Float(), nullable=False, server_default="35.0"),
        sa.Column("evidence_coverage_pct", sa.Float(), nullable=False, server_default="25.0"),
        sa.Column("supporting_factors", sa.JSON(), nullable=False),
        sa.Column("counterarguments", sa.JSON(), nullable=False),
        sa.Column("assumptions", sa.JSON(), nullable=False),
        sa.Column("evidence_gaps", sa.JSON(), nullable=False),
        sa.Column("uncertainties", sa.JSON(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_recommendations_decision_id", "recommendations", ["decision_id"])
    op.create_index("ix_recommendations_user_id", "recommendations", ["user_id"])

    # 2. Create recommendation_options table
    op.create_table(
        "recommendation_options",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column(
            "recommendation_id",
            sa.String(36),
            sa.ForeignKey("recommendations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("option_id", sa.String(50), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("is_recommended", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("rank", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("composite_score", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("required_actions", sa.JSON(), nullable=False),
        sa.Column("financial_implications", sa.JSON(), nullable=False),
        sa.Column("customer_implications", sa.Text(), nullable=True),
        sa.Column("market_implications", sa.Text(), nullable=True),
        sa.Column("competitor_implications", sa.Text(), nullable=True),
        sa.Column("operational_risks", sa.JSON(), nullable=False),
        sa.Column("assumptions", sa.JSON(), nullable=False),
        sa.Column("evidence_gaps", sa.JSON(), nullable=False),
        sa.Column("simulation_reference", sa.JSON(), nullable=True),
    )
    op.create_index("ix_recommendation_options_recommendation_id", "recommendation_options", ["recommendation_id"])
    op.create_index("ix_recommendation_options_is_recommended", "recommendation_options", ["is_recommended"])
    op.create_index("ix_recommendation_options_rank", "recommendation_options", ["rank"])

    # 3. Create recommendation_criterion_results table
    op.create_table(
        "recommendation_criterion_results",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column(
            "option_id",
            sa.String(36),
            sa.ForeignKey("recommendation_options.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("criterion_name", sa.String(100), nullable=False),
        sa.Column("weight", sa.Float(), nullable=False),
        sa.Column("raw_score", sa.Float(), nullable=False),
        sa.Column("weighted_score", sa.Float(), nullable=False),
        sa.Column("calculation", sa.Text(), nullable=False),
        sa.Column("input_evidence", sa.Text(), nullable=False),
        sa.Column("provenance", sa.String(50), nullable=False, server_default="DERIVED_DATA"),
    )
    op.create_index("ix_recommendation_criterion_results_option_id", "recommendation_criterion_results", ["option_id"])
    op.create_index("ix_recommendation_criterion_results_criterion_name", "recommendation_criterion_results", ["criterion_name"])

    # 4. Create recommendation_risks table
    op.create_table(
        "recommendation_risks",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column(
            "recommendation_id",
            sa.String(36),
            sa.ForeignKey("recommendations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("risk_id", sa.String(50), nullable=False),
        sa.Column("category", sa.String(50), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("severity", sa.String(50), nullable=False),
        sa.Column("evidence", sa.Text(), nullable=False),
        sa.Column("mitigation", sa.Text(), nullable=False),
        sa.Column("evidence_gap", sa.Text(), nullable=True),
    )
    op.create_index("ix_recommendation_risks_recommendation_id", "recommendation_risks", ["recommendation_id"])
    op.create_index("ix_recommendation_risks_category", "recommendation_risks", ["category"])
    op.create_index("ix_recommendation_risks_severity", "recommendation_risks", ["severity"])

    # 5. Create recommendation_evidence table
    op.create_table(
        "recommendation_evidence",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column(
            "recommendation_id",
            sa.String(36),
            sa.ForeignKey("recommendations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("chunk_id", sa.String(120), nullable=True),
        sa.Column("source_id", sa.String(100), nullable=False),
        sa.Column("citation", sa.Text(), nullable=False),
        sa.Column("domain", sa.String(50), nullable=False),
        sa.Column("provenance_class", sa.String(50), nullable=False, server_default="REAL_PUBLIC_DATA"),
        sa.Column("relevance_note", sa.Text(), nullable=True),
    )
    op.create_index("ix_recommendation_evidence_recommendation_id", "recommendation_evidence", ["recommendation_id"])


def downgrade() -> None:
    op.drop_index("ix_recommendation_evidence_recommendation_id", table_name="recommendation_evidence")
    op.drop_table("recommendation_evidence")

    op.drop_index("ix_recommendation_risks_severity", table_name="recommendation_risks")
    op.drop_index("ix_recommendation_risks_category", table_name="recommendation_risks")
    op.drop_index("ix_recommendation_risks_recommendation_id", table_name="recommendation_risks")
    op.drop_table("recommendation_risks")

    op.drop_index("ix_recommendation_criterion_results_criterion_name", table_name="recommendation_criterion_results")
    op.drop_index("ix_recommendation_criterion_results_option_id", table_name="recommendation_criterion_results")
    op.drop_table("recommendation_criterion_results")

    op.drop_index("ix_recommendation_options_rank", table_name="recommendation_options")
    op.drop_index("ix_recommendation_options_is_recommended", table_name="recommendation_options")
    op.drop_index("ix_recommendation_options_recommendation_id", table_name="recommendation_options")
    op.drop_table("recommendation_options")

    op.drop_index("ix_recommendations_user_id", table_name="recommendations")
    op.drop_index("ix_recommendations_decision_id", table_name="recommendations")
    op.drop_table("recommendations")
