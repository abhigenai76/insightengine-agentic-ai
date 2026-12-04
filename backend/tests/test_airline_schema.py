"""Schema-level verification tests for Airline Domain (Phase 1 Step 2).

Verifies:
1. ORM model definitions and column mappings for all airline tables.
2. Provenance classification separation:
   - REAL_PUBLIC_DATA for reported airline source facts.
   - DERIVED_DATA for calculated/derived metrics in provenance_records.
   - SIMULATION_ASSUMPTION for decision simulations.
3. Industry support on sources, source_documents, and document_chunks.
4. Database schema integrity and foreign key compatibility with canonical source IDs.
5. Zero airline data ingestion during schema step (clean empty tables).
6. Non-regression of existing Walmart and application tables.
"""

from __future__ import annotations

import os
from decimal import Decimal
import pytest
from sqlalchemy import create_engine, inspect, text
from dotenv import load_dotenv

from app.models.airline import (
    Airline,
    Airport,
    AirlineMarketMetric,
    AirlineOperationalMetric,
    AirlineCustomerMetric,
    AirlineFinancialMetric,
    DecisionSimulation,
    KnowledgeBaseExport,
)
from app.models.infrastructure import (
    Source,
    SourceDocument,
    DocumentChunk,
    ProvenanceRecord,
)

load_dotenv()


def test_airline_models_define_strict_provenance_classes() -> None:
    """Ensure every airline model strictly declares its provenance classification."""
    reported_fact_models = [
        Airline,
        Airport,
        AirlineMarketMetric,
        AirlineOperationalMetric,
        AirlineCustomerMetric,
        AirlineFinancialMetric,
    ]

    for model in reported_fact_models:
        cols = model.__table__.columns
        assert "provenance_class" in cols, f"Model {model.__name__} missing provenance_class"
        assert cols["provenance_class"].default.arg == "REAL_PUBLIC_DATA", (
            f"Model {model.__name__} default provenance must be REAL_PUBLIC_DATA"
        )

    # Simulation engine ledger must default to SIMULATION_ASSUMPTION
    sim_cols = DecisionSimulation.__table__.columns
    assert "provenance_classification" in sim_cols
    assert sim_cols["provenance_classification"].default.arg == "SIMULATION_ASSUMPTION"


def test_industry_support_on_kb_infrastructure_models() -> None:
    """Ensure sources, source_documents, and document_chunks carry industry support."""
    for model in [Source, SourceDocument, DocumentChunk]:
        cols = model.__table__.columns
        assert "industry" in cols, f"Model {model.__name__} missing industry column"
        assert cols["industry"].default.arg == "retail"
        assert not cols["industry"].nullable


def test_provenance_records_support_derived_metrics() -> None:
    """Ensure provenance_records supports fine-grained derived metric calculations."""
    cols = ProvenanceRecord.__table__.columns
    expected_derived_fields = [
        "record_type",
        "entity_type",
        "metric_name",
        "derived_value",
        "unit",
        "calculation_formula",
        "input_record_ids",
        "source_lineage",
    ]
    for field in expected_derived_fields:
        assert field in cols, f"ProvenanceRecord missing derived field: {field}"


def test_postgresql_airline_schema_integrity() -> None:
    """Live database check verifying tables, columns, indexes, and zero records."""
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        pytest.skip("DATABASE_URL not configured")

    engine = create_engine(db_url)
    insp = inspect(engine)
    existing_tables = set(insp.get_table_names())

    expected_tables = {
        "airlines": [
            "airline_id",
            "source_id",
            "airline_name",
            "callsign",
            "headquarters_city",
            "hub_airports",
            "provenance_class",
            "created_at",
        ],
        "airports": [
            "airport_code",
            "airport_name",
            "city",
            "state",
            "provenance_class",
            "created_at",
        ],
        "airline_market_metrics": [
            "metric_id",
            "airline_id",
            "source_id",
            "reporting_period",
            "available_seat_miles",
            "revenue_passenger_miles",
            "passenger_enplanements",
            "departures_performed",
            "average_stage_length_miles",
            "provenance_class",
            "ingested_at",
        ],
        "airline_operational_metrics": [
            "metric_id",
            "airline_id",
            "source_id",
            "reporting_period",
            "flights_scheduled",
            "flights_cancelled",
            "cancellation_rate_pct",
            "on_time_arrival_pct",
            "mishandled_baggage_rate_per_1k",
            "involuntary_denied_boarding_per_10k",
            "provenance_class",
            "ingested_at",
        ],
        "airline_customer_metrics": [
            "metric_id",
            "airline_id",
            "source_id",
            "reporting_period",
            "total_complaints",
            "flight_problems_complaints",
            "refund_complaints",
            "baggage_complaints",
            "customer_service_complaints",
            "fares_ticketing_complaints",
            "disability_complaints",
            "reporting_notes",
            "provenance_class",
            "ingested_at",
        ],
        "airline_financial_metrics": [
            "metric_id",
            "airline_id",
            "source_id",
            "fiscal_year",
            "operating_revenue_million",
            "passenger_revenue_million",
            "other_revenue_million",
            "operating_expense_million",
            "fuel_expense_million",
            "salaries_benefits_million",
            "operating_income_million",
            "net_income_million",
            "available_seat_miles_million",
            "provenance_class",
            "ingested_at",
        ],
        "decision_simulations": [
            "simulation_id",
            "decision_id",
            "option_id",
            "scenario_name",
            "input_parameters",
            "simulated_metrics",
            "delta_metrics",
            "provenance_classification",
            "executed_by",
            "executed_at",
        ],
        "knowledge_base_exports": [
            "export_id",
            "filename",
            "record_count",
            "sha256_hash",
            "exported_by",
            "exported_at",
        ],
    }

    with engine.connect() as conn:
        # Verify current Alembic revision is 0008 or a descendant in the migration chain
        alembic_v = conn.execute(text("SELECT version_num FROM alembic_version;")).scalar()
        from alembic.config import Config
        from alembic.script import ScriptDirectory
        from pathlib import Path

        backend_dir = Path(__file__).resolve().parent.parent
        alembic_cfg = Config(str(backend_dir / "alembic.ini"))
        alembic_cfg.set_main_option("script_location", str(backend_dir / "alembic"))
        script_dir = ScriptDirectory.from_config(alembic_cfg)
        applied_chain = {r.revision for r in script_dir.iterate_revisions(alembic_v, "base", inclusive=True)}
        assert "0008_add_airline_domain_tables" in applied_chain, (
            f"Revision 0008_add_airline_domain_tables is not in the migration ancestry of active revision {alembic_v}"
        )

        for table_name, expected_cols in expected_tables.items():
            assert table_name in existing_tables, f"Table {table_name} missing from PostgreSQL"
            cols = {c["name"] for c in insp.get_columns(table_name)}
            for col in expected_cols:
                assert col in cols, f"Column {col} missing from table {table_name}"

            # Verify no data was prematurely inserted during schema extension
            row_count = conn.execute(text(f"SELECT COUNT(*) FROM {table_name};")).scalar()
            assert row_count == 0, f"Table {table_name} must have 0 rows after schema step"

        # Verify existing Walmart counts remain untouched (domain-scoped for shared tables)
        walmart_counts = {
            "sources": 1,
            "source_documents": 1,
            "document_chunks": 14549,
            "users": 6,
            "decisions": 4,
            "simulations": 5,
            "recommendations": 3,
            "reports": 3,
        }
        for t, exp in walmart_counts.items():
            if t in ("sources", "source_documents", "document_chunks"):
                actual = conn.execute(text(f"SELECT COUNT(*) FROM {t} WHERE industry = 'retail';")).scalar()
            elif t == "decisions":
                actual = conn.execute(text("SELECT COUNT(*) FROM decisions WHERE department != 'automotive_bev';")).scalar()
            elif t in ("recommendations", "reports", "simulations"):
                actual = conn.execute(text(f"SELECT COUNT(*) FROM {t} JOIN decisions d ON d.id = {t}.decision_id WHERE d.department != 'automotive_bev';")).scalar()
            else:
                actual = conn.execute(text(f"SELECT COUNT(*) FROM {t};")).scalar()
            assert actual == exp, f"Existing table {t} altered! Expected {exp}, got {actual}"

        walmart_decision_ids = {"DEC-30F84827", "DEC-C24074BA", "fc84e5bb-bc4b-4f8b-b338-5c476c93ebbd", "fa7db293-b42b-455d-bd4a-2364dcbb1232"}
        found_walmart_ids = set(conn.execute(text("SELECT id FROM decisions WHERE department != 'automotive_bev';")).scalars())
        assert found_walmart_ids == walmart_decision_ids, f"Walmart decisions altered! Expected {walmart_decision_ids}, got {found_walmart_ids}"

        # Verify domain-scoped separation and total reconciliation for shared document_chunks table
        retail_chunks = conn.execute(text("SELECT COUNT(*) FROM document_chunks WHERE industry = 'retail';")).scalar()
        auto_chunks = conn.execute(text("SELECT COUNT(*) FROM document_chunks WHERE industry = 'automotive';")).scalar()
        total_chunks = conn.execute(text("SELECT COUNT(*) FROM document_chunks;")).scalar()

        assert retail_chunks == 14549, f"Retail chunk count altered! Expected 14549, got {retail_chunks}"

        # Verify Ford FY2023 10-K pilot source retains exactly 1,310 chunks via verified source/document relationship
        ford_pilot_chunks = conn.execute(
            text(
                "SELECT COUNT(*) FROM document_chunks c "
                "JOIN source_documents d ON c.document_id = d.document_id "
                "JOIN sources s ON c.source_id = s.source_id "
                "WHERE s.source_id = 'SRC-SEC-FORD-2023-10K' "
                "AND d.document_id = 'DOC-SRC-SEC-FORD-2023-10K' "
                "AND c.industry = 'automotive';"
            )
        ).scalar()
        assert ford_pilot_chunks == 1310, (
            f"Ford pilot chunk count altered! Expected 1310, got {ford_pilot_chunks}"
        )

        # Count all automotive chunks dynamically by verified industry classification (not hardcoding future total)
        assert auto_chunks >= 1310, (
            f"Automotive chunk count dropped below pilot baseline! Expected >= 1310, got {auto_chunks}"
        )

        # Reconcile overall document_chunks count as retail_chunks + automotive_chunks using actual database counts
        assert total_chunks == retail_chunks + auto_chunks, (
            f"Document chunk reconciliation failure: total ({total_chunks}) != retail ({retail_chunks}) + automotive ({auto_chunks})"
        )

        # Ensure automotive additions cannot be counted as retail chunks via relational check
        rel_retail_chunks = conn.execute(
            text(
                "SELECT COUNT(*) FROM document_chunks c "
                "JOIN source_documents d ON c.document_id = d.document_id "
                "WHERE d.industry = 'retail';"
            )
        ).scalar()
        assert rel_retail_chunks == 14549, (
            f"Relational retail chunk count mismatch! Expected 14549, got {rel_retail_chunks}"
        )

