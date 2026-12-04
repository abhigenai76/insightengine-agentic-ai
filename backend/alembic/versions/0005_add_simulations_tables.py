"""Add simulations, simulation_inputs, and simulation_results tables for Phase 4.

Revision ID: 0005_add_simulations_tables
Revises: 0004_add_decisions_tables
Create Date: 2026-09-20 19:35:00.000000
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0005_add_simulations_tables"
down_revision = "0004_add_decisions_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Create simulations table
    op.create_table(
        "simulations",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column(
            "decision_id",
            sa.String(36),
            sa.ForeignKey("decisions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.String(36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(50), nullable=False, server_default="DRAFT"),
        sa.Column("base_currency", sa.String(10), nullable=False, server_default="USD"),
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
    op.create_index("ix_simulations_decision_id", "simulations", ["decision_id"])
    op.create_index("ix_simulations_user_id", "simulations", ["user_id"])
    op.create_index("ix_simulations_status", "simulations", ["status"])

    # 2. Create simulation_inputs table
    op.create_table(
        "simulation_inputs",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column(
            "simulation_id",
            sa.String(36),
            sa.ForeignKey("simulations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("variable_name", sa.String(100), nullable=False),
        sa.Column("baseline_value", sa.Float(), nullable=True),
        sa.Column("assumed_value", sa.Float(), nullable=False),
        sa.Column("unit", sa.String(50), nullable=False),
        sa.Column(
            "source_type",
            sa.String(50),
            nullable=False,
            server_default="SIMULATION_ASSUMPTION",
        ),
        sa.Column("rationale", sa.Text(), nullable=True),
    )
    op.create_index(
        "ix_simulation_inputs_simulation_id",
        "simulation_inputs",
        ["simulation_id"],
    )
    op.create_index(
        "ix_simulation_inputs_variable_name",
        "simulation_inputs",
        ["variable_name"],
    )

    # 3. Create simulation_results table
    op.create_table(
        "simulation_results",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column(
            "simulation_id",
            sa.String(36),
            sa.ForeignKey("simulations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("metric_name", sa.String(100), nullable=False),
        sa.Column("baseline_value", sa.Float(), nullable=True),
        sa.Column("simulated_value", sa.Float(), nullable=False),
        sa.Column("delta_value", sa.Float(), nullable=False),
        sa.Column("delta_percent", sa.Float(), nullable=True),
        sa.Column("formula", sa.Text(), nullable=False),
        sa.Column(
            "provenance",
            sa.String(50),
            nullable=False,
            server_default="DERIVED_DATA",
        ),
    )
    op.create_index(
        "ix_simulation_results_simulation_id",
        "simulation_results",
        ["simulation_id"],
    )
    op.create_index(
        "ix_simulation_results_metric_name",
        "simulation_results",
        ["metric_name"],
    )


def downgrade() -> None:
    op.drop_index("ix_simulation_results_metric_name", table_name="simulation_results")
    op.drop_index("ix_simulation_results_simulation_id", table_name="simulation_results")
    op.drop_table("simulation_results")

    op.drop_index("ix_simulation_inputs_variable_name", table_name="simulation_inputs")
    op.drop_index("ix_simulation_inputs_simulation_id", table_name="simulation_inputs")
    op.drop_table("simulation_inputs")

    op.drop_index("ix_simulations_status", table_name="simulations")
    op.drop_index("ix_simulations_user_id", table_name="simulations")
    op.drop_index("ix_simulations_decision_id", table_name="simulations")
    op.drop_table("simulations")
