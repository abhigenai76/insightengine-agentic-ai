"""Data-only correction of verified FY2023 automotive financial metrics.

Revision ID: 0010_correct_automotive_financial_metrics
Revises: 0009_add_automotive_domain_tables
Create Date: 2026-10-26 17:00:00.000000

Phase 2F.6.3:
- FIN-FORD-CONSOLIDATED-FY2023:
    operating_cash_flow_million_usd: 14917.0 -> 14918.0
    capital_expenditures_million_usd: 8235.0 -> 8236.0
- FIN-RIVN-CONSOLIDATED-FY2023:
    operating_cash_flow_million_usd: -4894.0 -> -4866.0
- FIN-TSLA-CONSOLIDATED-FY2023:
    net_income_million_usd: 14997.0 -> 14974.0 (consolidated net income)
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0010_correct_automotive_financial_metrics"
down_revision = "0009_add_automotive_domain_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Apply data-only corrections to canonical FY2023 automotive financial metric records."""
    bind = op.get_bind()
    fin_table = sa.table(
        "automotive_financial_metrics",
        sa.column("metric_id", sa.String),
        sa.column("operating_cash_flow_million_usd", sa.Numeric),
        sa.column("capital_expenditures_million_usd", sa.Numeric),
        sa.column("net_income_million_usd", sa.Numeric),
    )

    # 1. Ford Motor Company Consolidated FY2023
    row = bind.execute(
        sa.select(
            fin_table.c.metric_id,
            fin_table.c.operating_cash_flow_million_usd,
            fin_table.c.capital_expenditures_million_usd,
        ).where(fin_table.c.metric_id == "FIN-FORD-CONSOLIDATED-FY2023")
    ).fetchone()

    if row is not None:
        op_cash = float(row.operating_cash_flow_million_usd) if row.operating_cash_flow_million_usd is not None else None
        capex = float(row.capital_expenditures_million_usd) if row.capital_expenditures_million_usd is not None else None

        # Verify operating cash flow
        if op_cash == 14917.0:
            new_op_cash = 14918.0
        elif op_cash == 14918.0:
            new_op_cash = 14918.0
        else:
            raise ValueError(
                f"FIN-FORD-CONSOLIDATED-FY2023 unexpected operating_cash_flow_million_usd: {op_cash} "
                "(expected 14917.0 or 14918.0)"
            )

        # Verify capital spending
        if capex == 8235.0:
            new_capex = 8236.0
        elif capex == 8236.0:
            new_capex = 8236.0
        else:
            raise ValueError(
                f"FIN-FORD-CONSOLIDATED-FY2023 unexpected capital_expenditures_million_usd: {capex} "
                "(expected 8235.0 or 8236.0)"
            )

        if new_op_cash != op_cash or new_capex != capex:
            bind.execute(
                fin_table.update()
                .where(fin_table.c.metric_id == "FIN-FORD-CONSOLIDATED-FY2023")
                .values(
                    operating_cash_flow_million_usd=new_op_cash,
                    capital_expenditures_million_usd=new_capex,
                )
            )

    # 2. Rivian Automotive, Inc. Consolidated FY2023
    row = bind.execute(
        sa.select(
            fin_table.c.metric_id,
            fin_table.c.operating_cash_flow_million_usd,
        ).where(fin_table.c.metric_id == "FIN-RIVN-CONSOLIDATED-FY2023")
    ).fetchone()

    if row is not None:
        op_cash = float(row.operating_cash_flow_million_usd) if row.operating_cash_flow_million_usd is not None else None
        if op_cash == -4894.0:
            new_op_cash = -4866.0
        elif op_cash == -4866.0:
            new_op_cash = -4866.0
        else:
            raise ValueError(
                f"FIN-RIVN-CONSOLIDATED-FY2023 unexpected operating_cash_flow_million_usd: {op_cash} "
                "(expected -4894.0 or -4866.0)"
            )

        if new_op_cash != op_cash:
            bind.execute(
                fin_table.update()
                .where(fin_table.c.metric_id == "FIN-RIVN-CONSOLIDATED-FY2023")
                .values(operating_cash_flow_million_usd=new_op_cash)
            )

    # 3. Tesla, Inc. Consolidated FY2023
    row = bind.execute(
        sa.select(
            fin_table.c.metric_id,
            fin_table.c.net_income_million_usd,
        ).where(fin_table.c.metric_id == "FIN-TSLA-CONSOLIDATED-FY2023")
    ).fetchone()

    if row is not None:
        net_inc = float(row.net_income_million_usd) if row.net_income_million_usd is not None else None
        if net_inc == 14997.0:
            new_net_inc = 14974.0
        elif net_inc == 14974.0:
            new_net_inc = 14974.0
        else:
            raise ValueError(
                f"FIN-TSLA-CONSOLIDATED-FY2023 unexpected net_income_million_usd: {net_inc} "
                "(expected 14997.0 or 14974.0)"
            )

        if new_net_inc != net_inc:
            bind.execute(
                fin_table.update()
                .where(fin_table.c.metric_id == "FIN-TSLA-CONSOLIDATED-FY2023")
                .values(net_income_million_usd=new_net_inc)
            )


def downgrade() -> None:
    """Revert data-only corrections to previously seeded values (documenting restoration of previous discrepancies)."""
    bind = op.get_bind()
    fin_table = sa.table(
        "automotive_financial_metrics",
        sa.column("metric_id", sa.String),
        sa.column("operating_cash_flow_million_usd", sa.Numeric),
        sa.column("capital_expenditures_million_usd", sa.Numeric),
        sa.column("net_income_million_usd", sa.Numeric),
    )

    # 1. Revert Ford Consolidated FY2023
    row = bind.execute(
        sa.select(fin_table.c.metric_id).where(fin_table.c.metric_id == "FIN-FORD-CONSOLIDATED-FY2023")
    ).fetchone()
    if row is not None:
        bind.execute(
            fin_table.update()
            .where(fin_table.c.metric_id == "FIN-FORD-CONSOLIDATED-FY2023")
            .values(
                operating_cash_flow_million_usd=14917.0,
                capital_expenditures_million_usd=8235.0,
            )
        )

    # 2. Revert Rivian Consolidated FY2023
    row = bind.execute(
        sa.select(fin_table.c.metric_id).where(fin_table.c.metric_id == "FIN-RIVN-CONSOLIDATED-FY2023")
    ).fetchone()
    if row is not None:
        bind.execute(
            fin_table.update()
            .where(fin_table.c.metric_id == "FIN-RIVN-CONSOLIDATED-FY2023")
            .values(operating_cash_flow_million_usd=-4894.0)
        )

    # 3. Revert Tesla Consolidated FY2023
    row = bind.execute(
        sa.select(fin_table.c.metric_id).where(fin_table.c.metric_id == "FIN-TSLA-CONSOLIDATED-FY2023")
    ).fetchone()
    if row is not None:
        bind.execute(
            fin_table.update()
            .where(fin_table.c.metric_id == "FIN-TSLA-CONSOLIDATED-FY2023")
            .values(net_income_million_usd=14997.0)
        )
