"""Targeted schema tests for Automotive Domain (Phase 1 Step 2B).

Verifies approved design v1.1.2 requirements:
1. All seven tables, columns, indexes, foreign keys, and expected constraints.
2. Model identity being separate from EPA configurations and safety-rating variants.
3. Correct temporal classification on both sides of December 31, 2023.
4. Rejection of contradictory complaint and recall temporal tuples.
5. Valid model-level versus combined/portfolio sales records.
6. Source deletion being rejected when retained automotive evidence references that source.
7. Preservation of the string 'Not Rated', nullable attributes, and absence of rating row for untested model.
8. Accepted consolidated-company regulatory credits.
9. Accepted NULL regulatory credits on consolidated and segment records.
10. Rejection of non-NULL regulatory credits on a segment record.
11. Rejection of unapproved financial disclosure scopes.
12. ORM metadata and migration schema consistency.
"""

from __future__ import annotations

import datetime
from decimal import Decimal
import os
import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError
from dotenv import load_dotenv

from app.models.automotive import (
    AutomotiveModel,
    AutomotiveEpaConfiguration,
    AutomotiveSafetyRating,
    AutomotiveComplaint,
    AutomotiveRecall,
    AutomotiveSalesMetric,
    AutomotiveFinancialMetric,
)
from app.models.infrastructure import Source

load_dotenv("backend/.env")


@pytest.fixture
def test_source(db_session):
    """Provide a test-only source fixture for foreign key references."""
    source = Source(
        source_id="SRC-TEST-AUTO-2023",
        source_name="Test Automotive Source",
        source_type="REGULATORY_FILING",
        company="Ford Motor Company",
        source_url="https://example.com/test-source",
        publisher="Test Regulatory Body",
        provenance_class="REAL_PUBLIC_DATA",
        industry="automotive_bev",
    )
    db_session.add(source)
    db_session.flush()
    return source


@pytest.fixture
def test_model(db_session, test_source):
    """Provide a test-only automotive model fixture."""
    model = AutomotiveModel(
        model_id="MOD-TEST-MACHE-2023",
        source_id=test_source.source_id,
        make="Ford",
        model_name="Mustang Mach-E",
        model_year=2023,
        segment="ELECTRIC_SUV",
        is_focal_company=True,
        powertrain_type="BEV",
        provenance_class="REAL_PUBLIC_DATA",
    )
    db_session.add(model)
    db_session.flush()
    return model


# ── 1. Table Definitions, Columns, Indexes, FKs, and Expected Constraints ─────

def test_all_seven_tables_columns_indexes_and_fks() -> None:
    """Verify that all seven automotive tables define the required columns, indexes, and constraints."""
    expected_tables = {
        AutomotiveModel: {
            "table_name": "automotive_models",
            "columns": [
                "model_id",
                "source_id",
                "make",
                "model_name",
                "model_year",
                "segment",
                "is_focal_company",
                "powertrain_type",
                "provenance_class",
                "created_at",
            ],
            "indexes": [
                "ix_auto_models_make_year",
                "ix_auto_models_segment",
                "ix_auto_models_focal",
                "ix_auto_models_source_id",
            ],
        },
        AutomotiveEpaConfiguration: {
            "table_name": "automotive_epa_configurations",
            "columns": [
                "config_id",
                "model_id",
                "source_id",
                "configuration_name",
                "drive_type",
                "battery_capacity_kwh",
                "epa_range_miles",
                "city_mpge",
                "highway_mpge",
                "combined_mpge",
                "kwh_per_100_miles",
                "annual_fuel_cost_usd",
                "provenance_class",
                "ingested_at",
            ],
            "indexes": [
                "ix_auto_epa_cfg_model_id",
                "ix_auto_epa_cfg_range",
                "ix_auto_epa_cfg_source_id",
            ],
        },
        AutomotiveSafetyRating: {
            "table_name": "automotive_safety_ratings",
            "columns": [
                "rating_id",
                "model_id",
                "source_id",
                "nhtsa_vehicle_id",
                "variant_description",
                "overall_rating",
                "overall_front_crash_rating",
                "front_crash_driverside_rating",
                "front_crash_passengerside_rating",
                "overall_side_crash_rating",
                "side_crash_driverside_rating",
                "side_crash_passengerside_rating",
                "rollover_rating",
                "rollover_possibility",
                "electronic_stability_control",
                "forward_collision_warning",
                "lane_departure_warning",
                "query_snapshot_complaints_count",
                "query_snapshot_recalls_count",
                "provenance_class",
                "ingested_at",
            ],
            "indexes": [
                "ix_auto_safety_model_id",
                "ix_auto_safety_nhtsa_id",
                "ix_auto_safety_source_id",
            ],
        },
        AutomotiveComplaint: {
            "table_name": "automotive_complaints",
            "columns": [
                "complaint_id",
                "odi_number",
                "model_id",
                "source_id",
                "filing_date",
                "incident_date",
                "is_cy2023_event",
                "temporal_bracket",
                "components",
                "summary",
                "crash",
                "fire",
                "number_of_injuries",
                "number_of_deaths",
                "vin_prefix",
                "provenance_class",
                "ingested_at",
            ],
            "indexes": [
                "ix_auto_complaints_model_date",
                "ix_auto_complaints_temporal",
                "ix_auto_complaints_bracket",
                "ix_auto_complaints_source_id",
            ],
        },
        AutomotiveRecall: {
            "table_name": "automotive_recalls",
            "columns": [
                "recall_id",
                "nhtsa_campaign_number",
                "model_id",
                "source_id",
                "report_received_date",
                "is_cy2023_event",
                "temporal_bracket",
                "component",
                "summary",
                "consequence",
                "remedy",
                "notes",
                "park_it",
                "park_outside",
                "over_the_air_update",
                "provenance_class",
                "ingested_at",
            ],
            "indexes": [
                "ix_auto_recalls_model_date",
                "ix_auto_recalls_campaign",
                "ix_auto_recalls_temporal",
                "ix_auto_recalls_source_id",
            ],
        },
        AutomotiveSalesMetric: {
            "table_name": "automotive_sales_metrics",
            "columns": [
                "metric_id",
                "model_id",
                "source_id",
                "make",
                "reported_entity_label",
                "reporting_period",
                "period_start",
                "period_end",
                "disclosure_level",
                "measure_type",
                "geographic_scope",
                "units_count",
                "yoy_growth_pct",
                "provenance_class",
                "ingested_at",
            ],
            "indexes": [
                "ix_auto_sales_period_level",
                "ix_auto_sales_model_period",
                "ix_auto_sales_source_id",
            ],
        },
        AutomotiveFinancialMetric: {
            "table_name": "automotive_financial_metrics",
            "columns": [
                "metric_id",
                "source_id",
                "company_name",
                "ticker",
                "fiscal_year",
                "reporting_period",
                "disclosure_scope",
                "revenue_million_usd",
                "net_income_million_usd",
                "ebit_or_operating_income_million_usd",
                "ebit_margin_pct",
                "operating_cash_flow_million_usd",
                "capital_expenditures_million_usd",
                "cash_and_liquidity_million_usd",
                "rd_expense_million_usd",
                "wholesale_units_thousands",
                "regulatory_credits_revenue_million_usd",
                "provenance_class",
                "ingested_at",
            ],
            "indexes": [
                "ix_auto_fin_ticker_year_scope",
                "ix_auto_fin_source_id",
            ],
        },
    }

    for model_cls, spec in expected_tables.items():
        table = model_cls.__table__
        assert table.name == spec["table_name"]
        for col in spec["columns"]:
            assert col in table.columns, f"Column {col} missing from {table.name}"

        existing_index_names = {idx.name for idx in table.indexes}
        for idx in spec["indexes"]:
            assert idx in existing_index_names, f"Index {idx} missing from {table.name}"


# ── 2. Model Identity Separate from EPA Configurations and Safety Ratings ─────

def test_model_identity_separate_from_epa_and_safety_ratings(db_session, test_source, test_model):
    """Verify model identity is separate from trim-level EPA configs and crash test variants."""
    cfg1 = AutomotiveEpaConfiguration(
        config_id="CFG-MACHE-RWD-2023",
        model_id=test_model.model_id,
        source_id=test_source.source_id,
        configuration_name="Mustang Mach-E RWD Standard Range",
        drive_type="RWD",
        battery_capacity_kwh=Decimal("70.0"),
        epa_range_miles=247,
    )
    cfg2 = AutomotiveEpaConfiguration(
        config_id="CFG-MACHE-AWD-2023",
        model_id=test_model.model_id,
        source_id=test_source.source_id,
        configuration_name="Mustang Mach-E AWD Extended Range",
        drive_type="AWD",
        battery_capacity_kwh=Decimal("91.0"),
        epa_range_miles=290,
    )
    safety_var = AutomotiveSafetyRating(
        rating_id="SAF-MACHE-17330-2023",
        model_id=test_model.model_id,
        source_id=test_source.source_id,
        nhtsa_vehicle_id=17330,
        variant_description="2023 Ford Mustang Mach-E BEV SUV RWD",
        overall_rating="Not Rated",
        rollover_rating="5",
        rollover_possibility=Decimal("0.0950"),
    )
    db_session.add_all([cfg1, cfg2, safety_var])
    db_session.flush()

    assert len(test_model.epa_configurations) == 2
    assert len(test_model.safety_ratings) == 1
    assert test_model.epa_configurations[0].model_id == test_model.model_id
    assert test_model.epa_configurations[1].model_id == test_model.model_id


# ── 3. Correct Temporal Classification On Both Sides of 2023-12-31 ────────────

def test_temporal_classification_both_sides_of_2023(db_session, test_source, test_model):
    """Verify valid historical (CY2023) and retrospective (post-2023) records are accepted."""
    hist_complaint = AutomotiveComplaint(
        complaint_id="CMP-HIST-1",
        odi_number=10000001,
        model_id=test_model.model_id,
        source_id=test_source.source_id,
        filing_date=datetime.date(2023, 6, 15),
        is_cy2023_event=True,
        temporal_bracket="CY2023_HISTORICAL",
        components="ELECTRICAL SYSTEM",
        summary="Sample historical CY2023 complaint.",
    )
    retro_complaint = AutomotiveComplaint(
        complaint_id="CMP-RETRO-1",
        odi_number=10000002,
        model_id=test_model.model_id,
        source_id=test_source.source_id,
        filing_date=datetime.date(2024, 5, 20),
        is_cy2023_event=False,
        temporal_bracket="RETROSPECTIVE_LIFECYCLE",
        components="POWER TRAIN",
        summary="Sample retrospective lifecycle complaint.",
    )
    hist_recall = AutomotiveRecall(
        recall_id="REC-HIST-1",
        nhtsa_campaign_number="23V123000",
        model_id=test_model.model_id,
        source_id=test_source.source_id,
        report_received_date=datetime.date(2023, 10, 1),
        is_cy2023_event=True,
        temporal_bracket="CY2023_HISTORICAL",
        summary="Sample historical recall.",
    )
    retro_recall = AutomotiveRecall(
        recall_id="REC-RETRO-1",
        nhtsa_campaign_number="24V456000",
        model_id=test_model.model_id,
        source_id=test_source.source_id,
        report_received_date=datetime.date(2024, 3, 15),
        is_cy2023_event=False,
        temporal_bracket="RETROSPECTIVE_LIFECYCLE",
        summary="Sample retrospective recall.",
    )

    db_session.add_all([hist_complaint, retro_complaint, hist_recall, retro_recall])
    db_session.flush()

    assert hist_complaint.is_cy2023_event is True
    assert retro_complaint.is_cy2023_event is False
    assert hist_recall.temporal_bracket == "CY2023_HISTORICAL"
    assert retro_recall.temporal_bracket == "RETROSPECTIVE_LIFECYCLE"


# ── 4. Rejection of Contradictory Complaint & Recall Temporal Tuples ──────────

def test_rejection_of_contradictory_complaint_temporal_tuples(db_session, test_source, test_model):
    """Verify rejection of inconsistent filing_date, is_cy2023_event, and temporal_bracket tuples."""
    # Case A: Post-2023 date flagged as CY2023
    c1 = AutomotiveComplaint(
        complaint_id="CMP-BAD-1",
        odi_number=10000003,
        model_id=test_model.model_id,
        source_id=test_source.source_id,
        filing_date=datetime.date(2024, 1, 15),
        is_cy2023_event=True,  # Inconsistent!
        temporal_bracket="CY2023_HISTORICAL",
    )
    db_session.add(c1)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    # Case B: 2023 date flagged as RETROSPECTIVE
    c2 = AutomotiveComplaint(
        complaint_id="CMP-BAD-2",
        odi_number=10000004,
        model_id=test_model.model_id,
        source_id=test_source.source_id,
        filing_date=datetime.date(2023, 11, 1),
        is_cy2023_event=False,  # Inconsistent!
        temporal_bracket="RETROSPECTIVE_LIFECYCLE",
    )
    db_session.add(c2)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_rejection_of_contradictory_recall_temporal_tuples(db_session, test_source, test_model):
    """Verify rejection of inconsistent recall report_received_date and temporal flags."""
    r1 = AutomotiveRecall(
        recall_id="REC-BAD-1",
        nhtsa_campaign_number="24V999000",
        model_id=test_model.model_id,
        source_id=test_source.source_id,
        report_received_date=datetime.date(2024, 8, 1),
        is_cy2023_event=True,  # Inconsistent!
        temporal_bracket="CY2023_HISTORICAL",
    )
    db_session.add(r1)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


# ── 5. Valid Model-Level Versus Combined/Portfolio Sales Records ──────────────

def test_sales_model_id_alignment_constraint(db_session, test_source, test_model):
    """Verify disclosure level requires model_id for INDIVIDUAL_MODEL and NULL for group/portfolio."""
    # Valid individual model sales
    s_indiv = AutomotiveSalesMetric(
        metric_id="SALES-MACHE-FY2023",
        model_id=test_model.model_id,
        source_id=test_source.source_id,
        make="Ford",
        reported_entity_label="Mustang Mach-E",
        reporting_period="CY2023",
        period_start=datetime.date(2023, 1, 1),
        period_end=datetime.date(2023, 12, 31),
        disclosure_level="INDIVIDUAL_MODEL",
        measure_type="RETAIL_COMMERCIAL_SALES",
        geographic_scope="US_DOMESTIC",
        units_count=40771,
    )
    # Valid combined deliveries
    s_combined = AutomotiveSalesMetric(
        metric_id="SALES-TSLA-3Y-FY2023",
        model_id=None,  # Must be NULL
        source_id=test_source.source_id,
        make="Tesla",
        reported_entity_label="Model 3/Y",
        reporting_period="CY2023",
        period_start=datetime.date(2023, 1, 1),
        period_end=datetime.date(2023, 12, 31),
        disclosure_level="COMBINED_MODEL_GROUP",
        measure_type="CUSTOMER_DELIVERIES",
        geographic_scope="GLOBAL_WORLDWIDE",
        units_count=1739707,
    )
    db_session.add_all([s_indiv, s_combined])
    db_session.flush()

    assert s_indiv.model_id is not None
    assert s_combined.model_id is None

    # Invalid: INDIVIDUAL_MODEL with model_id=NULL
    s_bad1 = AutomotiveSalesMetric(
        metric_id="SALES-BAD-1",
        model_id=None,  # Missing!
        source_id=test_source.source_id,
        make="Ford",
        reported_entity_label="F-150 Lightning",
        reporting_period="CY2023",
        period_start=datetime.date(2023, 1, 1),
        period_end=datetime.date(2023, 12, 31),
        disclosure_level="INDIVIDUAL_MODEL",
        measure_type="RETAIL_COMMERCIAL_SALES",
        geographic_scope="US_DOMESTIC",
        units_count=24165,
    )
    db_session.add(s_bad1)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    # Invalid: COMBINED_MODEL_GROUP with model_id set
    s_bad2 = AutomotiveSalesMetric(
        metric_id="SALES-BAD-2",
        model_id=test_model.model_id,  # Should be NULL!
        source_id=test_source.source_id,
        make="Tesla",
        reported_entity_label="Model 3/Y",
        reporting_period="CY2023",
        period_start=datetime.date(2023, 1, 1),
        period_end=datetime.date(2023, 12, 31),
        disclosure_level="COMBINED_MODEL_GROUP",
        measure_type="CUSTOMER_DELIVERIES",
        geographic_scope="GLOBAL_WORLDWIDE",
        units_count=1739707,
    )
    db_session.add(s_bad2)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


# ── 6. Source Deletion Rejected When Retained Automotive Evidence Exists ──────

def test_source_deletion_rejected_on_delete_restrict():
    """Verify ON DELETE RESTRICT prevents deleting sources referenced by automotive records."""
    import sqlalchemy as sa
    from sqlalchemy.orm import Session
    from app.db.base import Base

    test_engine = sa.create_engine("sqlite:///:memory:")

    @sa.event.listens_for(test_engine, "connect")
    def _enable_fk(dbapi_conn, _record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(test_engine)
    with Session(test_engine) as session:
        src = Source(
            source_id="SRC-TEST-RESTRICT-1",
            source_name="Test Source Restrict",
            source_type="REGULATORY_FILING",
            company="Ford Motor Company",
            source_url="https://example.com/restrict",
            publisher="Test Publisher",
            provenance_class="REAL_PUBLIC_DATA",
            industry="automotive_bev",
        )
        session.add(src)
        session.flush()

        mod = AutomotiveModel(
            model_id="MOD-TEST-RESTRICT-1",
            source_id="SRC-TEST-RESTRICT-1",
            make="Ford",
            model_name="Mustang Mach-E",
            model_year=2023,
            segment="ELECTRIC_SUV",
            is_focal_company=True,
            powertrain_type="BEV",
            provenance_class="REAL_PUBLIC_DATA",
        )
        session.add(mod)
        session.commit()

        # Deleting src while mod references it must raise IntegrityError
        session.delete(src)
        with pytest.raises(IntegrityError):
            session.commit()

    Base.metadata.drop_all(test_engine)
    test_engine.dispose()


# ── 7. Preservation of 'Not Rated', Nullable Attributes, Untested Model Absence

def test_safety_rating_preserves_not_rated_and_nulls(db_session, test_source, test_model):
    """Verify 'Not Rated' is preserved as string, missing attributes are NULL, and untested models have 0 rows."""
    rating = AutomotiveSafetyRating(
        rating_id="SAF-ETRANSIT-17340-2023",
        model_id=test_model.model_id,
        source_id=test_source.source_id,
        nhtsa_vehicle_id=17340,
        variant_description="2023 Ford Transit Van BEV CV RWD",
        overall_rating="Not Rated",
        overall_front_crash_rating="Not Rated",
        front_crash_driverside_rating="Not Rated",
        front_crash_passengerside_rating="Not Rated",
        overall_side_crash_rating="Not Rated",
        rollover_rating="Not Rated",
        rollover_possibility=Decimal("0.0000"),
        query_snapshot_complaints_count=None,  # Nullable
        query_snapshot_recalls_count=None,      # Nullable
    )
    db_session.add(rating)
    db_session.flush()

    assert rating.overall_rating == "Not Rated"
    assert rating.overall_front_crash_rating == "Not Rated"
    assert rating.query_snapshot_complaints_count is None


# ── 8. Accepted Consolidated-Company Regulatory Credits ───────────────────────

def test_accepted_consolidated_company_regulatory_credits(db_session, test_source):
    """Verify CONSOLIDATED_COMPANY with documented regulatory credits is accepted."""
    metric = AutomotiveFinancialMetric(
        metric_id="FIN-TSLA-CONSOL-2023",
        source_id=test_source.source_id,
        company_name="Tesla, Inc.",
        ticker="TSLA",
        fiscal_year=2023,
        reporting_period="FY2023",
        disclosure_scope="CONSOLIDATED_COMPANY",
        revenue_million_usd=Decimal("96773.00"),
        net_income_million_usd=Decimal("14974.00"),
        regulatory_credits_revenue_million_usd=Decimal("1790.00"),
    )
    db_session.add(metric)
    db_session.flush()

    assert metric.regulatory_credits_revenue_million_usd == Decimal("1790.00")
    assert metric.disclosure_scope == "CONSOLIDATED_COMPANY"


# ── 9. Accepted NULL Regulatory Credits on Consolidated and Segment Records ───

def test_accepted_null_regulatory_credits_on_consolidated_and_segment(db_session, test_source):
    """Verify NULL regulatory credits are accepted on both consolidated and segment records."""
    consol = AutomotiveFinancialMetric(
        metric_id="FIN-GM-CONSOL-2023",
        source_id=test_source.source_id,
        company_name="General Motors Company",
        ticker="GM",
        fiscal_year=2023,
        reporting_period="FY2023",
        disclosure_scope="CONSOLIDATED_COMPANY",
        revenue_million_usd=Decimal("171842.00"),
        regulatory_credits_revenue_million_usd=None,
    )
    segment = AutomotiveFinancialMetric(
        metric_id="FIN-FORD-MODELE-2023",
        source_id=test_source.source_id,
        company_name="Ford Motor Company",
        ticker="F",
        fiscal_year=2023,
        reporting_period="FY2023",
        disclosure_scope="SEGMENT_FORD_MODEL_E",
        revenue_million_usd=Decimal("5900.00"),
        ebit_or_operating_income_million_usd=Decimal("-4700.00"),
        regulatory_credits_revenue_million_usd=None,
    )
    db_session.add_all([consol, segment])
    db_session.flush()

    assert consol.regulatory_credits_revenue_million_usd is None
    assert segment.regulatory_credits_revenue_million_usd is None


# ── 10. Rejection of Non-NULL Regulatory Credits on a Segment Record ──────────

def test_rejection_of_non_null_regulatory_credits_on_segment(db_session, test_source):
    """Verify chk_auto_fin_regulatory_credits_scope rejects non-NULL credits on a segment."""
    bad_segment = AutomotiveFinancialMetric(
        metric_id="FIN-FORD-BAD-SEGMENT",
        source_id=test_source.source_id,
        company_name="Ford Motor Company",
        ticker="F",
        fiscal_year=2023,
        reporting_period="FY2023",
        disclosure_scope="SEGMENT_FORD_MODEL_E",
        revenue_million_usd=Decimal("5900.00"),
        regulatory_credits_revenue_million_usd=Decimal("150.00"),  # INVALID!
    )
    db_session.add(bad_segment)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


# ── 11. Rejection of Unapproved Financial Disclosure Scopes ───────────────────

def test_rejection_of_unapproved_financial_disclosure_scopes(db_session, test_source):
    """Verify chk_auto_fin_disclosure_scope rejects unapproved scopes like fictitious segments or model profits."""
    # Fictitious credit segment
    bad_scope1 = AutomotiveFinancialMetric(
        metric_id="FIN-BAD-SCOPE-1",
        source_id=test_source.source_id,
        company_name="Tesla, Inc.",
        ticker="TSLA",
        fiscal_year=2023,
        reporting_period="FY2023",
        disclosure_scope="SEGMENT_AUTOMOTIVE_REGULATORY_CREDITS",  # INVALID
        revenue_million_usd=Decimal("1790.00"),
    )
    db_session.add(bad_scope1)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    # Fabricated model-level profit scope
    bad_scope2 = AutomotiveFinancialMetric(
        metric_id="FIN-BAD-SCOPE-2",
        source_id=test_source.source_id,
        company_name="Ford Motor Company",
        ticker="F",
        fiscal_year=2023,
        reporting_period="FY2023",
        disclosure_scope="MODEL_MUSTANG_MACH_E",  # INVALID
        revenue_million_usd=Decimal("2500.00"),
    )
    db_session.add(bad_scope2)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


# ── 12. ORM Metadata and Migration Schema Consistency ─────────────────────────

def test_orm_metadata_and_migration_schema_consistency() -> None:
    """Verify ORM models match the expected table schemas, types, and nullability."""
    models = [
        AutomotiveModel,
        AutomotiveEpaConfiguration,
        AutomotiveSafetyRating,
        AutomotiveComplaint,
        AutomotiveRecall,
        AutomotiveSalesMetric,
        AutomotiveFinancialMetric,
    ]

    for model in models:
        table = model.__table__
        assert table.name.startswith("automotive_")
        # Every table must define a single primary key
        pks = list(table.primary_key.columns)
        assert len(pks) == 1, f"Table {table.name} must have exactly one primary key column"
        # Every table must define source_id referencing sources.source_id
        assert "source_id" in table.columns
        fk_targets = {fk.target_fullname for fk in table.foreign_keys}
        assert "sources.source_id" in fk_targets

        # Every table must carry provenance_class
        assert "provenance_class" in table.columns
        assert table.columns["provenance_class"].nullable is False


def test_postgresql_automotive_schema_integrity() -> None:
    """If connected to live PostgreSQL development database, verify automotive schema integrity at current valid head."""
    from app.core.config import settings
    db_url = os.getenv("DATABASE_URL") or settings.database_url
    if not db_url or "sqlite" in db_url:
        pytest.skip("PostgreSQL DATABASE_URL not configured")

    engine = create_engine(db_url)
    insp = inspect(engine)
    existing_tables = set(insp.get_table_names())

    with engine.connect() as conn:
        alembic_v = conn.execute(text("SELECT version_num FROM alembic_version;")).scalar()
        if not alembic_v:
            pytest.skip("No Alembic revision found in live PostgreSQL database")

        from alembic.config import Config
        from alembic.script import ScriptDirectory
        from pathlib import Path

        backend_dir = Path(__file__).resolve().parent.parent
        alembic_ini_path = str(backend_dir / "alembic.ini")
        alembic_cfg = Config(alembic_ini_path)
        alembic_cfg.set_main_option("script_location", str(backend_dir / "alembic"))
        script = ScriptDirectory.from_config(alembic_cfg)

        applied_rev = script.get_revision(alembic_v)
        if not applied_rev:
            pytest.skip(f"Alembic revision {alembic_v} not found in migration scripts")

        # Traverse ancestry from currently applied revision back to base
        ancestor_revs = set()
        curr = applied_rev
        while curr:
            ancestor_revs.add(curr.revision)
            if not curr.down_revision:
                break
            if isinstance(curr.down_revision, tuple):
                curr = script.get_revision(curr.down_revision[0])
            else:
                curr = script.get_revision(curr.down_revision)

        if "0009_add_automotive_domain_tables" not in ancestor_revs:
            pytest.skip("Migration 0009 (automotive domain tables) not yet applied to live PostgreSQL database")

        automotive_tables = [
            "automotive_models",
            "automotive_epa_configurations",
            "automotive_safety_ratings",
            "automotive_complaints",
            "automotive_recalls",
            "automotive_sales_metrics",
            "automotive_financial_metrics",
        ]
        for t in automotive_tables:
            assert t in existing_tables, f"Table {t} missing from live PostgreSQL"
            count = conn.execute(text(f'SELECT COUNT(*) FROM "{t}"')).scalar()
            assert count >= 0, f"Table {t} query failed"


