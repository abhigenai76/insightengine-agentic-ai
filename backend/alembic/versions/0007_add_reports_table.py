"""Add reports table for Phase 6.

Revision ID: 0007_add_reports_table
Revises: 0006_add_recommendations_tables
Create Date: 2026-09-20 22:45:00.000000
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0007_add_reports_table"
down_revision = "0006_add_recommendations_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Create reports table
    op.create_table(
        "reports",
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
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("status", sa.String(50), nullable=False, server_default="COMPLETED"),
        sa.Column("report_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("pdf_path", sa.String(500), nullable=True),
        sa.Column("sections_data", sa.JSON(), nullable=True),
        sa.Column("metadata_info", sa.JSON(), nullable=True),
        sa.Column(
            "generated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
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
        sa.UniqueConstraint("decision_id", "report_version", name="uq_reports_decision_version"),
    )

    op.create_index("ix_reports_decision_id", "reports", ["decision_id"])
    op.create_index("ix_reports_user_id", "reports", ["user_id"])
    op.create_index("ix_reports_report_version", "reports", ["report_version"])
    op.create_index("ix_reports_decision_id_version", "reports", ["decision_id", "report_version"])


def downgrade() -> None:
    op.drop_index("ix_reports_decision_id_version", table_name="reports")
    op.drop_index("ix_reports_report_version", table_name="reports")
    op.drop_index("ix_reports_user_id", table_name="reports")
    op.drop_index("ix_reports_decision_id", table_name="reports")
    op.drop_table("reports")
