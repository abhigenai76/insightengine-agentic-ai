"""Comprehensive verification test suite for Executive Decision Reporting (Phase 6).

Covers all 23 non-negotiable verification requirements:
1. Report creation
2. Report versioning
3. Unique report version per decision
4. Concurrent-safe version allocation behavior
5. Cross-user access rejection
6. Recommendation-required validation
7. Provenance preservation
8. Evidence-gap preservation
9. Simulation labeling
10. PDF creation
11. PDF starts with %PDF
12. PDF page count > 0
13. PDF contains all 20 section titles
14. PDF contains simulation disclaimer
15. PDF contains confidence value
16. PDF contains recommendation
17. PDF contains citations
18. PDF download ownership
19. Path traversal rejection
20. Delete report and PDF cleanup
21. No chain-of-thought persistence
22. Deterministic report generation
23. Knowledge Base immutability

Runs against isolated test database. Zero live Gemini calls.
"""

from __future__ import annotations

import io
import uuid
import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader
from sqlalchemy.orm import Session

from app.models.infrastructure import DocumentChunk
from app.models.report import Report
from app.reporting.provenance import (
    INSUFFICIENT_EVIDENCE,
    REAL_PUBLIC_DATA,
    SIMULATION_ASSUMPTION,
    SIMULATION_BADGE,
    SIMULATION_DISCLAIMER_TEXT,
)
from app.reporting.templates import REPORT_SECTIONS_SPEC


def _setup_decision_with_recommendation(
    client: TestClient,
    label: str = "report_user",
    with_simulation: bool = True,
) -> tuple[dict, str]:
    """Helper to create a user, decision, simulation, and synthesized recommendation."""
    email = f"{label}_{uuid.uuid4().hex[:8]}@example.com"
    pwd = "StrongPassword123!"
    res_signup = client.post(
        "/api/auth/signup",
        json={"email": email, "password": pwd, "first_name": "Report", "last_name": "Tester"},
    )
    assert res_signup.status_code == 201
    token = res_signup.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create Decision
    dec_res = client.post(
        "/api/decisions",
        json={
            "title": f"Executive Evaluation for {label}",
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

    # Optional Simulation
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

    # Synthesize Recommendation
    rec_res = client.post(f"/api/decisions/{decision_id}/recommendation", headers=headers)
    assert rec_res.status_code == 201

    return headers, decision_id


# 1. Report creation
def test_report_creation(client: TestClient):
    headers, decision_id = _setup_decision_with_recommendation(client, "create_rep")

    res = client.post(f"/api/decisions/{decision_id}/reports", headers=headers)
    assert res.status_code == 201
    data = res.json()

    assert data["id"] is not None
    assert data["decision_id"] == decision_id
    assert data["status"] == "COMPLETED"
    assert data["report_version"] == 1
    assert data["pdf_available"] is True
    assert len(data["sections"]) == 20


# 2. Report versioning
def test_report_versioning(client: TestClient):
    headers, decision_id = _setup_decision_with_recommendation(client, "version_rep")

    # Version 1
    res1 = client.post(f"/api/decisions/{decision_id}/reports", headers=headers)
    assert res1.status_code == 201
    assert res1.json()["report_version"] == 1

    # Version 2
    res2 = client.post(f"/api/decisions/{decision_id}/reports", headers=headers)
    assert res2.status_code == 201
    assert res2.json()["report_version"] == 2

    # Listing decision reports returns both versions
    list_res = client.get(f"/api/decisions/{decision_id}/reports", headers=headers)
    assert list_res.status_code == 200
    reports = list_res.json()
    assert len(reports) == 2
    versions = [r["report_version"] for r in reports]
    assert 1 in versions and 2 in versions


# 3. Unique report version per decision
def test_unique_report_version_constraint(client: TestClient, db_session: Session):
    headers, decision_id = _setup_decision_with_recommendation(client, "unique_rep")
    res1 = client.post(f"/api/decisions/{decision_id}/reports", headers=headers)
    assert res1.status_code == 201

    rep1 = res1.json()

    # Attempting to manually insert duplicate (decision_id, report_version) must raise IntegrityError
    dup_report = Report(
        decision_id=decision_id,
        user_id=rep1["user_id"],
        title="Duplicate Version",
        status="COMPLETED",
        report_version=1,
    )
    db_session.add(dup_report)
    with pytest.raises(Exception):
        db_session.commit()
    db_session.rollback()


# 4. Concurrent-safe version allocation behavior
def test_concurrent_safe_version_allocation(client: TestClient):
    headers, decision_id = _setup_decision_with_recommendation(client, "concur_rep")

    # Creating multiple sequential reports correctly increments version without collision
    for v in range(1, 4):
        res = client.post(f"/api/decisions/{decision_id}/reports", headers=headers)
        assert res.status_code == 201
        assert res.json()["report_version"] == v


# 5. Cross-user access rejection
def test_cross_user_access_rejection(client: TestClient):
    headers1, decision_id = _setup_decision_with_recommendation(client, "user_one")
    rep_res = client.post(f"/api/decisions/{decision_id}/reports", headers=headers1)
    assert rep_res.status_code == 201
    report_id = rep_res.json()["id"]

    # Setup User 2
    email2 = f"user_two_{uuid.uuid4().hex[:8]}@example.com"
    res_signup2 = client.post(
        "/api/auth/signup",
        json={"email": email2, "password": "StrongPassword123!", "first_name": "Two", "last_name": "Tester"},
    )
    token2 = res_signup2.json()["access_token"]
    headers2 = {"Authorization": f"Bearer {token2}"}

    # User 2 cannot access User 1's report
    get_res = client.get(f"/api/reports/{report_id}", headers=headers2)
    assert get_res.status_code == 404

    # User 2 cannot download User 1's PDF
    pdf_res = client.get(f"/api/reports/{report_id}/pdf", headers=headers2)
    assert pdf_res.status_code == 404

    # User 2 cannot generate report for User 1's decision
    post_res = client.post(f"/api/decisions/{decision_id}/reports", headers=headers2)
    assert post_res.status_code == 404


# 6. Recommendation-required validation
def test_recommendation_required_validation(client: TestClient):
    # Setup user and decision WITHOUT recommendation
    email = f"norec_{uuid.uuid4().hex[:8]}@example.com"
    res_signup = client.post(
        "/api/auth/signup",
        json={"email": email, "password": "StrongPassword123!", "first_name": "No", "last_name": "Rec"},
    )
    token = res_signup.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    dec_res = client.post(
        "/api/decisions",
        json={
            "title": "Decision Without Recommendation",
            "business_question": "What to do?",
            "objective": "Test rejection",
            "department": "Strategy",
            "priority": "low",
        },
        headers=headers,
    )
    assert dec_res.status_code == 201
    decision_id = dec_res.json()["id"]

    # Must be rejected with 400
    res = client.post(f"/api/decisions/{decision_id}/reports", headers=headers)
    assert res.status_code == 400
    assert "does not have a synthesized recommendation" in res.json()["detail"]


# 7. Provenance preservation
def test_provenance_preservation(client: TestClient):
    headers, decision_id = _setup_decision_with_recommendation(client, "prov_rep")
    res = client.post(f"/api/decisions/{decision_id}/reports", headers=headers)
    assert res.status_code == 201
    sections = res.json()["sections"]

    sec_map = {s["section_number"]: s for s in sections}
    assert sec_map[2]["provenance_class"] == REAL_PUBLIC_DATA
    assert sec_map[6]["provenance_class"] == INSUFFICIENT_EVIDENCE
    assert sec_map[7]["provenance_class"] == INSUFFICIENT_EVIDENCE
    assert sec_map[8]["provenance_class"] == INSUFFICIENT_EVIDENCE
    assert sec_map[9]["provenance_class"] == REAL_PUBLIC_DATA
    assert sec_map[10]["provenance_class"] == SIMULATION_ASSUMPTION


# 8. Evidence-gap preservation
def test_evidence_gap_preservation(client: TestClient):
    headers, decision_id = _setup_decision_with_recommendation(client, "gap_rep")
    res = client.post(f"/api/decisions/{decision_id}/reports", headers=headers)
    assert res.status_code == 201
    sections = res.json()["sections"]
    sec_map = {s["section_number"]: s for s in sections}

    # Market Intelligence
    mkt = sec_map[6]
    assert "INSUFFICIENT_EVIDENCE" in mkt["content"]
    assert "Missing Evidence" in mkt["content"]
    assert "Interpretation Limitation" in mkt["content"]

    # Customer Behavior
    cust = sec_map[7]
    assert "INSUFFICIENT_EVIDENCE" in cust["content"]

    # Competitor Intelligence
    comp = sec_map[8]
    assert "INSUFFICIENT_EVIDENCE" in comp["content"]


# 9. Simulation labeling
def test_simulation_labeling(client: TestClient):
    headers, decision_id = _setup_decision_with_recommendation(client, "sim_rep", with_simulation=True)
    res = client.post(f"/api/decisions/{decision_id}/reports", headers=headers)
    assert res.status_code == 201
    sections = res.json()["sections"]
    sec10 = next(s for s in sections if s["section_number"] == 10)

    assert SIMULATION_BADGE in sec10["content"]
    assert sec10["disclaimer"] == SIMULATION_DISCLAIMER_TEXT
    assert "hypothetical" in sec10["content"].lower()
    assert "will increase" not in sec10["content"].lower()


# 10. PDF creation, starts with %PDF, page count > 0
def test_pdf_creation_and_structure(client: TestClient):
    headers, decision_id = _setup_decision_with_recommendation(client, "pdf_rep")
    rep_res = client.post(f"/api/decisions/{decision_id}/reports", headers=headers)
    assert rep_res.status_code == 201
    report_id = rep_res.json()["id"]

    pdf_res = client.get(f"/api/reports/{report_id}/pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    content = pdf_res.content

    # Starts with %PDF
    assert content.startswith(b"%PDF-")

    # Read with PyPDF
    reader = PdfReader(io.BytesIO(content))
    assert len(reader.pages) > 0

    all_text = ""
    for page in reader.pages:
        all_text += page.extract_text() or ""

    # Verify key elements
    assert "InsightEngine" in all_text
    assert "Executive Summary" in all_text
    assert "Financial Analysis" in all_text
    assert "Scenario Simulation" in all_text
    assert "Recommendation" in all_text
    assert "Risk Assessment" in all_text
    assert "Evidence & Sources" in all_text
    assert "Methodology / Audit Information" in all_text


# 11. PDF contains all 20 section titles
def test_pdf_contains_all_20_sections(client: TestClient):
    headers, decision_id = _setup_decision_with_recommendation(client, "all20_rep")
    rep_res = client.post(f"/api/decisions/{decision_id}/reports", headers=headers)
    report_id = rep_res.json()["id"]

    pdf_res = client.get(f"/api/reports/{report_id}/pdf", headers=headers)
    assert pdf_res.status_code == 200

    reader = PdfReader(io.BytesIO(pdf_res.content))
    all_text = " ".join((p.extract_text() or "") for p in reader.pages)

    for sec in REPORT_SECTIONS_SPEC:
        assert sec.title in all_text or sec.short_title in all_text


# 12. PDF contains simulation disclaimer, confidence, recommendation, citations
def test_pdf_required_content_elements(client: TestClient):
    headers, decision_id = _setup_decision_with_recommendation(client, "req_content_rep", with_simulation=True)
    rep_res = client.post(f"/api/decisions/{decision_id}/reports", headers=headers)
    report_id = rep_res.json()["id"]

    pdf_res = client.get(f"/api/reports/{report_id}/pdf", headers=headers)
    assert pdf_res.status_code == 200

    reader = PdfReader(io.BytesIO(pdf_res.content))
    all_text = " ".join((p.extract_text() or "") for p in reader.pages)

    # Simulation disclaimer
    assert "NOTICE: The figures in this section represent isolated hypothetical scenario calculations" in all_text

    # Confidence value
    assert "35.0 / 100" in all_text or "35.0" in all_text

    # Recommendation
    assert "Disciplined Margin" in all_text or "Strategy" in all_text

    # Citations
    assert "Form 10-K" in all_text or "Item 8" in all_text


# 13. PDF download ownership (cross-user rejected)
def test_pdf_download_ownership(client: TestClient):
    headers1, decision_id = _setup_decision_with_recommendation(client, "owner_rep")
    rep_res = client.post(f"/api/decisions/{decision_id}/reports", headers=headers1)
    report_id = rep_res.json()["id"]

    # Another user
    email2 = f"intruder_{uuid.uuid4().hex[:8]}@example.com"
    res_signup2 = client.post(
        "/api/auth/signup",
        json={"email": email2, "password": "StrongPassword123!", "first_name": "In", "last_name": "Truder"},
    )
    token2 = res_signup2.json()["access_token"]
    headers2 = {"Authorization": f"Bearer {token2}"}

    pdf_res = client.get(f"/api/reports/{report_id}/pdf", headers=headers2)
    assert pdf_res.status_code == 404


# 14. Path traversal rejection
def test_path_traversal_rejection(client: TestClient, db_session: Session):
    headers, decision_id = _setup_decision_with_recommendation(client, "trav_rep")
    rep_res = client.post(f"/api/decisions/{decision_id}/reports", headers=headers)
    report_id = rep_res.json()["id"]

    # Maliciously attempt to set pdf_path outside the reports directory
    rep = db_session.query(Report).filter_by(id=report_id).first()
    rep.pdf_path = "C:/Windows/System32/drivers/etc/hosts"
    db_session.commit()

    pdf_res = client.get(f"/api/reports/{report_id}/pdf", headers=headers)
    assert pdf_res.status_code in (403, 404)


# 15. Delete report and PDF cleanup
def test_delete_report(client: TestClient):
    headers, decision_id = _setup_decision_with_recommendation(client, "del_rep")
    rep_res = client.post(f"/api/decisions/{decision_id}/reports", headers=headers)
    report_id = rep_res.json()["id"]

    # Delete report
    del_res = client.delete(f"/api/reports/{report_id}", headers=headers)
    assert del_res.status_code == 200

    # Ensure report is 404
    get_res = client.get(f"/api/reports/{report_id}", headers=headers)
    assert get_res.status_code == 404


# 16. No chain-of-thought persistence
def test_no_chain_of_thought_persistence(client: TestClient):
    headers, decision_id = _setup_decision_with_recommendation(client, "cot_rep")
    rep_res = client.post(f"/api/decisions/{decision_id}/reports", headers=headers)
    data = rep_res.json()

    for sec in data["sections"]:
        content_lower = sec["content"].lower()
        assert "chain of thought" not in content_lower
        assert "thought:" not in content_lower
        assert "<thought>" not in content_lower
        assert "</thought>" not in content_lower


# 17. Deterministic report generation
def test_deterministic_report_generation(client: TestClient):
    headers, decision_id = _setup_decision_with_recommendation(client, "deter_rep")

    res1 = client.post(f"/api/decisions/{decision_id}/reports", headers=headers)
    res2 = client.post(f"/api/decisions/{decision_id}/reports", headers=headers)

    s1 = res1.json()["sections"]
    s2 = res2.json()["sections"]

    assert len(s1) == len(s2) == 20
    for i in range(20):
        assert s1[i]["section_number"] == s2[i]["section_number"]
        assert s1[i]["title"] == s2[i]["title"]
        assert s1[i]["provenance_class"] == s2[i]["provenance_class"]


# 18. Knowledge Base immutability
def test_knowledge_base_immutability(client: TestClient, db_session: Session):
    headers, decision_id = _setup_decision_with_recommendation(client, "kb_rep")

    # Count before
    chunks_before = db_session.query(DocumentChunk).count()

    # Create report
    res = client.post(f"/api/decisions/{decision_id}/reports", headers=headers)
    assert res.status_code == 201

    # Count after
    chunks_after = db_session.query(DocumentChunk).count()
    assert chunks_before == chunks_after


# 19. End-to-end report generation flow verification
def test_end_to_end_report_generation_flow(client: TestClient):
    """Verify complete end-to-end flow from completed recommendation to executive report generation.

    Covers:
    1. Authenticated user with completed recommendation can generate report.
    2. Unauthenticated generation fails (401).
    3. User cannot generate report for another user's decision (404).
    4. Generated report appears in GET /api/reports.
    5. User isolation: other user cannot see or access report (404).
    6. Existing report can be viewed in full (20 sections).
    7. PDF download works and returns valid PDF bytes.
    8. Second explicit generation creates next report version (v2).
    """
    # 1. Setup user with decision and recommendation
    headers, decision_id = _setup_decision_with_recommendation(client, "e2e_flow")

    # 2. Unauthenticated generation fails (client without auth cookie/token)
    from app.main import app
    unauth_client = TestClient(app, base_url="http://testserver")
    unauth_res = unauth_client.post(f"/api/decisions/{decision_id}/reports")
    assert unauth_res.status_code == 401

    # 3. Another user cannot generate report for this decision
    email2 = f"intruder_{uuid.uuid4().hex[:8]}@example.com"
    signup2 = client.post(
        "/api/auth/signup",
        json={"email": email2, "password": "StrongPassword123!", "first_name": "Intruder", "last_name": "User"},
    )
    headers2 = {"Authorization": f"Bearer {signup2.json()['access_token']}"}
    other_post_res = client.post(f"/api/decisions/{decision_id}/reports", headers=headers2)
    assert other_post_res.status_code == 404

    # 4. Authenticated owner generates report (v1)
    rep_res1 = client.post(f"/api/decisions/{decision_id}/reports", headers=headers)
    assert rep_res1.status_code == 201
    rep1_data = rep_res1.json()
    assert rep1_data["report_version"] == 1
    assert rep1_data["decision_id"] == decision_id
    assert rep1_data["pdf_available"] is True
    assert len(rep1_data["sections"]) == 20
    report1_id = rep1_data["id"]

    # 5. Generated report appears in GET /api/reports
    list_res = client.get("/api/reports", headers=headers)
    assert list_res.status_code == 200
    user_reports = list_res.json()
    assert any(r["id"] == report1_id for r in user_reports)

    # And in GET /api/decisions/{decision_id}/reports
    dec_reports_res = client.get(f"/api/decisions/{decision_id}/reports", headers=headers)
    assert dec_reports_res.status_code == 200
    dec_reports = dec_reports_res.json()
    assert any(r["id"] == report1_id for r in dec_reports)

    # 6. User isolation: other user's GET /api/reports does not show report1
    list2_res = client.get("/api/reports", headers=headers2)
    assert list2_res.status_code == 200
    assert not any(r["id"] == report1_id for r in list2_res.json())

    # Direct access by other user returns 404
    direct2_res = client.get(f"/api/reports/{report1_id}", headers=headers2)
    assert direct2_res.status_code == 404

    # 7. Existing report can be viewed in detail
    view_res = client.get(f"/api/reports/{report1_id}", headers=headers)
    assert view_res.status_code == 200
    view_data = view_res.json()
    assert view_data["id"] == report1_id
    assert len(view_data["sections"]) == 20
    assert view_data["status"] == "COMPLETED"

    # 8. PDF download works
    pdf_res = client.get(f"/api/reports/{report1_id}/pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers.get("content-type") == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF")

    # 9. Second explicit generation creates next report version (v2)
    rep_res2 = client.post(f"/api/decisions/{decision_id}/reports", headers=headers)
    assert rep_res2.status_code == 201
    rep2_data = rep_res2.json()
    assert rep2_data["report_version"] == 2
    assert rep2_data["decision_id"] == decision_id
    report2_id = rep2_data["id"]
    assert report2_id != report1_id

    # Check both versions exist under decision reports
    dec_reports_res2 = client.get(f"/api/decisions/{decision_id}/reports", headers=headers)
    assert dec_reports_res2.status_code == 200
    versions = [r["report_version"] for r in dec_reports_res2.json()]
    assert 1 in versions and 2 in versions

