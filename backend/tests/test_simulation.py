"""Comprehensive tests for InsightEngine Decision Simulation Engine (Phase 4).

Covers all 15 required verification areas:
1. Simulation creation
2. Ownership isolation
3. Invalid input rejection
4. Deterministic arithmetic
5. Revenue calculations
6. Operating margin calculations
7. Delta calculations
8. Zero-division protection
9. Provenance preservation
10. Baseline vs simulation separation
11. Multiple scenarios under one decision
12. Canonical Knowledge Base remains unchanged
13. Cross-user access rejected
14. Delete ownership enforcement
15. Repeated identical simulation produces identical results

Zero LLM calls are made in these tests.
"""

from __future__ import annotations

import math
import uuid
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.decision import Decision
from app.models.infrastructure import DocumentChunk
from app.models.simulation import Simulation, SimulationInput, SimulationResult
from app.simulation.calculations import calculate_simulation_metrics
from app.simulation.engine import SimulationEngine
from app.simulation.models import (
    BaselineFinancialMetrics,
    CalculatedMetric,
    SimulationInputItem,
)
from app.simulation.validators import (
    SimulationValidationError,
    validate_assumptions,
)


def _setup_user_and_decision(client: TestClient, label: str = "sim_user") -> tuple[dict, str]:
    """Helper to register a user and create a parent decision."""
    email = f"{label}_{uuid.uuid4().hex[:8]}@example.com"
    pwd = "StrongPassword123!"
    signup_res = client.post(
        "/api/auth/signup",
        json={"email": email, "password": pwd, "first_name": "Sim", "last_name": "Tester"},
    )
    assert signup_res.status_code == 201
    token = signup_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    dec_payload = {
        "title": f"Decision for {label}",
        "business_question": "Evaluate pricing shocks and expense inflation on retail margins.",
        "objective": "Determine sensitivity of operating income to cost shifts",
        "department": "Strategy",
        "priority": "high",
        "options": [{"id": "1", "name": "Option A", "desc": "Shock test"}],
        "selected_agents": ["finance"],
    }
    dec_res = client.post("/api/decisions", json=dec_payload, headers=headers)
    assert dec_res.status_code == 201
    decision_id = dec_res.json()["id"]

    return headers, decision_id


# 1. Simulation creation
def test_simulation_creation(client: TestClient):
    headers, decision_id = _setup_user_and_decision(client, "create")

    payload = {
        "decision_id": decision_id,
        "name": "Scenario A: +5% Revenue, +2% Opex",
        "description": "Evaluate impact of moderate price elasticity and wage inflation.",
        "base_currency": "USD",
        "inputs": [
            {
                "variable_name": "revenue_change_pct",
                "assumed_value": 5.0,
                "unit": "%",
                "source_type": "SIMULATION_ASSUMPTION",
                "rationale": "Anticipated 5% omnichannel grocery revenue expansion",
            },
            {
                "variable_name": "operating_expense_change_pct",
                "assumed_value": 2.0,
                "unit": "%",
                "source_type": "SIMULATION_ASSUMPTION",
                "rationale": "Supply chain automation mitigates wage pressure to 2%",
            },
        ],
    }

    res = client.post("/api/simulations", json=payload, headers=headers)
    assert res.status_code == 201
    data = res.json()
    assert data["id"] is not None
    assert data["name"] == "Scenario A: +5% Revenue, +2% Opex"
    assert data["status"] == "DRAFT"
    assert len(data["inputs"]) == 2
    assert data["inputs"][0]["variable_name"] == "operating_expense_change_pct" or data["inputs"][1]["variable_name"] == "operating_expense_change_pct"


# 2. Ownership isolation
def test_ownership_isolation(client: TestClient):
    headers_a, dec_a = _setup_user_and_decision(client, "owner_a")
    headers_b, dec_b = _setup_user_and_decision(client, "owner_b")

    payload = {
        "decision_id": dec_a,
        "name": "User A Private Scenario",
        "inputs": [{"variable_name": "revenue_change_pct", "assumed_value": 3.0, "unit": "%"}],
    }
    create_res = client.post("/api/simulations", json=payload, headers=headers_a)
    assert create_res.status_code == 201
    sim_a_id = create_res.json()["id"]

    # User A lists simulations -> finds 1
    list_a = client.get("/api/simulations", headers=headers_a)
    assert list_a.status_code == 200
    assert any(s["id"] == sim_a_id for s in list_a.json())

    # User B lists simulations -> 0 simulations
    list_b = client.get("/api/simulations", headers=headers_b)
    assert list_b.status_code == 200
    assert not any(s["id"] == sim_a_id for s in list_b.json())


# 3. Invalid input rejection
def test_invalid_input_rejection(client: TestClient):
    headers, decision_id = _setup_user_and_decision(client, "invalid")

    # Impossible percentage (< -100%)
    bad_payload = {
        "decision_id": decision_id,
        "name": "Impossible Discount Scenario",
        "inputs": [{"variable_name": "price_change_pct", "assumed_value": -150.0, "unit": "%"}],
    }
    create_res = client.post("/api/simulations", json=bad_payload, headers=headers)
    assert create_res.status_code == 201
    sim_id = create_res.json()["id"]

    run_res = client.post(f"/api/simulations/{sim_id}/run", headers=headers)
    assert run_res.status_code == 422
    err = run_res.json()
    assert "detail" in err

    # Conflicting assumptions validation in python engine
    baseline = BaselineFinancialMetrics(total_revenue_billion=600.0, operating_expense_billion=500.0)
    conflicting_inputs = [
        SimulationInputItem(variable_name="revenue_change_pct", assumed_value=10.0, unit="%"),
        SimulationInputItem(variable_name="assumed_revenue_billion", assumed_value=700.0, unit="USD Billion"),
    ]
    with pytest.raises(SimulationValidationError) as exc_info:
        validate_assumptions(conflicting_inputs, baseline)
    assert exc_info.value.code == "CONFLICTING_ASSUMPTIONS"


# 4. Deterministic arithmetic
def test_deterministic_arithmetic():
    baseline = BaselineFinancialMetrics(
        total_revenue_billion=100.0,
        operating_expense_billion=90.0,
        operating_income_billion=10.0,
        operating_margin_pct=10.0,
    )
    inputs = [
        SimulationInputItem(variable_name="revenue_change_pct", assumed_value=10.0, unit="%"),
        SimulationInputItem(variable_name="operating_expense_change_pct", assumed_value=5.0, unit="%"),
    ]

    metrics = calculate_simulation_metrics(inputs, baseline)
    m_dict = {m.metric_name: m for m in metrics}

    # Revenue: 100 * 1.10 = 110.0
    assert m_dict["Revenue"].simulated_value == 110.0
    assert m_dict["Revenue"].delta_value == 10.0
    assert m_dict["Revenue"].delta_percent == 10.0

    # Expense: 90 * 1.05 = 94.5
    assert m_dict["Operating Expense"].simulated_value == 94.5
    assert m_dict["Operating Expense"].delta_value == 4.5
    assert m_dict["Operating Expense"].delta_percent == 5.0

    # Income: 110.0 - 94.5 = 15.5
    assert m_dict["Operating Income"].simulated_value == 15.5
    assert m_dict["Operating Income"].delta_value == 5.5
    assert m_dict["Operating Income"].delta_percent == 55.0

    # Margin: (15.5 / 110.0) * 100 = 14.0909
    assert math.isclose(m_dict["Operating Margin"].simulated_value, 14.0909, rel_tol=1e-4)


# 5. Revenue calculations
def test_revenue_calculations():
    baseline = BaselineFinancialMetrics(
        total_revenue_billion=648.125,
        operating_expense_billion=621.114,
        operating_income_billion=27.011,
    )
    # Price + volume combined elasticity
    inputs = [
        SimulationInputItem(variable_name="price_change_pct", assumed_value=2.0, unit="%"),
        SimulationInputItem(variable_name="volume_change_pct", assumed_value=1.0, unit="%"),
    ]
    metrics = calculate_simulation_metrics(inputs, baseline)
    rev_metric = next(m for m in metrics if m.metric_name == "Revenue")

    # expected factor: 1.02 * 1.01 = 1.0302
    expected_rev = round(648.125 * 1.02 * 1.01, 4)
    assert math.isclose(rev_metric.simulated_value, expected_rev, abs_tol=1e-3)


# 6. Operating margin calculations
def test_operating_margin_calculations():
    baseline = BaselineFinancialMetrics(
        total_revenue_billion=648.125,
        operating_expense_billion=621.114,
        operating_income_billion=27.011,
        operating_margin_pct=4.1676,
    )
    inputs = [
        SimulationInputItem(variable_name="revenue_change_pct", assumed_value=5.0, unit="%"),
        SimulationInputItem(variable_name="operating_expense_change_pct", assumed_value=2.0, unit="%"),
    ]
    metrics = calculate_simulation_metrics(inputs, baseline)
    margin_metric = next(m for m in metrics if m.metric_name == "Operating Margin")

    sim_rev = round(648.125 * 1.05, 4)  # 680.5313
    sim_opex = round(621.114 * 1.02, 4)  # 633.5363
    sim_op_inc = round(sim_rev - sim_opex, 4)  # 46.995
    expected_margin = round((sim_op_inc / sim_rev) * 100.0, 4)

    assert math.isclose(margin_metric.simulated_value, expected_margin, abs_tol=1e-3)
    assert margin_metric.unit == "Percentage (%)"


# 7. Delta calculations
def test_delta_calculations():
    baseline = BaselineFinancialMetrics(
        total_revenue_billion=500.0,
        operating_expense_billion=400.0,
        operating_income_billion=100.0,
        operating_margin_pct=20.0,
    )
    inputs = [
        SimulationInputItem(variable_name="revenue_change_pct", assumed_value=-10.0, unit="%"),
        SimulationInputItem(variable_name="operating_expense_change_pct", assumed_value=0.0, unit="%"),
    ]
    metrics = calculate_simulation_metrics(inputs, baseline)
    m_dict = {m.metric_name: m for m in metrics}

    # Revenue dropped by 50.0 (-10%)
    assert m_dict["Revenue"].delta_value == -50.0
    assert m_dict["Revenue"].delta_percent == -10.0

    # Operating income dropped to 450 - 400 = 50.0 (delta = -50.0, delta% = -50%)
    assert m_dict["Operating Income"].delta_value == -50.0
    assert m_dict["Operating Income"].delta_percent == -50.0


# 8. Zero-division protection
def test_zero_division_protection():
    # If baseline operating income is 0, delta_percent should not raise ZeroDivisionError
    baseline = BaselineFinancialMetrics(
        total_revenue_billion=100.0,
        operating_expense_billion=100.0,
        operating_income_billion=0.0,
        operating_margin_pct=0.0,
    )
    inputs = [
        SimulationInputItem(variable_name="revenue_change_pct", assumed_value=10.0, unit="%"),
    ]
    metrics = calculate_simulation_metrics(inputs, baseline)
    op_inc_metric = next(m for m in metrics if m.metric_name == "Operating Income")
    assert op_inc_metric.delta_percent is None  # Handled safely without exception


# 9. Provenance preservation
def test_provenance_preservation(client: TestClient):
    headers, decision_id = _setup_user_and_decision(client, "prov")

    payload = {
        "decision_id": decision_id,
        "name": "Provenance Check Scenario",
        "inputs": [
            {
                "variable_name": "revenue_change_pct",
                "assumed_value": 4.0,
                "unit": "%",
                "source_type": "SIMULATION_ASSUMPTION",
            }
        ],
    }
    create_res = client.post("/api/simulations", json=payload, headers=headers)
    sim_id = create_res.json()["id"]

    run_res = client.post(f"/api/simulations/{sim_id}/run", headers=headers)
    assert run_res.status_code == 200
    data = run_res.json()

    # Inputs must be SIMULATION_ASSUMPTION
    for inp in data["inputs"]:
        assert inp["source_type"] == "SIMULATION_ASSUMPTION"

    # Results must be DERIVED_DATA
    for res in data["results"]:
        assert res["provenance"] == "DERIVED_DATA"
        assert res["formula"] is not None


# 10. Baseline vs simulation separation
def test_baseline_vs_simulation_separation(client: TestClient):
    headers, decision_id = _setup_user_and_decision(client, "separation")

    payload = {
        "decision_id": decision_id,
        "name": "Separation Test",
        "inputs": [{"variable_name": "revenue_change_pct", "assumed_value": 5.0, "unit": "%"}],
    }
    create_res = client.post("/api/simulations", json=payload, headers=headers)
    sim_id = create_res.json()["id"]

    run_res = client.post(f"/api/simulations/{sim_id}/run", headers=headers)
    data = run_res.json()

    assert data["baseline_revenue"] in (648.1, 648.125)
    assert data["baseline_operating_income"] in (27.0, 27.011)
    assert "disclaimer" in data
    assert "SIMULATION / HYPOTHETICAL" in data["disclaimer"]


# 11. Multiple scenarios under one decision
def test_multiple_scenarios_under_one_decision(client: TestClient):
    headers, decision_id = _setup_user_and_decision(client, "multiscenario")

    scenarios = [
        ("Scenario A (Optimistic)", 5.0, 2.0),
        ("Scenario B (Conservative)", 2.0, 3.0),
        ("Scenario C (Stressed)", -1.0, 4.0),
    ]

    created_ids = []
    for name, rev_pct, opex_pct in scenarios:
        res = client.post(
            "/api/simulations",
            json={
                "decision_id": decision_id,
                "name": name,
                "inputs": [
                    {"variable_name": "revenue_change_pct", "assumed_value": rev_pct, "unit": "%"},
                    {"variable_name": "operating_expense_change_pct", "assumed_value": opex_pct, "unit": "%"},
                ],
            },
            headers=headers,
        )
        assert res.status_code == 201
        sid = res.json()["id"]
        run_res = client.post(f"/api/simulations/{sid}/run", headers=headers)
        assert run_res.status_code == 200
        created_ids.append(sid)

    # Query simulations for this decision
    list_res = client.get(f"/api/simulations?decision_id={decision_id}", headers=headers)
    assert list_res.status_code == 200
    listed_items = list_res.json()
    assert len(listed_items) == 3
    found_ids = [item["id"] for item in listed_items]
    for cid in created_ids:
        assert cid in found_ids


# 12. Canonical Knowledge Base remains unchanged
def test_canonical_knowledge_base_remains_unchanged(client: TestClient, db_session: Session):
    from app.models.infrastructure import Source, SourceDocument

    # Seed isolated knowledge base chunk
    src = Source(
        source_id="TEST-SRC-GUARD",
        source_name="Walmart 10-K",
        source_type="regulatory_filing",
        company="Walmart",
        source_url="https://sec.gov",
        publisher="SEC",
        provenance_class="REAL_PUBLIC_DATA",
    )
    doc = SourceDocument(
        document_id="TEST-DOC-GUARD",
        source_id="TEST-SRC-GUARD",
        title="Form 10-K FY2024",
        document_type="10-K",
        file_format="pdf",
        raw_file_path="data/raw/test.pdf",
        raw_file_sha256="abcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890",
        page_count=50,
        provenance_class="REAL_PUBLIC_DATA",
        domain="finance",
    )
    chunk = DocumentChunk(
        chunk_id="chk-guard-1",
        document_id="TEST-DOC-GUARD",
        source_id="TEST-SRC-GUARD",
        chunk_index=0,
        page_number=1,
        text_content="Consolidated statements of income disclosures.",
        token_count=15,
        provenance_class="REAL_PUBLIC_DATA",
        domain="finance",
    )
    db_session.add_all([src, doc, chunk])
    db_session.commit()

    chunks_before = db_session.scalar(select(func.count(DocumentChunk.chunk_id)))
    assert chunks_before >= 1

    headers, decision_id = _setup_user_and_decision(client, "kb_guard")
    sim_res = client.post(
        "/api/simulations",
        json={
            "decision_id": decision_id,
            "name": "Knowledge Base Safety Verification",
            "inputs": [{"variable_name": "revenue_change_pct", "assumed_value": 7.5, "unit": "%"}],
        },
        headers=headers,
    )
    sid = sim_res.json()["id"]
    client.post(f"/api/simulations/{sid}/run", headers=headers)

    chunks_after = db_session.scalar(select(func.count(DocumentChunk.chunk_id)))
    assert chunks_after == chunks_before


# 13. Cross-user access rejected
def test_cross_user_access_rejected(client: TestClient):
    headers_a, dec_a = _setup_user_and_decision(client, "user_alpha")
    headers_b, _ = _setup_user_and_decision(client, "user_beta")

    res_a = client.post(
        "/api/simulations",
        json={
            "decision_id": dec_a,
            "name": "Alpha Private Simulation",
            "inputs": [{"variable_name": "revenue_change_pct", "assumed_value": 3.0, "unit": "%"}],
        },
        headers=headers_a,
    )
    sim_id = res_a.json()["id"]

    # Beta attempts GET
    get_res = client.get(f"/api/simulations/{sim_id}", headers=headers_b)
    assert get_res.status_code == 404

    # Beta attempts RUN
    run_res = client.post(f"/api/simulations/{sim_id}/run", headers=headers_b)
    assert run_res.status_code == 404


# 14. Delete ownership enforcement
def test_delete_ownership_enforcement(client: TestClient):
    headers_a, dec_a = _setup_user_and_decision(client, "del_a")
    headers_b, _ = _setup_user_and_decision(client, "del_b")

    res_a = client.post(
        "/api/simulations",
        json={
            "decision_id": dec_a,
            "name": "Scenario to be deleted",
            "inputs": [{"variable_name": "revenue_change_pct", "assumed_value": 2.0, "unit": "%"}],
        },
        headers=headers_a,
    )
    sim_id = res_a.json()["id"]

    # B attempts to delete A's simulation -> 404
    del_b = client.delete(f"/api/simulations/{sim_id}", headers=headers_b)
    assert del_b.status_code == 404

    # A deletes own simulation -> 200 OK
    del_a = client.delete(f"/api/simulations/{sim_id}", headers=headers_a)
    assert del_a.status_code == 200

    # Ensure it is gone
    get_a = client.get(f"/api/simulations/{sim_id}", headers=headers_a)
    assert get_a.status_code == 404


# 15. Repeated identical simulation produces identical results
def test_repeated_identical_simulation_produces_identical_results():
    baseline = BaselineFinancialMetrics(
        total_revenue_billion=648.125,
        operating_expense_billion=621.114,
        operating_income_billion=27.011,
        operating_margin_pct=4.1676,
    )
    inputs = [
        SimulationInputItem(variable_name="revenue_change_pct", assumed_value=5.0, unit="%"),
        SimulationInputItem(variable_name="operating_expense_change_pct", assumed_value=2.0, unit="%"),
    ]

    first_run = calculate_simulation_metrics(inputs, baseline)

    for _ in range(10):
        next_run = calculate_simulation_metrics(inputs, baseline)
        assert len(next_run) == len(first_run)
        for m1, m2 in zip(first_run, next_run):
            assert m1.metric_name == m2.metric_name
            assert m1.simulated_value == m2.simulated_value
            assert m1.delta_value == m2.delta_value
            assert m1.delta_percent == m2.delta_percent
            assert m1.formula == m2.formula
