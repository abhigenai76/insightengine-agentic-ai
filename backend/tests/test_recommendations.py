"""Comprehensive tests for InsightEngine Recommendation and Decision Synthesis Engine (Phase 5).

Covers all 15 required verification areas:
1. Recommendation creation
2. Recommendation retrieval
3. User ownership isolation
4. Option creation (at least 2 alternatives)
5. Transparent scoring (6 criteria with documented weights & formulas)
6. Evidence support scoring (reflects domain coverage)
7. Insufficient-evidence handling (explicit gaps, zero hallucination)
8. Risk generation (structured categories & mitigations)
9. Confidence calculation (defined as evidence-supported assessment confidence)
10. Simulation integration (labels hypothetical, cites simulation outputs)
11. Provenance preservation (REAL_PUBLIC_DATA, DERIVED_DATA, SIMULATION_ASSUMPTION, INSUFFICIENT_EVIDENCE)
12. Deterministic scoring
13. Identical inputs produce identical scoring
14. No chain-of-thought persistence
15. Unauthenticated rejection

Zero live Gemini calls are made in these tests.
"""

from __future__ import annotations

import math
import uuid
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.agents.recommendation import (
    CRITERIA_WEIGHTS,
    _calculate_evidence_support_score,
    synthesize_decision_recommendation,
)
from app.models.decision import Decision, DecisionExecutionRecord
from app.models.recommendation import Recommendation
from app.models.simulation import Simulation, SimulationInput, SimulationResult


def _setup_decision_with_trace(
    client: TestClient,
    label: str = "rec_user",
    with_simulation: bool = True,
) -> tuple[dict, str]:
    """Helper to create a user, decision, specialist execution trace, and optional simulation."""
    email = f"{label}_{uuid.uuid4().hex[:8]}@example.com"
    pwd = "StrongPassword123!"
    res_signup = client.post(
        "/api/auth/signup",
        json={"email": email, "password": pwd, "first_name": "Rec", "last_name": "Tester"},
    )
    assert res_signup.status_code == 201
    token = res_signup.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    dec_res = client.post(
        "/api/decisions",
        json={
            "title": f"Strategic Growth Strategy for {label}",
            "business_question": "Evaluate margin levers and everyday low price defense.",
            "objective": "Preserve 4.17% operating margin floor while expanding omnichannel pickup.",
            "department": "Strategy",
            "priority": "high",
            "options": [{"id": "1", "name": "Option A", "desc": "Preserve margin floor"}],
            "selected_agents": ["finance"],
        },
        headers=headers,
    )
    assert dec_res.status_code == 201
    decision_id = dec_res.json()["id"]

    if with_simulation:
        sim_res = client.post(
            "/api/simulations",
            json={
                "decision_id": decision_id,
                "name": "Controlled Scenario: +5% Rev, +2% Opex",
                "inputs": [
                    {"variable_name": "revenue_change_pct", "assumed_value": 5.0, "unit": "%"},
                    {"variable_name": "operating_expense_change_pct", "assumed_value": 2.0, "unit": "%"},
                ],
            },
            headers=headers,
        )
        assert sim_res.status_code == 201
        sid = sim_res.json()["id"]
        run_res = client.post(f"/api/simulations/{sid}/run", headers=headers)
        assert run_res.status_code == 200

    return headers, decision_id


# 1. Recommendation creation
def test_recommendation_creation(client: TestClient):
    headers, decision_id = _setup_decision_with_trace(client, "create_rec")

    res = client.post(f"/api/decisions/{decision_id}/recommendation", headers=headers)
    assert res.status_code == 201
    data = res.json()

    assert data["id"] is not None
    assert data["decision_id"] == decision_id
    assert "recommendation_summary" in data
    assert len(data["options"]) >= 2
    assert data["recommended_option_id"] is not None
    assert data["confidence_level"] in ("PRELIMINARY_EVIDENCE_LIMITED", "MODERATE", "HIGH")


# 2. Recommendation retrieval
def test_recommendation_retrieval(client: TestClient):
    headers, decision_id = _setup_decision_with_trace(client, "get_rec")

    create_res = client.post(f"/api/decisions/{decision_id}/recommendation", headers=headers)
    assert create_res.status_code == 201

    get_res = client.get(f"/api/decisions/{decision_id}/recommendation", headers=headers)
    assert get_res.status_code == 200
    data = get_res.json()
    assert data["id"] == create_res.json()["id"]
    assert len(data["options"]) >= 2


# 3. User ownership isolation
def test_user_ownership_isolation(client: TestClient):
    headers_a, dec_a = _setup_decision_with_trace(client, "user_a")
    headers_b, _ = _setup_decision_with_trace(client, "user_b")

    # User A creates recommendation
    client.post(f"/api/decisions/{dec_a}/recommendation", headers=headers_a)

    # User B attempts to view User A's recommendation -> 404
    get_res_b = client.get(f"/api/decisions/{dec_a}/recommendation", headers=headers_b)
    assert get_res_b.status_code == 404

    # User B attempts to synthesize for User A's decision -> 404
    post_res_b = client.post(f"/api/decisions/{dec_a}/recommendation", headers=headers_b)
    assert post_res_b.status_code == 404


# 4. Option creation (at least 2 alternatives)
def test_option_creation(client: TestClient):
    headers, decision_id = _setup_decision_with_trace(client, "options_test")

    res = client.post(f"/api/decisions/{decision_id}/recommendation", headers=headers)
    assert res.status_code == 201
    options = res.json()["options"]

    assert len(options) >= 2
    recommended_count = sum(1 for opt in options if opt["is_recommended"])
    assert recommended_count == 1
    assert options[0]["rank"] == 1
    assert options[0]["is_recommended"] is True
    assert options[1]["rank"] == 2
    assert options[1]["is_recommended"] is False


# 5. Transparent scoring
def test_transparent_scoring(client: TestClient):
    headers, decision_id = _setup_decision_with_trace(client, "scoring_test")

    res = client.post(f"/api/decisions/{decision_id}/recommendation", headers=headers)
    assert res.status_code == 201
    options = res.json()["options"]

    # Check weights sum to 1.0
    assert math.isclose(sum(CRITERIA_WEIGHTS.values()), 1.0, rel_tol=1e-5)

    for opt in options:
        criteria = opt["criterion_results"]
        assert len(criteria) == 6
        criterion_names = [c["criterion_name"] for c in criteria]
        assert "Financial Impact" in criterion_names
        assert "Evidence Support" in criterion_names
        assert "Strategic Alignment" in criterion_names
        assert "Risk Management" in criterion_names
        assert "Operational Feasibility" in criterion_names
        assert "Customer Impact" in criterion_names

        calculated_composite = sum(c["raw_score"] * c["weight"] for c in criteria)
        assert math.isclose(opt["composite_score"], round(calculated_composite, 2), abs_tol=0.05)


# 6. Evidence support scoring
def test_evidence_support_scoring(client: TestClient):
    headers, decision_id = _setup_decision_with_trace(client, "ev_support")

    res = client.post(f"/api/decisions/{decision_id}/recommendation", headers=headers)
    assert res.status_code == 201
    data = res.json()

    # In our test decision, only Finance ran (Market, Customer, Competitor are unpopulated)
    opt1 = data["options"][0]
    ev_criterion = next(c for c in opt1["criterion_results"] if c["criterion_name"] == "Evidence Support")

    # Score must reflect limited domain availability (not strong 90+)
    assert ev_criterion["raw_score"] <= 50.0
    assert "10-K" in ev_criterion["calculation"] or "Domain Coverage" in ev_criterion["calculation"]


# 7. Insufficient-evidence handling
def test_insufficient_evidence_handling(client: TestClient):
    headers, decision_id = _setup_decision_with_trace(client, "no_hallucination")

    res = client.post(f"/api/decisions/{decision_id}/recommendation", headers=headers)
    assert res.status_code == 201
    data = res.json()

    # Evidence gaps must be explicitly surfaced
    gaps = data["evidence_gaps"]
    assert len(gaps) >= 2
    gaps_str = " ".join(gaps).lower()
    assert "market" in gaps_str or "retail" in gaps_str
    assert "customer" in gaps_str or "review" in gaps_str
    assert "competitor" in gaps_str

    # Customer impact criterion must be tagged INSUFFICIENT_EVIDENCE
    opt1 = data["options"][0]
    cust_crit = next(c for c in opt1["criterion_results"] if c["criterion_name"] == "Customer Impact")
    assert cust_crit["provenance"] == "INSUFFICIENT_EVIDENCE"


# 8. Risk generation
def test_risk_generation(client: TestClient):
    headers, decision_id = _setup_decision_with_trace(client, "risks_test")

    res = client.post(f"/api/decisions/{decision_id}/recommendation", headers=headers)
    assert res.status_code == 201
    risks = res.json()["risks"]

    assert len(risks) >= 2
    for r in risks:
        assert r["risk_id"] is not None
        assert r["category"] in ("Operational", "Financial", "Market", "Customer", "Competitive", "Evidence/Data")
        assert r["severity"] in ("LOW", "MEDIUM", "HIGH", "CRITICAL")
        assert len(r["description"]) > 10
        assert len(r["mitigation"]) > 10


# 9. Confidence calculation
def test_confidence_calculation(client: TestClient):
    headers, decision_id = _setup_decision_with_trace(client, "confidence_test")

    res = client.post(f"/api/decisions/{decision_id}/recommendation", headers=headers)
    assert res.status_code == 201
    data = res.json()

    # Confidence must reflect evidence completeness
    assert data["confidence_level"] in ("PRELIMINARY_EVIDENCE_LIMITED", "MODERATE", "INSUFFICIENT_EVIDENCE")
    assert 0.0 <= data["confidence_score"] <= 100.0
    assert 0.0 <= data["evidence_coverage_pct"] <= 100.0
    assert len(data["uncertainties"]) >= 1


# 10. Simulation integration
def test_simulation_integration(client: TestClient):
    headers, decision_id = _setup_decision_with_trace(client, "sim_integration", with_simulation=True)

    res = client.post(f"/api/decisions/{decision_id}/recommendation", headers=headers)
    assert res.status_code == 201
    data = res.json()

    opt1 = data["options"][0]
    sim_ref = opt1["simulation_reference"]
    assert sim_ref is not None
    assert "simulation_id" in sim_ref
    assert "metrics" in sim_ref
    assert "Revenue" in sim_ref["metrics"]
    assert "disclaimer" in sim_ref
    assert "SIMULATION" in sim_ref["disclaimer"]


# 11. Provenance preservation
def test_provenance_preservation(client: TestClient):
    headers, decision_id = _setup_decision_with_trace(client, "provenance_test")

    res = client.post(f"/api/decisions/{decision_id}/recommendation", headers=headers)
    assert res.status_code == 201
    data = res.json()

    # Attached evidence must carry REAL_PUBLIC_DATA
    ev_items = data["evidence_items"]
    assert len(ev_items) >= 1
    for ev in ev_items:
        assert ev["provenance_class"] == "REAL_PUBLIC_DATA"
        assert "10-K" in ev["citation"] or "WMT-SEC" in ev["source_id"]


# 12. Deterministic scoring
def test_deterministic_scoring():
    specialist_status = {"finance": "COMPLETED", "market": "INSUFFICIENT_EVIDENCE", "customer": "INSUFFICIENT_EVIDENCE", "competitor": "INSUFFICIENT_EVIDENCE"}
    score, calc, prov = _calculate_evidence_support_score(specialist_status)

    assert score == 25.0
    assert "1/4" in calc
    assert prov == "REAL_PUBLIC_DATA"


# 13. Identical inputs produce identical scoring
def test_identical_inputs_produce_identical_scoring(db_session: Session):
    # Setup test user and decision in SQLite db_session
    user = Decision(
        id="DEC-TEST-REPRODUCIBLE",
        user_id="user-repro-1",
        title="Reproducibility Test Decision",
        business_question="Test Q",
        objective="Test Obj",
        status="COMPLETED",
    )
    rec1 = DecisionExecutionRecord(
        decision_id="DEC-TEST-REPRODUCIBLE",
        agent_name="finance",
        status="COMPLETED",
        structured_output={"metrics": {"total_revenue_billion": 648.1, "operating_income_billion": 27.0}, "citations": ["[Form 10-K p. 54]"]},
    )
    db_session.add_all([user, rec1])
    db_session.commit()

    run1 = synthesize_decision_recommendation("DEC-TEST-REPRODUCIBLE", "user-repro-1", db_session)
    opt1_score_run1 = run1.options[0].composite_score

    run2 = synthesize_decision_recommendation("DEC-TEST-REPRODUCIBLE", "user-repro-1", db_session)
    opt1_score_run2 = run2.options[0].composite_score

    assert math.isclose(opt1_score_run1, opt1_score_run2, abs_tol=1e-5)


# 14. No chain-of-thought persistence
def test_no_chain_of_thought_persistence(client: TestClient):
    headers, decision_id = _setup_decision_with_trace(client, "no_cot")

    res = client.post(f"/api/decisions/{decision_id}/recommendation", headers=headers)
    assert res.status_code == 201
    data = res.json()

    # Assert no private thinking or chain of thought attributes in JSON response
    assert "chain_of_thought" not in data
    assert "thinking" not in data
    assert "internal_reasoning" not in data
    for opt in data["options"]:
        assert "chain_of_thought" not in opt
        assert "thinking" not in opt


# 15. Unauthenticated rejection
def test_unauthenticated_rejection(client: TestClient):
    from app.main import app
    clean_client = TestClient(app, base_url="http://testserver")

    # Calling recommendation route without Authorization header
    res_get = clean_client.get("/api/decisions/some-fake-id/recommendation")
    assert res_get.status_code == 401

    res_post = clean_client.post("/api/decisions/some-fake-id/recommendation")
    assert res_post.status_code == 401
