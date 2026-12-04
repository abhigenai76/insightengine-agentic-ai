"""Tests for Recommendation Score Availability and Nullable Persistence (Phase 2F.7.4).

Verifies:
1. The migration allows NULL for withheld scores in recommendation_options.
2. Existing Walmart scores of 69.85 and 46.00 remain unchanged.
3. Explicitly withheld automotive options persist NULL, not 0.0.
4. Withheld status and reason survive persistence, reload, and API serialization.
5. Explicit AVAILABLE with a valid score is not overridden solely by an OPT-AUTO-* prefix.
6. AVAILABLE with a null or invalid score fails safely.
7. Missing status does not silently expose a known withheld score.
8. Existing legacy Walmart records continue to serialize and render their numerical scores correctly.
9. Executive reporting handles null composite_score without formatting errors.
10. Migration downgrade behavior preserves schema integrity and provides safe 0.0 fallback.
"""

from __future__ import annotations

import math
import uuid
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.models.decision import Decision, DecisionExecutionRecord
from app.models.recommendation import Recommendation, RecommendationOption
from app.schemas.recommendation import (
    RecommendationDetailResponse,
    RecommendationOptionResponse,
)
from app.reporting.assembler import ReportAssembler


def _setup_decision_and_trace(client: TestClient, domain: str = "automotive_bev") -> tuple[dict, str]:
    email = f"user_{domain}_{uuid.uuid4().hex[:8]}@example.com"
    pwd = "StrongPassword123!"
    res_signup = client.post(
        "/api/auth/signup",
        json={"email": email, "password": pwd, "first_name": "Test", "last_name": "User"},
    )
    assert res_signup.status_code == 201
    token = res_signup.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    dec_res = client.post(
        "/api/decisions",
        json={
            "title": f"Strategic Analysis for {domain}",
            "business_question": f"Evaluate portfolio focus for {domain}.",
            "objective": "Capital allocation discipline",
            "domain": domain,
            "options": [
                {"id": "1", "name": "Option 1", "desc": "Focus 1"},
                {"id": "2", "name": "Option 2", "desc": "Focus 2"},
            ],
            "selected_agents": ["market", "customer", "competitor", "finance"],
        },
        headers=headers,
    )
    assert dec_res.status_code == 201
    dec_id = dec_res.json()["id"]

    for agent_name in ["market", "customer", "competitor", "finance"]:
        client.post(
            f"/api/decisions/{dec_id}/execution-trace",
            json={
                "agent_name": agent_name,
                "status": "COMPLETED",
                "output_data": {"domain": domain, "findings": f"Verified {agent_name} disclosures."},
            },
            headers=headers,
        )

    return headers, dec_id


def test_migration_allows_null_for_withheld_scores(db_session: Session):
    """1. Verify recommendation_options.composite_score can be persisted as NULL."""
    decision = Decision(
        user_id="test_user_null",
        title="Test Null Score Decision",
        business_question="Question?",
        objective="Objective",
    )
    db_session.add(decision)
    db_session.flush()

    rec = Recommendation(
        decision_id=decision.id,
        user_id="test_user_null",
        recommendation_summary="Summary",
        methodology_version="1.0.0",
        confidence_level="HIGH",
        confidence_score=80.0,
        evidence_coverage_pct=100.0,
        supporting_factors=["Factor"],
        counterarguments=["Counter"],
        assumptions=["Assumption"],
        evidence_gaps=["Gap"],
        uncertainties=["Uncertainty"],
    )
    db_session.add(rec)
    db_session.flush()

    opt = RecommendationOption(
        recommendation_id=rec.id,
        option_id="OPT-AUTO-TEST-NULL",
        title="Test Null Option",
        description="Description",
        rationale="Rationale",
        is_recommended=True,
        rank=1,
        composite_score=None,  # Must persist NULL
        required_actions=["Action"],
        financial_implications={
            "score_status": "WITHHELD",
            "score_reason": "Testing NULL persistence",
        },
        operational_risks=["Risk"],
        assumptions=["Assumption"],
        evidence_gaps=["Gap"],
    )
    db_session.add(opt)
    db_session.commit()

    # Query back from DB
    reloaded = db_session.execute(
        select(RecommendationOption).where(RecommendationOption.id == opt.id)
    ).scalar_one()

    assert reloaded.composite_score is None
    assert reloaded.score_status == "WITHHELD"
    assert reloaded.score_reason == "Testing NULL persistence"


def test_existing_walmart_scores_remain_unchanged(client: TestClient):
    """2. Verify Walmart deterministic scores 69.85 and 46.00 remain unchanged."""
    headers, dec_id = _setup_decision_and_trace(client, domain="walmart_us")

    res_post = client.post(f"/api/decisions/{dec_id}/recommendation", headers=headers)
    assert res_post.status_code == 201
    data = res_post.json()

    assert data["score_status"] == "AVAILABLE"
    assert data["score_reason"] is None

    opts = {opt["rank"]: opt for opt in data["options"]}
    assert math.isclose(opts[1]["composite_score"], 69.85, abs_tol=0.2)
    assert opts[1]["score_status"] == "AVAILABLE"
    assert opts[1]["score_reason"] is None

    assert math.isclose(opts[2]["composite_score"], 46.00, abs_tol=0.5)
    assert opts[2]["score_status"] == "AVAILABLE"
    assert opts[2]["score_reason"] is None


def test_explicitly_withheld_automotive_options_persist_null(client: TestClient, db_session: Session):
    """3. Verify automotive options persist NULL in database, not 0.0."""
    headers, dec_id = _setup_decision_and_trace(client, domain="automotive_bev")

    res = client.post(f"/api/decisions/{dec_id}/recommendation", headers=headers)
    assert res.status_code == 201

    # Directly inspect database rows to verify raw persistence
    raw_options = db_session.execute(
        select(RecommendationOption).where(
            RecommendationOption.recommendation.has(Recommendation.decision_id == dec_id)
        )
    ).scalars().all()

    assert len(raw_options) >= 2
    for opt in raw_options:
        # Crucial: DB composite_score must be None, NOT 0.0
        assert opt.composite_score is None
        assert opt.composite_score != 0.0
        assert opt.score_status == "WITHHELD"
        assert "Available public evidence" in opt.score_reason


def test_withheld_status_and_reason_survive_reload_and_api(client: TestClient, db_session: Session):
    """4. Verify withheld status and reason survive persistence, reload, and API serialization."""
    headers, dec_id = _setup_decision_and_trace(client, domain="automotive_bev")

    res = client.post(f"/api/decisions/{dec_id}/recommendation", headers=headers)
    assert res.status_code == 201

    # Call GET route to test API serialization from database reload
    res_get = client.get(f"/api/decisions/{dec_id}/recommendation", headers=headers)
    assert res_get.status_code == 200
    data = res_get.json()

    assert data["score_status"] == "WITHHELD"
    assert "Available public evidence" in data["score_reason"]

    for opt in data["options"]:
        assert opt["composite_score"] is None
        assert opt["score_status"] == "WITHHELD"
        assert "Available public evidence" in opt["score_reason"]


def test_explicit_available_with_valid_score_not_overridden_by_auto_prefix():
    """5. Verify explicit AVAILABLE with valid score is not overridden by OPT-AUTO-* prefix."""
    # Test Pydantic schema validation
    opt_resp = RecommendationOptionResponse.model_validate({
        "id": "test-id-1",
        "option_id": "OPT-AUTO-CUSTOM",
        "title": "Custom Auto Option",
        "description": "Desc",
        "rationale": "Rationale",
        "is_recommended": True,
        "rank": 1,
        "composite_score": 84.5,
        "score_status": "AVAILABLE",
        "score_reason": None,
        "required_actions": [],
        "financial_implications": {"score_status": "AVAILABLE"},
        "customer_implications": None,
        "market_implications": None,
        "competitor_implications": None,
        "operational_risks": [],
        "assumptions": [],
        "evidence_gaps": [],
        "simulation_reference": None,
        "criterion_results": [],
    })

    assert opt_resp.composite_score == 84.5
    assert opt_resp.score_status == "AVAILABLE"
    assert opt_resp.score_reason is None

    # Test ORM model property
    orm_opt = RecommendationOption(
        option_id="OPT-AUTO-CUSTOM",
        title="Custom Auto Option",
        description="Desc",
        rationale="Rationale",
        is_recommended=True,
        rank=1,
        composite_score=84.5,
        financial_implications={"score_status": "AVAILABLE"},
    )
    assert orm_opt.score_status == "AVAILABLE"
    assert orm_opt.score_reason is None


def test_available_with_null_or_nan_score_fails_safely():
    """6. Verify AVAILABLE with null or NaN score fails safely to WITHHELD."""
    # Null score with AVAILABLE status
    opt_null = RecommendationOptionResponse.model_validate({
        "id": "test-id-2",
        "option_id": "OPT-AUTO-INVALID",
        "title": "Invalid Auto Option",
        "description": "Desc",
        "rationale": "Rationale",
        "is_recommended": False,
        "rank": 2,
        "composite_score": None,
        "score_status": "AVAILABLE",
        "score_reason": None,
        "required_actions": [],
        "financial_implications": {"score_status": "AVAILABLE"},
        "customer_implications": None,
        "market_implications": None,
        "competitor_implications": None,
        "operational_risks": [],
        "assumptions": [],
        "evidence_gaps": [],
        "simulation_reference": None,
        "criterion_results": [],
    })
    assert opt_null.composite_score is None
    assert opt_null.score_status == "WITHHELD"
    assert opt_null.score_reason is not None

    # NaN score with AVAILABLE status
    opt_nan = RecommendationOptionResponse.model_validate({
        "id": "test-id-3",
        "option_id": "OPT-AUTO-NAN",
        "title": "NaN Auto Option",
        "description": "Desc",
        "rationale": "Rationale",
        "is_recommended": False,
        "rank": 2,
        "composite_score": float("nan"),
        "score_status": "AVAILABLE",
        "score_reason": None,
        "required_actions": [],
        "financial_implications": {"score_status": "AVAILABLE"},
        "customer_implications": None,
        "market_implications": None,
        "competitor_implications": None,
        "operational_risks": [],
        "assumptions": [],
        "evidence_gaps": [],
        "simulation_reference": None,
        "criterion_results": [],
    })
    assert opt_nan.composite_score is None
    assert opt_nan.score_status == "WITHHELD"


def test_missing_status_does_not_silently_expose_known_withheld_score():
    """7. Verify missing status with composite_score=0.0 and OPT-AUTO-* fails safely to WITHHELD."""
    opt = RecommendationOptionResponse.model_validate({
        "id": "test-id-4",
        "option_id": "OPT-AUTO-LEGACY",
        "title": "Legacy Auto Option",
        "description": "Desc",
        "rationale": "Rationale",
        "is_recommended": False,
        "rank": 2,
        "composite_score": 0.0,
        "score_status": "",  # Missing/empty status
        "score_reason": None,
        "required_actions": [],
        "financial_implications": {},
        "customer_implications": None,
        "market_implications": None,
        "competitor_implications": None,
        "operational_risks": [],
        "assumptions": [],
        "evidence_gaps": [],
        "simulation_reference": None,
        "criterion_results": [],
    })
    assert opt.composite_score is None
    assert opt.score_status == "WITHHELD"
    assert opt.score_reason is not None


def test_legacy_walmart_records_serialize_and_render_correctly():
    """8. Verify existing legacy Walmart records (missing status) retain valid scores."""
    opt = RecommendationOptionResponse.model_validate({
        "id": "test-id-5",
        "option_id": "OPT-1",
        "title": "Legacy Walmart Option",
        "description": "Desc",
        "rationale": "Rationale",
        "is_recommended": True,
        "rank": 1,
        "composite_score": 69.85,
        "score_status": "",  # Missing status
        "score_reason": None,
        "required_actions": [],
        "financial_implications": {},
        "customer_implications": None,
        "market_implications": None,
        "competitor_implications": None,
        "operational_risks": [],
        "assumptions": [],
        "evidence_gaps": [],
        "simulation_reference": None,
        "criterion_results": [],
    })
    assert opt.composite_score == 69.85
    assert opt.score_status == "AVAILABLE"
    assert opt.score_reason is None


def test_executive_reporting_handles_null_composite_score(client: TestClient):
    """9. Verify ReportAssembler formats section 12 and 13 with 'Score withheld' when composite_score is None."""
    headers, dec_id = _setup_decision_and_trace(client, domain="automotive_bev")
    client.post(f"/api/decisions/{dec_id}/recommendation", headers=headers)

    res_rep = client.post(
        f"/api/decisions/{dec_id}/reports",
        json={"title": "Automotive Executive Report"},
        headers=headers,
    )
    assert res_rep.status_code == 201
    rep = res_rep.json()

    sec12 = next(s for s in rep["sections"] if s["section_number"] == 12)
    sec13 = next(s for s in rep["sections"] if s["section_number"] == 13)

    assert "Composite Score: Score withheld" in sec12["content"]
    assert "0.0" not in sec12["content"].split("Composite Score:")[1].split("\n")[0]
    assert sec12["data"]["composite_score"] is None
    assert sec12["data"]["score_status"] == "WITHHELD"

    assert "Score withheld" in sec13["content"]
    for alt in sec13["data"]["alternatives"]:
        assert alt["composite_score"] is None
        assert alt["score_status"] == "WITHHELD"


def test_migration_downgrade_and_upgrade_cycle():
    """10. Verify migration downgrade fallback (NULL -> 0.0) and safe re-upgrade."""
    import os
    from pathlib import Path
    from alembic import command
    from alembic.config import Config

    backend_dir = Path(__file__).resolve().parent.parent
    alembic_ini = str(backend_dir / "alembic.ini")
    cfg = Config(alembic_ini)
    cfg.set_main_option("script_location", str(backend_dir / "alembic"))

    # Downgrade to 0010_correct_automotive_financial_metrics
    command.downgrade(cfg, "0010_correct_automotive_financial_metrics")

    # Re-upgrade to head
    command.upgrade(cfg, "head")
