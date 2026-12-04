"""Make composite_score nullable and persist NULL for withheld recommendation scores.

Revision ID: 0011_make_composite_score_nullable
Revises: 0010_correct_automotive_financial_metrics
Create Date: 2026-10-27 12:15:00.000000

Phase 2F.7.4:
- Alter recommendation_options.composite_score from NOT NULL DEFAULT 0.0 to NULLABLE (sa.Float(), nullable=True).
- Controlled data migration: Replace raw numerical sentinel (0.0) with NULL for any option where
  stored metadata (financial_implications->'score_status') is explicitly 'WITHHELD'.
- Preserve all non-null scores, especially Walmart scores (e.g. 69.85, 46.00).
- Downgrade restores NOT NULL constraint after safely setting COALESCE(composite_score, 0.0)
  for any NULL withheld scores.
"""

from __future__ import annotations

import json
import sqlalchemy as sa
from alembic import op

revision = "0011_make_composite_score_nullable"
down_revision = "0010_correct_automotive_financial_metrics"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Alter column to nullable using batch_alter_table for SQLite & Postgres compatibility
    with op.batch_alter_table("recommendation_options") as batch_op:
        batch_op.alter_column(
            "composite_score",
            existing_type=sa.Float(),
            nullable=True,
            server_default=None,
        )

    # 2. Controlled data migration: Replace 0.0 sentinel with NULL where score_status == 'WITHHELD'
    bind = op.get_bind()
    options_table = sa.table(
        "recommendation_options",
        sa.column("id", sa.String),
        sa.column("composite_score", sa.Float),
        sa.column("financial_implications", sa.JSON),
    )

    rows = bind.execute(
        sa.select(
            options_table.c.id,
            options_table.c.composite_score,
            options_table.c.financial_implications,
        )
    ).fetchall()

    for row in rows:
        opt_id = row[0]
        score = row[1]
        fin_imp = row[2]

        is_withheld = False
        if isinstance(fin_imp, str):
            try:
                fin_imp = json.loads(fin_imp)
            except Exception:
                fin_imp = {}
        if isinstance(fin_imp, dict) and fin_imp.get("score_status") == "WITHHELD":
            is_withheld = True

        if is_withheld and score is not None:
            bind.execute(
                options_table.update()
                .where(options_table.c.id == opt_id)
                .values(composite_score=None)
            )


def downgrade() -> None:
    bind = op.get_bind()
    options_table = sa.table(
        "recommendation_options",
        sa.column("id", sa.String),
        sa.column("composite_score", sa.Float),
    )

    # Fallback: In downgraded schema that cannot represent NULL, withheld scores revert to 0.0
    bind.execute(
        options_table.update()
        .where(options_table.c.composite_score.is_(None))
        .values(composite_score=0.0)
    )

    with op.batch_alter_table("recommendation_options") as batch_op:
        batch_op.alter_column(
            "composite_score",
            existing_type=sa.Float(),
            nullable=False,
            server_default="0.0",
        )
