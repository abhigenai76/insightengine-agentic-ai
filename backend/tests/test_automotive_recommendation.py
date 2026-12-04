"""Comprehensive tests for Automotive Recommendation Agent & Decision Synthesis (Phase 2F.7).

Verifies all 12 required areas:
1. Automotive domain dispatch and unchanged Walmart recommendation behavior.
2. Synthesis of all required specialist findings (Market, Customer, Competitor, Finance).
3. Correct handling of contradictory or incomplete evidence.
4. Segment-specific comparisons without cross-segment substitution.
5. Correct use of canonical financial figures and accounting labels.
6. No allocation of segment financials to individual vehicle models.
7. No fabricated competitor sales, market share, complaint rates, reliability rankings, or profitability.
8. Preservation of citations, provenance, temporal scope, and source-backed limitations.
9. Clear separation of verified facts, derived figures, interpretations, and unknowns.
10. Compatibility with existing graph, state, API response, and report interfaces.
11. Domain isolation and rejection of silent Walmart retrieval fallback.
12. Preservation of deterministic finance/simulation engine.
"""

from __future__ import annotations

import math
import uuid
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.agents.graph import create_decision_graph
from app.agents.recommendation import (
    CRITERIA_WEIGHTS,
    _calculate_evidence_support_score,
    run_recommendation_agent_node,
    synthesize_decision_recommendation,
)
from app.agents.state import DecisionState
from app.models.decision import Decision, DecisionExecutionRecord
from app.models.recommendation import Recommendation
from app.models.simulation import Simulation


def _setup_automotive_decision_with_trace(
    client: TestClient,
    label: str = "auto_rec_user",
    with_full_trace: bool = True,
) -> tuple[dict, str]:
    """Helper to create user, decision, and automotive specialist execution trace."""
    email = f"{label}_{uuid.uuid4().hex[:8]}@example.com"
    pwd = "StrongPassword123!"
    res_signup = client.post(
        "/api/auth/signup",
        json={"email": email, "password": pwd, "first_name": "Auto", "last_name": "Tester"},
    )
    assert res_signup.status_code == 201
    token = res_signup.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    dec_res = client.post(
        "/api/decisions",
        json={
            "title": "Ford Electric Vehicle Portfolio Strategic Focus",
            "business_question": (
                "Which Ford EV product or product segment should Ford prioritize for strategic investment "
                "and market focus, based on verified market performance, customer-reported product issues, "
                "competitive positioning, and Ford's financial capacity?"
            ),
            "objective": "Determine capital investment and market focus priorities across Ford BEVs.",
            "department": "Corporate Strategy",
            "priority": "high",
            "domain": "automotive_bev",
            "options": [
                {"id": "1", "name": "Commercial Synergy Strategy", "desc": "Focus on E-Transit and Ford Pro"},
                {"id": "2", "name": "Retail Volume Strategy", "desc": "Discount Mach-E and Lightning"},
            ],
            "selected_agents": ["market", "customer", "competitor", "finance"],
        },
        headers=headers,
    )
    assert dec_res.status_code == 201
    decision_id = dec_res.json()["id"]

    if with_full_trace:
        # We populate specialist execution records directly
        from app.db.session import _require_session_factory
        session_factory = _require_session_factory()
        with session_factory() as db:
            records = [
                DecisionExecutionRecord(
                    decision_id=decision_id,
                    agent_name="market",
                    status="COMPLETED",
                    structured_output={
                        "agent": "market",
                        "executive_summary": "Ford delivered 72,608 BEVs in CY2023 (+17.9% YoY) across Mach-E (40,771), Lightning (24,165), and E-Transit (7,672).",
                        "findings": [
                            "Ford Mustang Mach-E achieved 40,771 sales (+3.3% YoY) in U.S. domestic sales (SRC-FORD-SALES-CY2023).",
                            "Ford F-150 Lightning achieved 24,165 sales (+54.7% YoY) in U.S. domestic sales.",
                            "Ford E-Transit achieved 7,672 sales (+18.0% YoY) and reported sales leadership in America per Ford release.",
                            "Tesla reported 1,739,707 combined Model 3/Y global customer deliveries (SRC-SEC-TSLA-2023-10K).",
                            "Rivian reported 50,122 total company-wide global customer deliveries (SRC-SEC-RIVN-2023-10K).",
                        ],
                        "citations": [
                            "[Ford U.S. Sales CY2023 (SRC-FORD-SALES-CY2023) — REAL_PUBLIC_DATA]",
                            "[EPA Fuel Economy Guide MY2023 (SRC-EPA-FUELECONOMY-MY2023) — REAL_PUBLIC_DATA]",
                        ],
                    },
                ),
                DecisionExecutionRecord(
                    decision_id=decision_id,
                    agent_name="customer",
                    status="COMPLETED",
                    structured_output={
                        "agent": "customer",
                        "executive_summary": "F-150 Lightning has 205 complaints; Mach-E has 123; E-Transit has 59 complaints across Ford BEV portfolio (total 387 in canonical dataset).",
                        "findings": [
                            "Mustang Mach-E: 123 NHTSA complaints and 6 recalls in canonical dataset (SRC-NHTSA-COMPLAINTS-FORD-MACHE-MY2023); contactor recalls 22V412000 and 23V687000 apply to specified 2021-2022 MY vehicles.",
                            "F-150 Lightning: 205 NHTSA complaints and 2 recalls including 2023 battery cell fire risk 23V168000 covering 18 vehicles (SRC-NHTSA-COMPLAINTS-FORD-F150LIGHTNING-MY2023).",
                            "E-Transit: 59 NHTSA complaints across Ford BEV portfolio, 1 recall, and Not Rated safety rating (SRC-NHTSA-COMPLAINTS-FORD-ETRANSIT-MY2023).",
                            "NHTSA complaints are voluntary consumer submissions, not defect prevalence or customer satisfaction surveys.",
                        ],
                        "citations": [
                            "[NHTSA Complaints Ford Mustang Mach-E MY2023 (SRC-NHTSA-COMPLAINTS-FORD-MACHE-MY2023) — REAL_PUBLIC_DATA]",
                            "[NHTSA Recalls Ford F-150 Lightning MY2023 (SRC-NHTSA-RECALLS-FORD-F150LIGHTNING-MY2023) — REAL_PUBLIC_DATA]",
                            "[NHTSA NCAP Safety Ratings Ford Mustang Mach-E MY2023 (SRC-NHTSA-SAFETY-FORD-MACHE-MY2023) — REAL_PUBLIC_DATA]",
                        ],
                    },
                ),
                DecisionExecutionRecord(
                    decision_id=decision_id,
                    agent_name="competitor",
                    status="COMPLETED",
                    structured_output={
                        "agent": "competitor",
                        "executive_summary": "Tesla achieved $14,974.0M consolidated net income ($14,997.0M common); Rivian holds $10,468.0M liquidity ($9,368.0M cash and short-term investments).",
                        "findings": [
                            "Tesla consolidated net income was $14,974.0 million (with $14,997.0 million attributable to common stockholders).",
                            "Rivian held $7,857.0 million in cash and cash equivalents, $9,368.0 million in cash and short-term investments, and $10,468.0 million total liquidity.",
                            "Tesla Model 3/Y global deliveries of 1,739,707 units represent combined volume, not standalone Model Y.",
                            "Rivian global deliveries of 50,122 units represent company-wide volume, not standalone R1T or EDV 700.",
                        ],
                        "citations": [
                            "[Tesla, Inc. Form 10-K FY2023 (SRC-SEC-TSLA-2023-10K), Item 8 — REAL_PUBLIC_DATA]",
                            "[Rivian Automotive, Inc. Form 10-K FY2023 (SRC-SEC-RIVN-2023-10K), Item 8 — REAL_PUBLIC_DATA]",
                        ],
                    },
                ),
                DecisionExecutionRecord(
                    decision_id=decision_id,
                    agent_name="finance",
                    status="COMPLETED",
                    structured_output={
                        "agent": "finance",
                        "executive_summary": "Ford generated $14,918.0M operating cash flow, $8,236.0M CapEx, and $6,682.0M derived free cash flow ($6,801.0M company adjusted FCF). Model e EBIT loss of -$4,701.0M.",
                        "findings": [
                            "Ford consolidated revenue was $176,191.0M, net income $4,329.0M, operating cash flow $14,918.0M, CapEx $8,236.0M, derived FCF $6,682.0M, and company adjusted FCF $6,801.0M (SRC-SEC-FORD-2023-10K).",
                            "Ford Pro generated $58,058.0M revenue and $7,222.0M EBIT (12.44% margin).",
                            "Ford Model e recorded $5,897.0M revenue, -$4,701.0M EBIT loss, and $2,861.0M CapEx across 116.0k wholesales.",
                            "Combined Ford Blue ($7,462.0M) and Ford Pro ($7,222.0M) EBIT ($14,684.0M) is 3.12x Model e EBIT loss as an arithmetic comparison.",
                            "Model e financials are aggregate segment disclosures and cannot be allocated to individual vehicle lines.",
                        ],
                        "citations": [
                            "[Ford Motor Company Form 10-K FY2023 (SRC-SEC-FORD-2023-10K), Items 7 & 8 — REAL_PUBLIC_DATA]",
                        ],
                    },
                ),
            ]
            db.add_all(records)
            db.commit()

    return headers, decision_id


# ── 1. Domain Dispatch and Unchanged Walmart Recommendation Behavior ─────────

def test_automotive_domain_dispatch_and_walmart_isolation(client: TestClient):
    """1. Verify explicit 'automotive_bev' routes to automotive synthesis while Walmart remains unchanged."""
    # A. Automotive domain
    headers_auto, dec_auto = _setup_automotive_decision_with_trace(client, "dispatch_auto")
    res_auto = client.post(f"/api/decisions/{dec_auto}/recommendation", headers=headers_auto)
    assert res_auto.status_code == 201
    data_auto = res_auto.json()
    assert "OPT-AUTO-1" in [opt["option_id"] for opt in data_auto["options"]]
    assert "Ford" in data_auto["recommendation_summary"]
    assert "E-Transit" in data_auto["recommendation_summary"]

    # B. Walmart domain (Default)
    email_wmt = f"wmt_dispatch_{uuid.uuid4().hex[:8]}@example.com"
    pwd = "StrongPassword123!"
    res_signup_wmt = client.post("/api/auth/signup", json={"email": email_wmt, "password": pwd, "first_name": "W", "last_name": "T"})
    token_wmt = res_signup_wmt.json()["access_token"]
    h_wmt = {"Authorization": f"Bearer {token_wmt}"}

    dec_wmt = client.post(
        "/api/decisions",
        json={
            "title": "Walmart Margin Floor Defense",
            "business_question": "Evaluate margin levers in retail grocery.",
            "objective": "Preserve 4.17% margin floor",
            "domain": "walmart_us",
            "options": [{"id": "1", "name": "Opt A", "desc": "Preserve margin"}],
            "selected_agents": ["finance"],
        },
        headers=h_wmt,
    ).json()["id"]

    res_wmt = client.post(f"/api/decisions/{dec_wmt}/recommendation", headers=h_wmt)
    assert res_wmt.status_code == 201
    data_wmt = res_wmt.json()
    assert "OPT-1" in [opt["option_id"] for opt in data_wmt["options"]]
    assert "Walmart" in data_wmt["recommendation_summary"]
    assert "OPT-AUTO-1" not in [opt["option_id"] for opt in data_wmt["options"]]


# ── 2. Synthesis of All Required Specialist Findings ─────────────────────────

def test_synthesis_of_all_required_specialist_findings(client: TestClient):
    """2. Verify recommendation synthesizes Market, Customer, Competitor, and Finance findings."""
    headers, dec_id = _setup_automotive_decision_with_trace(client, "synthesis_test")
    res = client.post(f"/api/decisions/{dec_id}/recommendation", headers=headers)
    assert res.status_code == 201
    data = res.json()

    summary = data["recommendation_summary"]
    # Market
    assert "7,672 units" in summary or "E-Transit" in summary
    assert "40,771 units" in summary or "Mach-E" in summary
    # Customer
    assert "59" in summary or "complaint" in summary
    assert "HVBJB" in summary or "recalls" in summary
    # Competitor
    assert "Tesla" in summary
    # Finance
    assert "14,918" in summary or "6,682" in summary
    assert "Model e" in summary

    # Confidence and coverage reflects 4/4 completed domains
    assert data["confidence_level"] == "HIGH"
    assert data["evidence_coverage_pct"] == 100.0


# ── 3. Correct Handling of Contradictory or Incomplete Evidence ───────────────

def test_correct_handling_of_contradictory_or_incomplete_evidence(client: TestClient):
    """3. Verify handling of tension between sales volume and warranty/complaint volumes."""
    headers, dec_id = _setup_automotive_decision_with_trace(client, "tradeoff_test")
    res = client.post(f"/api/decisions/{dec_id}/recommendation", headers=headers)
    assert res.status_code == 201
    data = res.json()

    # Counterarguments reflect the trade-off of Mach-E volume vs quality
    counterargs = " ".join(data["counterarguments"])
    assert "Mach-E" in counterargs
    assert "volume" in counterargs.lower() or "market share" in counterargs.lower()

    # Evidence gaps disclose absent model-level margins
    gaps = " ".join(data["evidence_gaps"])
    assert "model-level profitability" in gaps.lower() or "margins" in gaps.lower()


# ── 4. Segment-Specific Comparisons Without Cross-Segment Substitution ────────

def test_segment_specific_comparisons_without_cross_substitution(client: TestClient):
    """4. Verify 3 comparison groups are evaluated without substituting across segments."""
    headers, dec_id = _setup_automotive_decision_with_trace(client, "segment_comp")
    res = client.post(f"/api/decisions/{dec_id}/recommendation", headers=headers)
    assert res.status_code == 201
    summary = res.json()["recommendation_summary"]

    # 1. Commercial Electric Vans: E-Transit vs Rivian EDV
    assert "Commercial Electric Vans" in summary
    assert "E-Transit" in summary

    # 2. Electric Pickups: F-150 Lightning
    assert "Electric Pickups" in summary
    assert "F-150 Lightning" in summary

    # 3. Electric SUVs: Mustang Mach-E vs Tesla Model Y
    assert "Electric SUVs" in summary
    assert "Mustang Mach-E" in summary
    assert "Tesla Model Y" in summary


# ── 5. Correct Use of Canonical Financial Figures and Accounting Labels ───────

def test_correct_use_of_canonical_financial_figures_and_labels(client: TestClient):
    """5. Verify canonical financial values and accounting labels from Phase 2F.6.3."""
    headers, dec_id = _setup_automotive_decision_with_trace(client, "fin_labels")
    res = client.post(f"/api/decisions/{dec_id}/recommendation", headers=headers)
    assert res.status_code == 201
    data = res.json()

    opt1 = data["options"][0]
    fin_imp = opt1["financial_implications"]
    assert fin_imp["consolidated_operating_cash_flow_million"] == 14918.0
    assert fin_imp["consolidated_capex_million"] == 8236.0
    assert fin_imp["consolidated_derived_free_cash_flow_million"] == 6682.0
    assert fin_imp["baseline_model_e_ebit_loss_million"] == -4701.0
    assert fin_imp["baseline_ford_pro_ebit_million"] == 7222.0

    # Criterion calculation string checks
    fin_crit = next(c for c in opt1["criterion_results"] if c["criterion_name"] == "Financial Impact")
    assert "14,918" in fin_crit["calculation"]
    assert "6,682" in fin_crit["calculation"]
    assert "3.12x" in fin_crit["calculation"]
    assert "arithmetic comparison" in fin_crit["calculation"]


# ── 6. No Allocation of Segment Financials to Individual Models ───────────────

def test_no_allocation_of_segment_financials_to_individual_models(client: TestClient):
    """6. Asserts Model e segment EBIT loss is not allocated to Mach-E, Lightning, or E-Transit."""
    headers, dec_id = _setup_automotive_decision_with_trace(client, "no_alloc")
    res = client.post(f"/api/decisions/{dec_id}/recommendation", headers=headers)
    assert res.status_code == 201
    data = res.json()

    # Check evidence gaps explicitly state non-allocation rule
    gaps_str = " ".join(data["evidence_gaps"])
    assert "not disclose model-level profitability" in gaps_str.lower() or "model-level" in gaps_str.lower()

    # Risk 4 explicitly highlights this limitation
    risk_4 = next((r for r in data["risks"] if "RISK-AUTO-04" in r["risk_id"] or "Evidence" in r["category"]), None)
    assert risk_4 is not None
    assert "cannot be allocated" in risk_4["evidence_gap"] or "aggregate segment figures" in risk_4["evidence_gap"]


# ── 7. No Fabricated Competitor Sales, Market Share, or Reliability Rankings ──

def test_no_fabricated_competitor_sales_market_share_or_rankings(client: TestClient):
    """7. Confirms Tesla Model 3/Y is global combined, Rivian is company-wide, and no fabricated shares."""
    headers, dec_id = _setup_automotive_decision_with_trace(client, "no_fabrication")
    res = client.post(f"/api/decisions/{dec_id}/recommendation", headers=headers)
    assert res.status_code == 201
    data = res.json()

    summary = data["recommendation_summary"]
    # Model 3/Y is acknowledged as global
    assert "1,739,707 global" in summary or "global Model 3/Y" in summary

    # E-Transit sales leadership is explicitly attributed
    assert "per Ford release" in summary

    # Competitor evidence gap affirms lack of model-level deliveries
    gaps_str = " ".join(data["evidence_gaps"])
    assert "combined or company-wide deliveries" in gaps_str.lower() or "standalone model y" in gaps_str.lower()


# ── 8. Preservation of Citations, Provenance, and Limitations ─────────────────

def test_preservation_of_citations_provenance_and_limitations(client: TestClient):
    """8. Verifies evidence items carry proper source_ids and REAL_PUBLIC_DATA provenance."""
    headers, dec_id = _setup_automotive_decision_with_trace(client, "provenance_check")
    res = client.post(f"/api/decisions/{dec_id}/recommendation", headers=headers)
    assert res.status_code == 201
    data = res.json()

    evidence_items = data["evidence_items"]
    assert len(evidence_items) >= 4
    source_ids = [ev["source_id"] for ev in evidence_items]
    assert any("SRC-FORD-SALES" in s for s in source_ids)
    assert any("SRC-NHTSA" in s for s in source_ids)
    assert any("SRC-SEC-FORD" in s for s in source_ids)

    for ev in evidence_items:
        assert ev["provenance_class"] == "REAL_PUBLIC_DATA"
        assert ev["domain"] == "automotive_bev"


# ── 9. Clear Separation of Verified Facts, Derived Figures, and Unknowns ──────

def test_clear_separation_of_facts_derived_figures_and_unknowns(client: TestClient):
    """9. Verifies separation of facts, derived metrics, assumptions, and uncertainties."""
    headers, dec_id = _setup_automotive_decision_with_trace(client, "separation_check")
    res = client.post(f"/api/decisions/{dec_id}/recommendation", headers=headers)
    assert res.status_code == 201
    data = res.json()

    # Assumptions and Uncertainties are non-empty and well-structured
    assert len(data["assumptions"]) >= 3
    assert len(data["uncertainties"]) >= 3
    assert len(data["evidence_gaps"]) >= 3
    assert len(data["supporting_factors"]) >= 3

    # Criteria provenance classes
    opt1 = data["options"][0]
    for crit in opt1["criterion_results"]:
        assert crit["provenance"] in ("REAL_PUBLIC_DATA", "DERIVED_DATA", "SIMULATION_ASSUMPTION", "INSUFFICIENT_EVIDENCE")


# ── 10. Compatibility with Existing Graph, State, and API Interfaces ──────────

def test_compatibility_with_graph_state_and_api_interfaces(db_session: Session):
    """10. Verifies LangGraph reconciliation node execution for automotive state."""
    state: DecisionState = {
        "decision_id": "DEC-AUTO-GRAPH-TEST",
        "user_id": "user-test",
        "title": "Ford EV Prioritization",
        "business_question": "Which EV product segment should Ford prioritize?",
        "objective": "Capital allocation strategy",
        "department": "Strategy",
        "priority": "high",
        "domain": "automotive_bev",
        "context": None,
        "constraints": None,
        "strategic_options": [],
        "active_agents": ["market", "customer", "competitor", "finance"],
        "retrieved_evidence": {},
        "citations": [
            "[Ford U.S. Sales CY2023 (SRC-FORD-SALES-CY2023) — REAL_PUBLIC_DATA]",
            "[Ford Motor Company Form 10-K FY2023 (SRC-SEC-FORD-2023-10K) — REAL_PUBLIC_DATA]",
        ],
        "specialist_findings": {
            "market": {
                "agent": "market",
                "status": "COMPLETED",
                "executive_summary": "Ford BEV sales totaled 72,608 units in CY2023.",
                "findings": ["E-Transit: 7,672 sales (+18.0%)."],
                "citations": ["[Ford U.S. Sales CY2023 (SRC-FORD-SALES-CY2023) — REAL_PUBLIC_DATA]"],
            },
            "finance": {
                "agent": "finance",
                "status": "COMPLETED",
                "executive_summary": "Model e recorded -$4,701M EBIT loss.",
                "findings": ["Ford Pro generated $7,222M EBIT."],
                "citations": ["[Ford Motor Company Form 10-K FY2023 (SRC-SEC-FORD-2023-10K) — REAL_PUBLIC_DATA]"],
            },
        },
        "agent_status": {
            "market": "COMPLETED",
            "finance": "COMPLETED",
        },
        "agent_errors": {},
        "execution_status": "RUNNING",
        "started_at": None,
        "completed_at": None,
    }

    # Execute reconciliation node
    result = run_recommendation_agent_node(state)
    assert result["agent_status"]["recommendation"] == "RECONCILIATION_ONLY"
    assert "recommendation" in result["specialist_findings"]

    rec_finding = result["specialist_findings"]["recommendation"]
    assert "Ford" in rec_finding["executive_summary"]
    assert "Model e" in rec_finding["executive_summary"]
    assert len(rec_finding["findings"]) > 0


# ── 11. Domain Isolation and Rejection of Silent Walmart Fallback ──────────────

def test_domain_isolation_no_silent_walmart_fallback(db_session: Session):
    """11. Direct synthesis with automotive domain produces automotive recommendation, not Walmart."""
    # Create an automotive decision directly
    dec = Decision(
        id="DEC-AUTO-ISOLATION",
        user_id="user-auto-iso",
        title="Ford Electrification Review",
        business_question="Which Ford EV product line to prioritize?",
        objective="Strategy assessment",
        status="COMPLETED",
    )
    rec_fin = DecisionExecutionRecord(
        decision_id="DEC-AUTO-ISOLATION",
        agent_name="finance",
        status="COMPLETED",
        structured_output={
            "metrics": {"model_e_ebit": -4701.0},
            "citations": ["[Ford Form 10-K (SRC-SEC-FORD-2023-10K) — REAL_PUBLIC_DATA]"],
        },
    )
    db_session.add_all([dec, rec_fin])
    db_session.commit()

    rec = synthesize_decision_recommendation(
        decision_id="DEC-AUTO-ISOLATION",
        user_id="user-auto-iso",
        db=db_session,
        domain="automotive_bev",
    )

    # Must be automotive, not Walmart
    assert rec.options[0].option_id == "OPT-AUTO-1"
    assert "Ford" in rec.recommendation_summary
    assert "Walmart" not in rec.recommendation_summary
    for opt in rec.options:
        assert "Walmart" not in opt.title
        assert "Walmart" not in opt.description


# ── 12. Preservation of Deterministic Finance/Simulation Engine ───────────────

def test_preservation_of_deterministic_scoring_and_weights():
    """12. Verifies CRITERIA_WEIGHTS sum to 1.0 and deterministic arithmetic calculation."""
    assert math.isclose(sum(CRITERIA_WEIGHTS.values()), 1.0, rel_tol=1e-5)

    specialist_status = {
        "finance": "COMPLETED",
        "market": "COMPLETED",
        "customer": "COMPLETED",
        "competitor": "COMPLETED",
    }
    score, calc, prov = _calculate_evidence_support_score(specialist_status, domain="automotive_bev")
    assert score == 100.0
    assert "4/4" in calc
    assert "automotive" in calc
    assert prov == "REAL_PUBLIC_DATA"


# ── 13. Phase 2F.7.1 Factual Integrity & Citation Validation ───────────────────

def test_automotive_recommendation_factual_integrity_and_verification(client: TestClient):
    """Phase 2F.7.1: Verify factual corrections, exact registered citations, and score withholding."""
    headers, dec_id = _setup_automotive_decision_with_trace(client, "phase2f71_test")
    res = client.post(f"/api/decisions/{dec_id}/recommendation", headers=headers)
    assert res.status_code == 201
    data = res.json()

    summary = data["recommendation_summary"]

    # 1. Sales & Growth: E-Transit 7,672 units (+18.0%); never 7,721
    assert "7,672 units" in summary
    assert "+18.0%" in summary
    assert "7,721" not in summary

    # 2. Canonical Complaints: Mach-E 123, Lightning 205, E-Transit 59; never 448 or 140
    assert "123" in summary
    assert "205" in summary
    assert "59" in summary
    assert "448" not in summary
    assert "140" not in summary

    # Check across options and risks
    all_text = summary + " " + " ".join(
        opt["description"] + " " + opt["rationale"] + " " + opt["customer_implications"]
        for opt in data["options"]
    ) + " " + " ".join(r["description"] for r in data["risks"])
    assert "448" not in all_text
    assert "140" not in all_text

    # 3. Recall Identifiers: Lightning 23V168000 (18 vehicles); never 23V088000 or 23V768000
    assert "23V168000" in all_text
    assert "23V088000" not in all_text
    assert "23V768000" not in all_text
    # Mach-E contactor recall discloses 2021-2022 scope
    assert "2021-2022" in all_text

    # 4. Vehicle Specifications & Regulatory: 126-mile is not labeled as EPA-certified
    assert "126-mile EPA" not in all_text
    assert "EPA range" not in all_text.lower() or "absent from light-duty epa" in all_text.lower()
    assert "FMVSS exemption" not in all_text

    # 5. Exact Registered Citations: verify against source registry
    evidence_items = data["evidence_items"]
    registered_source_ids = {ev["source_id"] for ev in evidence_items}
    # Invalid identifiers must NOT appear
    invalid_ids = [
        "SRC-EPA-FE-MY2023-2024",
        "SRC-NHTSA-CMP-FORD-BEV",
        "SRC-NHTSA-RCL-FORD-BEV",
        "SRC-EPA-2023-MY-FE-GUIDE",
        "SRC-NHTSA-COMPLAINTS-2023",
        "SRC-NHTSA-RECALLS-2023",
        "SRC-NHTSA-NCAP-2023",
    ]
    for inv in invalid_ids:
        assert inv not in registered_source_ids
        for ev in evidence_items:
            assert inv not in ev["citation"]

    # Valid registered source IDs must be present
    assert "SRC-FORD-SALES-CY2023" in registered_source_ids
    assert "SRC-EPA-FUELECONOMY-MY2023" in registered_source_ids
    assert any("SRC-NHTSA-COMPLAINTS" in s for s in registered_source_ids)
    assert any("SRC-NHTSA-RECALLS" in s for s in registered_source_ids)
    assert "SRC-SEC-FORD-2023-10K" in registered_source_ids

    # 6. Scores: arbitrary numerical composites 82.8/100 and 53.0/100 are NOT claimed in summary
    assert "82.8/100" not in summary
    assert "53.0/100" not in summary
    assert "withheld" in summary.lower() or "qualitative" in summary.lower()

    # 7. Phase 2F.7.2: Verify composite_score is None (null) and not 0.0
    for opt in data["options"]:
        assert opt["composite_score"] is None, f"Option {opt['option_id']} exposed numerical composite score"
        assert opt["score_status"] == "WITHHELD"
        assert opt["score_reason"] == "Available public evidence does not substantiate a defensible numerical composite score."
    assert data["score_status"] == "WITHHELD"
    assert data["score_reason"] == "Available public evidence does not substantiate a defensible numerical composite score."


# ── 14. Phase 2F.7.2 Recommendation Score Availability Semantic Correction ────

def test_automotive_recommendation_withheld_score_representation_and_serialization(client: TestClient):
    """Phase 2F.7.2: Verify withheld scores are None/null, not 0.0, and status/reason survive serialization."""
    headers, dec_id = _setup_automotive_decision_with_trace(client, "phase2f72_test")

    # 1. POST synthesis response
    res_post = client.post(f"/api/decisions/{dec_id}/recommendation", headers=headers)
    assert res_post.status_code == 201
    post_data = res_post.json()

    assert post_data["score_status"] == "WITHHELD"
    assert post_data["score_reason"] == "Available public evidence does not substantiate a defensible numerical composite score."

    for opt in post_data["options"]:
        assert opt["composite_score"] is None, f"Option {opt['option_id']} exposed composite_score={opt['composite_score']}"
        assert opt["composite_score"] != 0.0
        assert opt["score_status"] == "WITHHELD"
        assert opt["score_reason"] == "Available public evidence does not substantiate a defensible numerical composite score."

    # 2. GET retrieval response survives serialization identically
    res_get = client.get(f"/api/decisions/{dec_id}/recommendation", headers=headers)
    assert res_get.status_code == 200
    get_data = res_get.json()

    assert get_data["score_status"] == "WITHHELD"
    assert get_data["score_reason"] == "Available public evidence does not substantiate a defensible numerical composite score."

    for opt in get_data["options"]:
        assert opt["composite_score"] is None
        assert opt["composite_score"] != 0.0
        assert opt["score_status"] == "WITHHELD"
        assert opt["score_reason"] == "Available public evidence does not substantiate a defensible numerical composite score."

    # 3. Qualitative recommendation content and evidence remain fully intact
    summary = get_data["recommendation_summary"]
    assert "Option 1" in summary
    assert "E-Transit" in summary
    assert "7,672 units" in summary
    assert "+18.0%" in summary
    assert "59" in summary
    assert "123" in summary
    assert "205" in summary
    assert "23V168000" in summary
    assert "14,918" in summary
    assert "6,682" in summary

    # Citations and evidence
    evidence_items = get_data["evidence_items"]
    registered_source_ids = {ev["source_id"] for ev in evidence_items}
    assert "SRC-FORD-SALES-CY2023" in registered_source_ids
    assert "SRC-EPA-FUELECONOMY-MY2023" in registered_source_ids
    assert "SRC-SEC-FORD-2023-10K" in registered_source_ids
    assert not any("448" in ev["citation"] or "140" in ev["citation"] for ev in evidence_items)


def test_walmart_recommendation_preserves_deterministic_scoring_behavior(client: TestClient):
    """Phase 2F.7.2: Verify Walmart recommendations retain numeric deterministic scores and AVAILABLE status."""
    email_wmt = f"wmt_pres_{uuid.uuid4().hex[:8]}@example.com"
    pwd = "StrongPassword123!"
    res_signup = client.post("/api/auth/signup", json={"email": email_wmt, "password": pwd, "first_name": "W", "last_name": "P"})
    assert res_signup.status_code == 201
    h_wmt = {"Authorization": f"Bearer {res_signup.json()['access_token']}"}

    dec_res = client.post(
        "/api/decisions",
        json={
            "title": "Walmart Margin Floor Defense",
            "business_question": "Evaluate margin levers in retail grocery.",
            "objective": "Preserve 4.17% margin floor",
            "domain": "walmart_us",
            "options": [
                {"id": "1", "name": "Disciplined Strategy", "desc": "Preserve margin floor"},
                {"id": "2", "name": "Discount Strategy", "desc": "Subsidize delivery"},
            ],
            "selected_agents": ["finance"],
        },
        headers=h_wmt,
    )
    assert dec_res.status_code == 201
    dec_id = dec_res.json()["id"]

    res_post = client.post(f"/api/decisions/{dec_id}/recommendation", headers=h_wmt)
    assert res_post.status_code == 201
    data = res_post.json()

    assert data["score_status"] == "AVAILABLE"
    assert data["score_reason"] is None

    opt1 = data["options"][0]
    opt2 = data["options"][1]

    # Numeric scores preserved and not None
    assert opt1["composite_score"] is not None
    assert isinstance(opt1["composite_score"], float)
    assert math.isclose(opt1["composite_score"], 69.9, abs_tol=0.5)
    assert opt1["score_status"] == "AVAILABLE"
    assert opt1["score_reason"] is None

    assert opt2["composite_score"] is not None
    assert isinstance(opt2["composite_score"], float)
    assert math.isclose(opt2["composite_score"], 46.0, abs_tol=1.5)
    assert opt2["score_status"] == "AVAILABLE"
    assert opt2["score_reason"] is None


def test_automotive_executive_report_renders_score_withheld(client: TestClient):
    """Phase 2F.7.2: Verify report assembler renders 'Score withheld' rather than 0.0 for automotive options."""
    headers, dec_id = _setup_automotive_decision_with_trace(client, "rep_withheld_test")
    res_rec = client.post(f"/api/decisions/{dec_id}/recommendation", headers=headers)
    assert res_rec.status_code == 201

    res_rep = client.post(
        f"/api/decisions/{dec_id}/reports",
        json={"title": "Automotive BEV Portfolio Strategic Assessment"},
        headers=headers,
    )
    assert res_rep.status_code == 201
    rep_data = res_rep.json()

    sections = rep_data["sections"]
    sec12 = next(s for s in sections if s["section_number"] == 12)
    sec13 = next(s for s in sections if s["section_number"] == 13)

    # Section 12 content must display Score withheld rather than 0.0
    assert "Score withheld" in sec12["content"]
    assert "Composite Score: 0.0" not in sec12["content"]
    assert sec12["data"]["composite_score"] is None
    assert sec12["data"]["score_status"] == "WITHHELD"

    # Section 13 content must display Score withheld for alternative options
    assert "Score withheld" in sec13["content"]
    assert "Composite Score: 0.0" not in sec13["content"]


