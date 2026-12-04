"""Post-Ingestion Data Integrity and Verification Tests for Automotive Domain.

Phase 1 Step 2C:
Validates the populated PostgreSQL development database for:
- 26 canonical sources and 26 source documents (industry='automotive')
- 6 verified vehicle models (3 Ford focal, 3 competitor non-focal)
- 21 certified EPA configurations (correctly absent for commercial vans)
- 6 NHTSA NCAP safety rating rows (preserving 'Not Rated' string)
- 1,611 NHTSA complaints (646 CY2023_HISTORICAL, 965 RETROSPECTIVE_LIFECYCLE)
- 36 NHTSA safety recalls (11 CY2023_HISTORICAL, 25 RETROSPECTIVE_LIFECYCLE)
- 22 disclosed sales metrics (strictly enforcing disclosure_level alignment)
- 7 audited SEC financial metrics (strictly enforcing regulatory credits scope)
- IngestionRun audit record
"""

from __future__ import annotations

import datetime
from decimal import Decimal
import json
from pathlib import Path
import pytest
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.ingestion.processors.automotive import AutomotiveDataProcessor, MANIFEST_PATH
from app.models.automotive import (
    AutomotiveComplaint,
    AutomotiveEpaConfiguration,
    AutomotiveFinancialMetric,
    AutomotiveModel,
    AutomotiveRecall,
    AutomotiveSafetyRating,
    AutomotiveSalesMetric,
)
from app.models.infrastructure import IngestionRun, Source, SourceDocument


@pytest.fixture(scope="module")
def db_session():
    """Module-scoped database session against development database."""
    engine = create_engine(settings.database_url)
    with Session(engine) as session:
        yield session


def test_manifest_files_and_hashes_intact():
    """Verify all 26 automotive source files match their manifest SHA-256 and byte sizes."""
    processor = AutomotiveDataProcessor()
    sources = processor.load_and_verify_manifest()
    assert len(sources) == 26


def test_registered_sources_and_documents(db_session: Session):
    """Verify all 26 canonical sources and source_documents exist with correct metadata."""
    sources = db_session.execute(
        select(Source).where(Source.industry == "automotive")
    ).scalars().all()
    assert len(sources) == 26, f"Expected 26 automotive sources, found {len(sources)}"

    docs = db_session.execute(
        select(SourceDocument).where(SourceDocument.industry == "automotive")
    ).scalars().all()
    assert len(docs) == 26, f"Expected 26 automotive source documents, found {len(docs)}"

    for s in sources:
        assert s.provenance_class == "REAL_PUBLIC_DATA"
        assert s.status == "INGESTED"
        assert s.source_url.startswith("http")

    for d in docs:
        assert d.provenance_class == "REAL_PUBLIC_DATA"
        assert len(d.raw_file_sha256) == 64


def test_automotive_models_integrity(db_session: Session):
    """Verify the 6 verified vehicle models and focal company flags."""
    models = db_session.execute(
        select(AutomotiveModel).order_by(AutomotiveModel.model_id)
    ).scalars().all()
    assert len(models) == 6, f"Expected 6 models, found {len(models)}"

    model_dict = {m.model_id: m for m in models}

    # Ford models (focal company = True)
    mache = model_dict.get("MOD-FORD-MUSTANG-MACH-E-2023")
    assert mache is not None
    assert mache.make == "Ford"
    assert mache.model_name == "Mustang Mach-E"
    assert mache.segment == "ELECTRIC_SUV"
    assert mache.is_focal_company is True

    lightning = model_dict.get("MOD-FORD-F150-LIGHTNING-2023")
    assert lightning is not None
    assert lightning.make == "Ford"
    assert lightning.segment == "ELECTRIC_PICKUP"
    assert lightning.is_focal_company is True

    etransit = model_dict.get("MOD-FORD-E-TRANSIT-2023")
    assert etransit is not None
    assert etransit.make == "Ford"
    assert etransit.segment == "ELECTRIC_COMMERCIAL_VAN"
    assert etransit.is_focal_company is True

    # Competitor models (focal company = False)
    modely = model_dict.get("MOD-TESLA-MODEL-Y-2023")
    assert modely is not None
    assert modely.make == "Tesla"
    assert modely.is_focal_company is False

    r1t = model_dict.get("MOD-RIVIAN-R1T-2023")
    assert r1t is not None
    assert r1t.make == "Rivian"
    assert r1t.is_focal_company is False

    edv700 = model_dict.get("MOD-RIVIAN-EDV-700-2023")
    assert edv700 is not None
    assert edv700.make == "Rivian"
    assert edv700.is_focal_company is False


def test_epa_configurations_integrity(db_session: Session):
    """Verify the 21 certified EPA configurations and absence of fabricated commercial van rows."""
    configs = db_session.execute(
        select(AutomotiveEpaConfiguration)
    ).scalars().all()
    assert len(configs) == 21, f"Expected 21 EPA configs, found {len(configs)}"

    # Check breakdown by model
    model_counts = {}
    for c in configs:
        model_counts[c.model_id] = model_counts.get(c.model_id, 0) + 1
        assert c.source_id == "SRC-EPA-FUELECONOMY-MY2023"
        assert c.drive_type in ("AWD", "RWD", "4WD", "FWD")
        assert c.combined_mpge is not None and c.combined_mpge > 0
        assert c.epa_range_miles is not None and c.epa_range_miles > 0

    assert model_counts["MOD-FORD-MUSTANG-MACH-E-2023"] == 8
    assert model_counts["MOD-FORD-F150-LIGHTNING-2023"] == 3
    assert model_counts["MOD-TESLA-MODEL-Y-2023"] == 3
    assert model_counts["MOD-RIVIAN-R1T-2023"] == 7

    # Commercial vans must NOT have fabricated EPA configurations
    assert "MOD-FORD-E-TRANSIT-2023" not in model_counts
    assert "MOD-RIVIAN-EDV-700-2023" not in model_counts


def test_safety_ratings_integrity(db_session: Session):
    """Verify the 6 NHTSA NCAP safety ratings and preserved 'Not Rated' strings."""
    ratings = db_session.execute(
        select(AutomotiveSafetyRating)
    ).scalars().all()
    assert len(ratings) == 6, f"Expected 6 safety rating rows, found {len(ratings)}"

    for r in ratings:
        assert r.source_id.startswith("SRC-NHTSA-SAFETY-")
        assert r.overall_rating in ("1", "2", "3", "4", "5", "Not Rated")
        if r.overall_rating == "5":
            assert r.model_id in ("MOD-FORD-F150-LIGHTNING-2023", "MOD-TESLA-MODEL-Y-2023")


def test_complaints_integrity_and_temporal_split(db_session: Session):
    """Verify 1,611 NHTSA complaints, deduplication, and historical cutoff."""
    complaints = db_session.execute(
        select(AutomotiveComplaint)
    ).scalars().all()
    assert len(complaints) == 1611, f"Expected 1,611 complaints, found {len(complaints)}"

    # Check ODI deduplication
    odi_set = {c.odi_number for c in complaints}
    assert len(odi_set) == 1611

    # Check temporal split against 2023-12-31 cutoff
    cutoff = datetime.date(2023, 12, 31)
    hist_count = 0
    retro_count = 0

    for c in complaints:
        if c.filing_date <= cutoff:
            assert c.is_cy2023_event is True
            assert c.temporal_bracket == "CY2023_HISTORICAL"
            hist_count += 1
        else:
            assert c.is_cy2023_event is False
            assert c.temporal_bracket == "RETROSPECTIVE_LIFECYCLE"
            retro_count += 1

    assert hist_count == 646, f"Expected 646 CY2023 complaints, got {hist_count}"
    assert retro_count == 965, f"Expected 965 retrospective complaints, got {retro_count}"


def test_recalls_integrity_and_temporal_split(db_session: Session):
    """Verify 36 NHTSA recalls and historical cutoff."""
    recalls = db_session.execute(
        select(AutomotiveRecall)
    ).scalars().all()
    assert len(recalls) == 36, f"Expected 36 recalls, found {len(recalls)}"

    cutoff = datetime.date(2023, 12, 31)
    hist_count = 0
    retro_count = 0

    for r in recalls:
        if r.report_received_date <= cutoff:
            assert r.is_cy2023_event is True
            assert r.temporal_bracket == "CY2023_HISTORICAL"
            hist_count += 1
        else:
            assert r.is_cy2023_event is False
            assert r.temporal_bracket == "RETROSPECTIVE_LIFECYCLE"
            retro_count += 1

    assert hist_count == 11, f"Expected 11 CY2023 recalls, got {hist_count}"
    assert retro_count == 25, f"Expected 25 retrospective recalls, got {retro_count}"


def test_sales_metrics_alignment_and_granularity(db_session: Session):
    """Verify 22 sales metrics, granularity, and disclosure alignment constraints."""
    sales = db_session.execute(
        select(AutomotiveSalesMetric)
    ).scalars().all()
    assert len(sales) == 22, f"Expected 22 sales metrics, found {len(sales)}"

    for s in sales:
        if s.disclosure_level == "INDIVIDUAL_MODEL":
            assert s.model_id is not None, f"INDIVIDUAL_MODEL must have model_id: {s.metric_id}"
        else:
            assert s.model_id is None, f"{s.disclosure_level} must NOT have model_id: {s.metric_id}"

    # Tesla deliveries must be COMBINED_MODEL_GROUP or COMPANY_PORTFOLIO_TOTAL, never INDIVIDUAL_MODEL
    tsla_sales = [s for s in sales if s.make == "Tesla"]
    for ts in tsla_sales:
        assert ts.disclosure_level in ("COMBINED_MODEL_GROUP", "COMPANY_PORTFOLIO_TOTAL")
        assert ts.model_id is None


def test_financial_metrics_regulatory_credits_constraint(db_session: Session):
    """Verify 7 audited financial metrics and regulatory credits constraint."""
    finances = db_session.execute(
        select(AutomotiveFinancialMetric)
    ).scalars().all()
    assert len(finances) == 7, f"Expected 7 financial metrics, found {len(finances)}"

    for f in finances:
        if f.disclosure_scope == "CONSOLIDATED_COMPANY":
            # May or may not have regulatory credits
            pass
        else:
            # Segment metrics MUST NOT have regulatory credits
            assert f.regulatory_credits_revenue_million_usd is None, (
                f"Segment {f.disclosure_scope} must not have regulatory credits: {f.metric_id}"
            )

    # Check Ford segment EBIT values
    ford_segments = {f.disclosure_scope: f for f in finances if f.ticker == "F"}
    assert "SEGMENT_FORD_MODEL_E" in ford_segments
    assert ford_segments["SEGMENT_FORD_MODEL_E"].ebit_or_operating_income_million_usd == Decimal("-4701.00")
    assert ford_segments["SEGMENT_FORD_BLUE"].ebit_or_operating_income_million_usd == Decimal("7462.00")
    assert ford_segments["SEGMENT_FORD_PRO"].ebit_or_operating_income_million_usd == Decimal("7222.00")


def test_ingestion_audit_run(db_session: Session):
    """Verify an ingestion run was recorded for the automotive dataset."""
    runs = db_session.execute(
        select(IngestionRun).where(IngestionRun.raw_file_path == "data/raw/automotive/manifest.json")
    ).scalars().all()
    assert len(runs) >= 1, "Expected at least 1 IngestionRun record for automotive manifest"
    assert any(r.records_processed > 1700 for r in runs), "Expected at least one run with > 1700 records"
    assert all(r.status == "COMPLETED" for r in runs)
    assert all(r.chunks_created == 0 for r in runs)

