"""Add decisions and decision_execution_records tables for Phase 3A.

Revision ID: 0004_add_decisions_tables
Revises: 0003_add_users_table
Create Date: 2026-09-18 23:15:00.000000
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0004_add_decisions_tables"
down_revision = "0003_add_users_table"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Create decisions table
    op.create_table(
        "decisions",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            sa.String(36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("business_question", sa.Text(), nullable=False),
        sa.Column("objective", sa.Text(), nullable=False),
        sa.Column("department", sa.String(100), nullable=False, server_default="Strategy"),
        sa.Column("priority", sa.String(50), nullable=False, server_default="medium"),
        sa.Column("context", sa.Text(), nullable=True),
        sa.Column("constraints", sa.Text(), nullable=True),
        sa.Column("status", sa.String(50), nullable=False, server_default="PENDING"),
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
    op.create_index("ix_decisions_user_id", "decisions", ["user_id"])
    op.create_index("ix_decisions_status", "decisions", ["status"])

    # 2. Create decision_execution_records table
    op.create_table(
        "decision_execution_records",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column(
            "decision_id",
            sa.String(36),
            sa.ForeignKey("decisions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("agent_name", sa.String(50), nullable=False),
        sa.Column("status", sa.String(50), nullable=False, server_default="PENDING"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("structured_output", sa.JSON(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
    )
    op.create_index(
        "ix_decision_execution_records_decision_id",
        "decision_execution_records",
        ["decision_id"],
    )
    op.create_index(
        "ix_decision_execution_records_agent_name",
        "decision_execution_records",
        ["agent_name"],
    )
    op.create_index(
        "ix_decision_execution_records_status",
        "decision_execution_records",
        ["status"],
    )


def downgrade() -> None:
    op.drop_index("ix_decision_execution_records_status", table_name="decision_execution_records")
    op.drop_index("ix_decision_execution_records_agent_name", table_name="decision_execution_records")
    op.drop_index("ix_decision_execution_records_decision_id", table_name="decision_execution_records")
    op.drop_table("decision_execution_records")

    op.drop_index("ix_decisions_status", table_name="decisions")
    op.drop_index("ix_decisions_user_id", table_name="decisions")
    op.drop_table("decisions")
