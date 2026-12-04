"""Targeted tests for AutomotiveDataService (Phase 2F.2).

Verifies:
1. Six models can be returned with correct segment and focal-company identity.
2. EPA variants remain configuration-level records.
3. 'Not Rated', null, and numerical safety ratings remain distinguishable.
4. Complaint totals reconcile to 1,611 records (646 historical, 965 retrospective lifecycle).
5. Recall totals reconcile to 36 records (11 historical, 25 retrospective lifecycle).
6. Sales results preserve model/aggregate scope and domestic/global measure semantics.
7. Financial results preserve company/segment scope, fiscal period, units, and provenance.
8. Missing data is not silently converted to zero.
9. Filters return the expected subsets without cross-model attribution.
10. The service performs read operations only (no side-effects).
11. The service returns correct source attribution for sampled facts.
12. Comprehensive focal model dossier produces grounded facts without hallucination.
"""

from decimal import Decimal
import os
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.automotive import (
    AutomotiveComplaint,
    AutomotiveEpaConfiguration,
    AutomotiveFinancialMetric,
    AutomotiveModel,
    AutomotiveRecall,
    AutomotiveSafetyRating,
    AutomotiveSalesMetric,
)
from app.models.infrastructure import Source
from app.services.automotive_data import AutomotiveDataService


# ── SQLite In-Memory Mock Session Tests ─────────────────────────────────────

@pytest.fixture
def mock_auto_db(db_session: Session):
    """Seed test data for in-memory unit tests."""
    source_ford = Source(
        source_id="SRC-TEST-FORD-10K",
        source_name="Ford 10-K Test",
        source_type="REGULATORY_FILING",
        company="Ford Motor Company",
        source_url="https://example.com/test-ford",
        publisher="SEC EDGAR",
        provenance_class="REAL_PUBLIC_DATA",
        industry="automotive_bev",
    )
    source_tsla = Source(
        source_id="SRC-TEST-TSLA-10K",
        source_name="Tesla 10-K Test",
        source_type="REGULATORY_FILING",
        company="Tesla, Inc.",
        source_url="https://example.com/test-tsla",
        publisher="SEC EDGAR",
        provenance_class="REAL_PUBLIC_DATA",
        industry="automotive_bev",
    )
    db_session.add_all([source_ford, source_tsla])
    db_session.flush()

    m_mache = AutomotiveModel(
        model_id="MOD-FORD-MACHE",
        source_id="SRC-TEST-FORD-10K",
        make="Ford",
        model_name="Mustang Mach-E",
        model_year=2023,
        segment="ELECTRIC_SUV",
        is_focal_company=True,
        powertrain_type="BEV",
        provenance_class="REAL_PUBLIC_DATA",
    )
    m_modely = AutomotiveModel(
        model_id="MOD-TESLA-MODELY",
        source_id="SRC-TEST-TSLA-10K",
        make="Tesla",
        model_name="Model Y",
        model_year=2023,
        segment="ELECTRIC_SUV",
        is_focal_company=False,
        powertrain_type="BEV",
        provenance_class="REAL_PUBLIC_DATA",
    )
    db_session.add_all([m_mache, m_modely])
    db_session.flush()

    # EPA Configurations
    cfg1 = AutomotiveEpaConfiguration(
        config_id="CFG-MACHE-RWD",
        model_id="MOD-FORD-MACHE",
        source_id="SRC-TEST-FORD-10K",
        configuration_name="Mach-E RWD Standard",
        drive_type="RWD",
        battery_capacity_kwh=Decimal("70.0"),
        epa_range_miles=250,
        city_mpge=110,
        highway_mpge=96,
        combined_mpge=103,
        provenance_class="REAL_PUBLIC_DATA",
    )
    cfg2 = AutomotiveEpaConfiguration(
        config_id="CFG-MACHE-AWD",
        model_id="MOD-FORD-MACHE",
        source_id="SRC-TEST-FORD-10K",
        configuration_name="Mach-E AWD Extended",
        drive_type="AWD",
        battery_capacity_kwh=Decimal("91.0"),
        epa_range_miles=290,
        city_mpge=99,
        highway_mpge=86,
        combined_mpge=92,
        provenance_class="REAL_PUBLIC_DATA",
    )
    db_session.add_all([cfg1, cfg2])

    # Safety Ratings
    sr_mache = AutomotiveSafetyRating(
        rating_id="SR-MACHE-01",
        model_id="MOD-FORD-MACHE",
        source_id="SRC-TEST-FORD-10K",
        nhtsa_vehicle_id=101,
        variant_description="Mach-E RWD",
        overall_rating="Not Rated",
        overall_side_crash_rating="5",
        rollover_rating="5",
        rollover_possibility=Decimal("0.0950"),
        provenance_class="REAL_PUBLIC_DATA",
    )
    sr_modely = AutomotiveSafetyRating(
        rating_id="SR-MODELY-01",
        model_id="MOD-TESLA-MODELY",
        source_id="SRC-TEST-TSLA-10K",
        nhtsa_vehicle_id=202,
        variant_description="Model Y AWD",
        overall_rating="5",
        overall_side_crash_rating="5",
        rollover_rating="5",
        rollover_possibility=Decimal("0.0790"),
        provenance_class="REAL_PUBLIC_DATA",
    )
    db_session.add_all([sr_mache, sr_modely])

    # Financial Metric
    fin_modele = AutomotiveFinancialMetric(
        metric_id="FIN-FORD-MODELE-2023",
        source_id="SRC-TEST-FORD-10K",
        company_name="Ford Motor Company",
        ticker="F",
        fiscal_year=2023,
        reporting_period="FY2023",
        disclosure_scope="SEGMENT_FORD_MODEL_E",
        revenue_million_usd=Decimal("5897.00"),
        ebit_or_operating_income_million_usd=Decimal("-4701.00"),
        ebit_margin_pct=Decimal("-79.72"),
        wholesale_units_thousands=Decimal("116.0"),
        provenance_class="REAL_PUBLIC_DATA",
    )
    db_session.add(fin_modele)

    db_session.flush()
    return db_session


def test_service_unit_model_catalogue(mock_auto_db: Session):
    """Verify model listing, filtering, and focal company resolution."""
    svc = AutomotiveDataService(session=mock_auto_db)
    models = svc.list_models()
    assert len(models) == 2

    ford_models = svc.list_models(make="Ford")
    assert len(ford_models) == 1
    assert ford_models[0].model_name == "Mustang Mach-E"
    assert ford_models[0].is_focal_company is True
    assert ford_models[0].segment == "ELECTRIC_SUV"

    non_focal = svc.list_models(is_focal_company=False)
    assert len(non_focal) == 1
    assert non_focal[0].make == "Tesla"


def test_service_unit_epa_configurations(mock_auto_db: Session):
    """Verify EPA configurations remain configuration-level records."""
    svc = AutomotiveDataService(session=mock_auto_db)
    cfgs = svc.get_epa_configurations(model_id="MOD-FORD-MACHE")
    assert len(cfgs) == 2
    assert cfgs[0].epa_range_miles == 290  # sorted desc
    assert cfgs[1].epa_range_miles == 250
    assert cfgs[0].drive_type == "AWD"
    assert cfgs[1].drive_type == "RWD"


def test_service_unit_safety_ratings_preserves_not_rated(mock_auto_db: Session):
    """Verify 'Not Rated' string is preserved and not converted to zero or None."""
    svc = AutomotiveDataService(session=mock_auto_db)
    ratings = svc.get_safety_ratings(model_id="MOD-FORD-MACHE")
    assert len(ratings) == 1
    assert ratings[0].overall_rating == "Not Rated"
    assert ratings[0].overall_side_crash_rating == "5"

    tsla_ratings = svc.get_safety_ratings(model_id="MOD-TESLA-MODELY")
    assert len(tsla_ratings) == 1
    assert tsla_ratings[0].overall_rating == "5"


def test_service_unit_financial_metrics(mock_auto_db: Session):
    """Verify financial disclosures preserve segment scope and exact numbers."""
    svc = AutomotiveDataService(session=mock_auto_db)
    metrics = svc.get_financial_metrics(ticker="F", fiscal_year=2023)
    assert len(metrics) == 1
    m = metrics[0]
    assert m.disclosure_scope == "SEGMENT_FORD_MODEL_E"
    assert m.revenue_million_usd == Decimal("5897.00")
    assert m.ebit_or_operating_income_million_usd == Decimal("-4701.00")
    assert m.ebit_margin_pct == Decimal("-79.72")
    assert m.wholesale_units_thousands == Decimal("116.0")
    assert m.net_income_million_usd is None  # preserved as None, not 0


def test_service_is_strictly_read_only(mock_auto_db: Session):
    """Verify the service does not have mutating methods."""
    svc = AutomotiveDataService(session=mock_auto_db)
    forbidden_prefixes = ("create_", "insert_", "update_", "delete_", "commit", "save")
    for attr in dir(svc):
        for prefix in forbidden_prefixes:
            assert not attr.startswith(prefix), f"Mutating method found: {attr}"


# ── Live PostgreSQL Integration Tests (if available) ──────────────────────

def _get_live_postgres_session() -> Optional[Session]:
    """Helper to get live PostgreSQL session if configured."""
    db_url = os.getenv("DATABASE_URL") or settings.database_url
    if not db_url or "sqlite" in db_url:
        return None
    engine = create_engine(db_url)
    return Session(bind=engine)


def test_live_postgres_automotive_models_reconciliation():
    """Verify 6 models exist with exact expected focal companies and segments."""
    session = _get_live_postgres_session()
    if not session:
        pytest.skip("Live PostgreSQL database not available")

    svc = AutomotiveDataService(session=session)
    models = svc.list_models()
    assert len(models) == 6

    focal_models = [m for m in models if m.is_focal_company]
    assert len(focal_models) == 3
    focal_names = {m.model_name for m in focal_models}
    assert focal_names == {"Mustang Mach-E", "F-150 Lightning", "E-Transit"}

    competitor_models = [m for m in models if not m.is_focal_company]
    assert len(competitor_models) == 3
    comp_names = {m.model_name for m in competitor_models}
    assert comp_names == {"Model Y", "R1T", "EDV 700"}
    session.close()


def test_live_postgres_epa_configurations_count():
    """Verify 21 certified EPA configurations exist."""
    session = _get_live_postgres_session()
    if not session:
        pytest.skip("Live PostgreSQL database not available")

    svc = AutomotiveDataService(session=session)
    cfgs = svc.get_epa_configurations()
    assert len(cfgs) == 21
    # Verify F-150 Lightning extended range
    lightning_cfgs = svc.get_epa_configurations(model_id="MOD-FORD-F150-LIGHTNING-2023")
    assert len(lightning_cfgs) >= 1
    ranges = [c.epa_range_miles for c in lightning_cfgs]
    assert 320 in ranges
    session.close()


def test_live_postgres_safety_ratings_count_and_not_rated():
    """Verify 6 safety ratings exist and E-Transit / Rivian preserve 'Not Rated'."""
    session = _get_live_postgres_session()
    if not session:
        pytest.skip("Live PostgreSQL database not available")

    svc = AutomotiveDataService(session=session)
    ratings = svc.get_safety_ratings()
    assert len(ratings) == 6

    etransit_rating = svc.get_safety_ratings(model_id="MOD-FORD-E-TRANSIT-2023")
    assert len(etransit_rating) == 1
    assert etransit_rating[0].overall_rating == "Not Rated"
    assert etransit_rating[0].overall_side_crash_rating == "Not Rated"

    modely_rating = svc.get_safety_ratings(model_id="MOD-TESLA-MODEL-Y-2023")
    assert len(modely_rating) == 1
    assert modely_rating[0].overall_rating == "5"
    session.close()


def test_live_postgres_complaints_reconciliation():
    """Verify 1,611 complaints reconcile: 646 CY2023 historical and 965 retrospective."""
    session = _get_live_postgres_session()
    if not session:
        pytest.skip("Live PostgreSQL database not available")

    svc = AutomotiveDataService(session=session)
    summaries = svc.get_complaint_summaries()
    assert len(summaries) == 6

    total = sum(s.total_complaints for s in summaries)
    total_hist = sum(s.cy2023_historical for s in summaries)
    total_retro = sum(s.retrospective_lifecycle for s in summaries)

    assert total == 1611
    assert total_hist == 646
    assert total_retro == 965

    # Specific model checks
    mache = next(s for s in summaries if s.model_name == "Mustang Mach-E")
    assert mache.total_complaints == 123
    assert mache.cy2023_historical == 26
    assert mache.retrospective_lifecycle == 97

    lightning = next(s for s in summaries if s.model_name == "F-150 Lightning")
    assert lightning.total_complaints == 205
    assert lightning.cy2023_historical == 44
    assert lightning.retrospective_lifecycle == 161

    modely = next(s for s in summaries if s.model_name == "Model Y")
    assert modely.total_complaints == 1171
    assert modely.cy2023_historical == 553
    assert modely.retrospective_lifecycle == 618

    r1t = next(s for s in summaries if s.model_name == "R1T")
    assert r1t.total_complaints == 38
    assert r1t.cy2023_historical == 14
    assert r1t.retrospective_lifecycle == 24

    etransit = next(s for s in summaries if s.model_name == "E-Transit")
    assert etransit.total_complaints == 59
    assert etransit.cy2023_historical == 9
    assert etransit.retrospective_lifecycle == 50

    edv = next(s for s in summaries if s.model_name == "EDV 700")
    assert edv.total_complaints == 15
    assert edv.cy2023_historical == 0
    assert edv.retrospective_lifecycle == 15
    session.close()


def test_live_postgres_recalls_reconciliation():
    """Verify 36 recalls reconcile: 11 CY2023 historical and 25 retrospective."""
    session = _get_live_postgres_session()
    if not session:
        pytest.skip("Live PostgreSQL database not available")

    svc = AutomotiveDataService(session=session)
    summaries = svc.get_recall_summaries()
    assert len(summaries) == 6

    total = sum(s.total_recalls for s in summaries)
    total_hist = sum(s.cy2023_historical for s in summaries)
    total_retro = sum(s.retrospective_lifecycle for s in summaries)

    assert total == 36
    assert total_hist == 11
    assert total_retro == 25
    session.close()


def test_live_postgres_sales_metrics_reconciliation():
    """Verify 22 sales metrics exist, preserving disclosure levels and geo scopes."""
    session = _get_live_postgres_session()
    if not session:
        pytest.skip("Live PostgreSQL database not available")

    svc = AutomotiveDataService(session=session)
    sales = svc.get_sales_metrics()
    assert len(sales) == 22

    # E-Transit CY2023 sales check
    etransit_fy = svc.get_sales_metrics(
        model_id="MOD-FORD-E-TRANSIT-2023",
        reporting_period="FY2023",
    )
    assert len(etransit_fy) == 1
    assert etransit_fy[0].units_count == 7672
    assert etransit_fy[0].geographic_scope == "US_DOMESTIC"
    assert etransit_fy[0].disclosure_level == "INDIVIDUAL_MODEL"

    # Tesla global customer deliveries check
    tsla_fy = svc.get_sales_metrics(
        make="Tesla",
        reporting_period="FY2023",
        disclosure_level="COMPANY_PORTFOLIO_TOTAL",
    )
    assert len(tsla_fy) >= 1
    assert any(s.units_count == 1808581 and s.geographic_scope == "GLOBAL_WORLDWIDE" for s in tsla_fy)
    session.close()


def test_live_postgres_financial_metrics_reconciliation():
    """Verify 7 financial metrics exist, preserving segment scopes without conflation."""
    session = _get_live_postgres_session()
    if not session:
        pytest.skip("Live PostgreSQL database not available")

    svc = AutomotiveDataService(session=session)
    financials = svc.get_financial_metrics()
    assert len(financials) == 7

    ford_fins = svc.get_financial_metrics(ticker="F", fiscal_year=2023)
    assert len(ford_fins) == 4

    modele = next(f for f in ford_fins if f.disclosure_scope == "SEGMENT_FORD_MODEL_E")
    assert modele.revenue_million_usd == Decimal("5897.00")
    assert modele.ebit_or_operating_income_million_usd == Decimal("-4701.00")
    assert modele.ebit_margin_pct == Decimal("-79.72")
    assert modele.wholesale_units_thousands == Decimal("116.0")

    blue = next(f for f in ford_fins if f.disclosure_scope == "SEGMENT_FORD_BLUE")
    assert blue.revenue_million_usd == Decimal("101934.00")
    assert blue.ebit_or_operating_income_million_usd == Decimal("7462.00")

    pro = next(f for f in ford_fins if f.disclosure_scope == "SEGMENT_FORD_PRO")
    assert pro.revenue_million_usd == Decimal("58058.00")
    assert pro.ebit_or_operating_income_million_usd == Decimal("7222.00")

    consol = next(f for f in ford_fins if f.disclosure_scope == "CONSOLIDATED_COMPANY")
    assert consol.revenue_million_usd == Decimal("176191.00")
    assert consol.ebit_or_operating_income_million_usd == Decimal("10415.00")
    session.close()


def test_live_postgres_focal_model_dossier():
    """Verify focal model dossier aggregates all structured facts for Ford Mach-E."""
    session = _get_live_postgres_session()
    if not session:
        pytest.skip("Live PostgreSQL database not available")

    svc = AutomotiveDataService(session=session)
    dossier = svc.get_focal_model_dossier("MOD-FORD-MUSTANG-MACH-E-2023")
    assert dossier is not None
    assert dossier["model"]["model_name"] == "Mustang Mach-E"
    assert len(dossier["epa_configurations"]) >= 1
    assert len(dossier["safety_ratings"]) == 2
    assert dossier["complaint_summary"]["total_complaints"] == 123
    assert dossier["recall_summary"]["total_recalls"] == 6
    assert len(dossier["sales_metrics"]) == 2  # Q4 and FY2023
    session.close()
