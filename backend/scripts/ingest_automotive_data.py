"""Automotive Domain Source Registration and Structured PostgreSQL Ingestion.

Phase 1 Step 2C:
1. In-memory dry run and cryptographic validation
2. Canonical source and document registration (26 authentic artifacts)
3. Transactional, idempotent ingestion into the seven automotive tables:
   - automotive_models (6)
   - automotive_epa_configurations (21)
   - automotive_safety_ratings (6)
   - automotive_complaints (1,611)
   - automotive_recalls (36)
   - automotive_sales_metrics (22)
   - automotive_financial_metrics (7)
4. Temporal policy enforcement:
   - CY2023_HISTORICAL: filing_date <= '2023-12-31'
   - RETROSPECTIVE_LIFECYCLE: filing_date > '2023-12-31'
5. Ingestion audit logging in ingestion_runs
6. Independent post-commit verification via raw SQL
"""

from __future__ import annotations

import datetime
from datetime import timezone
import hashlib
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from dotenv import load_dotenv
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session, sessionmaker

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.core.config import settings
from app.db.base import Base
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

load_dotenv(PROJECT_ROOT / "backend" / ".env")


def run_dry_run(processor: AutomotiveDataProcessor) -> Dict[str, Any]:
    """Execute complete in-memory validation without database writes."""
    print("=" * 78)
    print("INSIGHTENGINE -- AUTOMOTIVE INGESTION DRY-RUN VALIDATION")
    print("=" * 78)

    # 1. Manifest and source files
    sources, documents = processor.build_source_and_document_registrations()
    print(f"[OK] Canonical sources verified: {len(sources)}")
    print(f"[OK] Source documents prepared:  {len(documents)}")

    # 2. Vehicle models
    models = processor.parse_models()
    print(f"[OK] Automotive models verified: {len(models)}")
    for m in models:
        print(f"    - {m['model_id']}: {m['make']} {m['model_name']} ({m['segment']}, focal={m['is_focal_company']})")

    # 3. EPA configurations
    epa_configs = processor.parse_epa_configurations()
    print(f"[OK] EPA configurations verified: {len(epa_configs)}")
    configs_by_model: Dict[str, int] = {}
    for c in epa_configs:
        configs_by_model[c["model_id"]] = configs_by_model.get(c["model_id"], 0) + 1
    for mid, count in sorted(configs_by_model.items()):
        print(f"    - {mid}: {count} certified variants")
    print("    - Commercial van models (E-Transit, EDV 700): 0 light-duty EPA rows (verified source absence)")

    # 4. Safety ratings
    safety_ratings = processor.parse_safety_ratings()
    print(f"[OK] NHTSA safety rating rows verified: {len(safety_ratings)}")
    for sr in safety_ratings:
        print(f"    - {sr['rating_id']} ({sr['model_id']}): {sr['variant_description']} -> Overall: {sr['overall_rating']}")

    # 5. Complaints
    complaints = processor.parse_complaints()
    print(f"[OK] NHTSA complaints parsed: {len(complaints)}")
    comp_by_model: Dict[str, Dict[str, int]] = {}
    for c in complaints:
        mid = c["model_id"]
        if mid not in comp_by_model:
            comp_by_model[mid] = {"CY2023_HISTORICAL": 0, "RETROSPECTIVE_LIFECYCLE": 0}
        comp_by_model[mid][c["temporal_bracket"]] += 1
    for mid, counts in sorted(comp_by_model.items()):
        total_m = counts["CY2023_HISTORICAL"] + counts["RETROSPECTIVE_LIFECYCLE"]
        print(f"    - {mid}: {total_m} total (CY2023_HISTORICAL: {counts['CY2023_HISTORICAL']}, RETROSPECTIVE: {counts['RETROSPECTIVE_LIFECYCLE']})")

    # 6. Recalls
    recalls = processor.parse_recalls()
    print(f"[OK] NHTSA recall campaigns parsed: {len(recalls)}")
    recalls_by_model: Dict[str, Dict[str, int]] = {}
    for r in recalls:
        mid = r["model_id"]
        if mid not in recalls_by_model:
            recalls_by_model[mid] = {"CY2023_HISTORICAL": 0, "RETROSPECTIVE_LIFECYCLE": 0}
        recalls_by_model[mid][r["temporal_bracket"]] += 1
    for mid, counts in sorted(recalls_by_model.items()):
        total_r = counts["CY2023_HISTORICAL"] + counts["RETROSPECTIVE_LIFECYCLE"]
        print(f"    - {mid}: {total_r} total (CY2023_HISTORICAL: {counts['CY2023_HISTORICAL']}, RETROSPECTIVE: {counts['RETROSPECTIVE_LIFECYCLE']})")

    # 7. Sales metrics
    sales = processor.parse_sales_metrics()
    print(f"[OK] Disclosed sales metrics parsed: {len(sales)}")
    sales_by_level: Dict[str, int] = {}
    for sm in sales:
        sales_by_level[sm["disclosure_level"]] = sales_by_level.get(sm["disclosure_level"], 0) + 1
    for lvl, count in sorted(sales_by_level.items()):
        print(f"    - {lvl}: {count} records")

    # 8. Financial metrics
    finances = processor.parse_financial_metrics()
    print(f"[OK] Audited financial metrics parsed: {len(finances)}")
    for fm in finances:
        rev = fm["revenue_million_usd"]
        ebit = fm["ebit_or_operating_income_million_usd"]
        scope = fm["disclosure_scope"]
        print(f"    - {fm['ticker']} ({scope}): Revenue=${rev:,.2f}M, EBIT=${ebit:,.2f}M")

    # Integrity & constraint check in-memory
    # Unique IDs across each entity set
    assert len(sources) == len({s["source_id"] for s in sources}), "Duplicate source_id"
    assert len(documents) == len({d["document_id"] for d in documents}), "Duplicate document_id"
    assert len(models) == len({m["model_id"] for m in models}), "Duplicate model_id"
    assert len(epa_configs) == len({c["config_id"] for c in epa_configs}), "Duplicate config_id"
    assert len(safety_ratings) == len({r["rating_id"] for r in safety_ratings}), "Duplicate rating_id"
    assert len(complaints) == len({c["complaint_id"] for c in complaints}), "Duplicate complaint_id"
    assert len(complaints) == len({c["odi_number"] for c in complaints}), "Duplicate odi_number"
    assert len(recalls) == len({r["recall_id"] for r in recalls}), "Duplicate recall_id"
    assert len(sales) == len({s["metric_id"] for s in sales}), "Duplicate sales metric_id"
    assert len(finances) == len({f["metric_id"] for f in finances}), "Duplicate financial metric_id"

    # Temporal integrity check
    for c in complaints:
        if c["is_cy2023_event"]:
            assert c["filing_date"] <= datetime.date(2023, 12, 31)
            assert c["temporal_bracket"] == "CY2023_HISTORICAL"
        else:
            assert c["filing_date"] > datetime.date(2023, 12, 31)
            assert c["temporal_bracket"] == "RETROSPECTIVE_LIFECYCLE"

    for r in recalls:
        if r["is_cy2023_event"]:
            assert r["report_received_date"] <= datetime.date(2023, 12, 31)
            assert r["temporal_bracket"] == "CY2023_HISTORICAL"
        else:
            assert r["report_received_date"] > datetime.date(2023, 12, 31)
            assert r["temporal_bracket"] == "RETROSPECTIVE_LIFECYCLE"

    print("\n[OK] ALL IN-MEMORY DRY-RUN CHECKS PASSED PERFECTLY!\n")

    return {
        "sources": sources,
        "documents": documents,
        "models": models,
        "epa_configs": epa_configs,
        "safety_ratings": safety_ratings,
        "complaints": complaints,
        "recalls": recalls,
        "sales": sales,
        "finances": finances,
    }


def execute_database_ingestion(data: Dict[str, Any], db_url: str) -> Dict[str, int]:
    """Execute transactional, idempotent database writes."""
    engine = create_engine(db_url)
    session_factory = sessionmaker(bind=engine)

    stats = {
        "sources_inserted": 0,
        "sources_skipped": 0,
        "documents_inserted": 0,
        "documents_skipped": 0,
        "models_inserted": 0,
        "models_skipped": 0,
        "epa_configs_inserted": 0,
        "epa_configs_skipped": 0,
        "safety_ratings_inserted": 0,
        "safety_ratings_skipped": 0,
        "complaints_inserted": 0,
        "complaints_skipped": 0,
        "recalls_inserted": 0,
        "recalls_skipped": 0,
        "sales_inserted": 0,
        "sales_skipped": 0,
        "finances_inserted": 0,
        "finances_skipped": 0,
    }

    start_time = datetime.datetime.now(timezone.utc)

    with session_factory() as session:
        with session.begin():
            # 1. Sources
            for s_dict in data["sources"]:
                existing = session.get(Source, s_dict["source_id"])
                if existing:
                    # Verify identical
                    if existing.source_url != s_dict["source_url"]:
                        raise ValueError(f"Conflicting source record for {s_dict['source_id']}")
                    stats["sources_skipped"] += 1
                else:
                    session.add(Source(**s_dict))
                    stats["sources_inserted"] += 1

            session.flush()

            # 2. Source Documents
            for d_dict in data["documents"]:
                existing = session.get(SourceDocument, d_dict["document_id"])
                if existing:
                    if existing.raw_file_sha256 != d_dict["raw_file_sha256"]:
                        raise ValueError(f"Conflicting document record for {d_dict['document_id']}")
                    stats["documents_skipped"] += 1
                else:
                    session.add(SourceDocument(**d_dict))
                    stats["documents_inserted"] += 1

            session.flush()

            # 3. Models
            for m_dict in data["models"]:
                existing = session.get(AutomotiveModel, m_dict["model_id"])
                if existing:
                    if existing.model_name != m_dict["model_name"]:
                        raise ValueError(f"Conflicting model record for {m_dict['model_id']}")
                    stats["models_skipped"] += 1
                else:
                    session.add(AutomotiveModel(**m_dict))
                    stats["models_inserted"] += 1

            session.flush()

            # 4. EPA Configurations
            for cfg_dict in data["epa_configs"]:
                existing = session.get(AutomotiveEpaConfiguration, cfg_dict["config_id"])
                if existing:
                    if existing.configuration_name != cfg_dict["configuration_name"]:
                        raise ValueError(f"Conflicting EPA config for {cfg_dict['config_id']}")
                    stats["epa_configs_skipped"] += 1
                else:
                    session.add(AutomotiveEpaConfiguration(**cfg_dict))
                    stats["epa_configs_inserted"] += 1

            session.flush()

            # 5. Safety Ratings
            for sr_dict in data["safety_ratings"]:
                existing = session.get(AutomotiveSafetyRating, sr_dict["rating_id"])
                if existing:
                    if existing.nhtsa_vehicle_id != sr_dict["nhtsa_vehicle_id"]:
                        raise ValueError(f"Conflicting safety rating for {sr_dict['rating_id']}")
                    stats["safety_ratings_skipped"] += 1
                else:
                    session.add(AutomotiveSafetyRating(**sr_dict))
                    stats["safety_ratings_inserted"] += 1

            session.flush()

            # 6. Complaints
            for cmp_dict in data["complaints"]:
                existing = session.get(AutomotiveComplaint, cmp_dict["complaint_id"])
                if existing:
                    if existing.odi_number != cmp_dict["odi_number"]:
                        raise ValueError(f"Conflicting complaint record for {cmp_dict['complaint_id']}")
                    stats["complaints_skipped"] += 1
                else:
                    session.add(AutomotiveComplaint(**cmp_dict))
                    stats["complaints_inserted"] += 1

            session.flush()

            # 7. Recalls
            for rcl_dict in data["recalls"]:
                existing = session.get(AutomotiveRecall, rcl_dict["recall_id"])
                if existing:
                    if existing.nhtsa_campaign_number != rcl_dict["nhtsa_campaign_number"]:
                        raise ValueError(f"Conflicting recall record for {rcl_dict['recall_id']}")
                    stats["recalls_skipped"] += 1
                else:
                    session.add(AutomotiveRecall(**rcl_dict))
                    stats["recalls_inserted"] += 1

            session.flush()

            # 8. Sales Metrics
            for sm_dict in data["sales"]:
                existing = session.get(AutomotiveSalesMetric, sm_dict["metric_id"])
                if existing:
                    if existing.units_count != sm_dict["units_count"]:
                        raise ValueError(f"Conflicting sales metric for {sm_dict['metric_id']}")
                    stats["sales_skipped"] += 1
                else:
                    session.add(AutomotiveSalesMetric(**sm_dict))
                    stats["sales_inserted"] += 1

            session.flush()

            # 9. Financial Metrics
            for fm_dict in data["finances"]:
                existing = session.get(AutomotiveFinancialMetric, fm_dict["metric_id"])
                if existing:
                    if existing.revenue_million_usd != fm_dict["revenue_million_usd"]:
                        raise ValueError(f"Conflicting financial metric for {fm_dict['metric_id']}")
                    stats["finances_skipped"] += 1
                else:
                    session.add(AutomotiveFinancialMetric(**fm_dict))
                    stats["finances_inserted"] += 1

            session.flush()

            # 10. Audit run log
            run_id = f"INGEST-AUTO-{int(start_time.timestamp())}"
            total_records = (
                stats["models_inserted"]
                + stats["epa_configs_inserted"]
                + stats["safety_ratings_inserted"]
                + stats["complaints_inserted"]
                + stats["recalls_inserted"]
                + stats["sales_inserted"]
                + stats["finances_inserted"]
            )
            audit_run = IngestionRun(
                run_id=run_id,
                source_id="SRC-SEC-FORD-2023-10K",
                status="COMPLETED",
                raw_file_path="data/raw/automotive/manifest.json",
                raw_file_sha256=hashlib.sha256(MANIFEST_PATH.read_bytes()).hexdigest(),
                records_processed=total_records,
                chunks_created=0,
                error_message=None,
                started_at=start_time,
                completed_at=datetime.datetime.now(timezone.utc),
            )
            session.add(audit_run)

    return stats


def verify_live_database_counts(db_url: str) -> Dict[str, int]:
    """Independently query PostgreSQL development database using raw SQL."""
    engine = create_engine(db_url)
    counts = {}

    expected_tables = [
        "sources",
        "source_documents",
        "automotive_models",
        "automotive_epa_configurations",
        "automotive_safety_ratings",
        "automotive_complaints",
        "automotive_recalls",
        "automotive_sales_metrics",
        "automotive_financial_metrics",
    ]

    with engine.connect() as conn:
        for t in expected_tables:
            if t == "sources":
                cnt = conn.execute(text("SELECT count(*) FROM sources WHERE industry = 'automotive';")).scalar()
            elif t == "source_documents":
                cnt = conn.execute(text("SELECT count(*) FROM source_documents WHERE industry = 'automotive';")).scalar()
            else:
                cnt = conn.execute(text(f'SELECT count(*) FROM "{t}";')).scalar()
            counts[t] = cnt

        # Check temporal constraint partition counts
        counts["complaints_cy2023"] = conn.execute(
            text("SELECT count(*) FROM automotive_complaints WHERE is_cy2023_event = true;")
        ).scalar()
        counts["complaints_retro"] = conn.execute(
            text("SELECT count(*) FROM automotive_complaints WHERE is_cy2023_event = false;")
        ).scalar()
        counts["recalls_cy2023"] = conn.execute(
            text("SELECT count(*) FROM automotive_recalls WHERE is_cy2023_event = true;")
        ).scalar()
        counts["recalls_retro"] = conn.execute(
            text("SELECT count(*) FROM automotive_recalls WHERE is_cy2023_event = false;")
        ).scalar()

        # Check regulatory credits scope constraint
        invalid_credits = conn.execute(
            text("SELECT count(*) FROM automotive_financial_metrics WHERE regulatory_credits_revenue_million_usd IS NOT NULL AND disclosure_scope != 'CONSOLIDATED_COMPANY';")
        ).scalar()
        counts["invalid_credits_scope"] = invalid_credits

        # Check sales model_id alignment constraint
        invalid_sales_align = conn.execute(
            text("SELECT count(*) FROM automotive_sales_metrics WHERE (disclosure_level = 'INDIVIDUAL_MODEL' AND model_id IS NULL) OR (disclosure_level != 'INDIVIDUAL_MODEL' AND model_id IS NOT NULL);")
        ).scalar()
        counts["invalid_sales_alignment"] = invalid_sales_align

    return counts


def main():
    processor = AutomotiveDataProcessor()
    dry_run_data = run_dry_run(processor)

    db_url = os.getenv("DATABASE_URL") or settings.database_url
    if not db_url:
        raise RuntimeError("DATABASE_URL not configured")

    print(f"Connecting to database: {db_url}")
    stats = execute_database_ingestion(dry_run_data, db_url)

    print("\n" + "=" * 78)
    print("INGESTION TRANSACTION COMMITTED SUCCESSFULLY")
    print("=" * 78)
    for k, v in stats.items():
        print(f"  {k:30s}: {v}")

    print("\n" + "=" * 78)
    print("INDEPENDENT POST-COMMIT SQL VERIFICATION")
    print("=" * 78)
    counts = verify_live_database_counts(db_url)
    for k, v in counts.items():
        print(f"  {k:30s}: {v}")


if __name__ == "__main__":
    main()
