"""API and integration tests for Decision management and execution tracking."""

from __future__ import annotations

import uuid
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.decision import Decision, DecisionExecutionRecord
from app.models.user import User, UserRole


def test_decision_and_execution_models(db_session: Session):
    """Test creating Decision and DecisionExecutionRecord ORM instances."""
    user = User(
        email=f"dec_user_{uuid.uuid4().hex[:8]}@example.com",
        password_hash=hash_password("Password123!"),
        first_name="Dec",
        last_name="Tester",
        role=UserRole.USER.value,
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()

    decision = Decision(
        user_id=user.id,
        title="Test Expansion Strategy",
        business_question="Should Walmart expand curbside pickup in tier-2 markets?",
        objective="Analyze margin and demand potential",
        department="Merchandising",
        priority="high",
        status="PENDING",
    )
    db_session.add(decision)
    db_session.commit()

    record = DecisionExecutionRecord(
        decision_id=decision.id,
        agent_name="finance",
        status="COMPLETED",
        structured_output={"metrics": {"operating_margin": 4.17}},
    )
    db_session.add(record)
    db_session.commit()

    assert decision.id is not None
    assert record.id is not None
    assert len(decision.execution_records) == 1
    assert decision.execution_records[0].agent_name == "finance"
    assert decision.execution_records[0].status == "COMPLETED"


def test_decision_api_lifecycle_and_ownership(client: TestClient):
    """Test creating, listing, and inspecting decisions with strict user ownership."""
    # 1. Register User A
    user_a_email = f"usera_{uuid.uuid4().hex[:8]}@example.com"
    pwd = "StrongPassword123!"
    res_signup_a = client.post(
        "/api/auth/signup",
        json={
            "email": user_a_email,
            "password": pwd,
            "first_name": "User",
            "last_name": "A",
        },
    )
    assert res_signup_a.status_code == 201
    token_a = res_signup_a.json()["access_token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}

    # 2. Register User B
    user_b_email = f"userb_{uuid.uuid4().hex[:8]}@example.com"
    res_signup_b = client.post(
        "/api/auth/signup",
        json={
            "email": user_b_email,
            "password": pwd,
            "first_name": "User",
            "last_name": "B",
        },
    )
    assert res_signup_b.status_code == 201
    token_b = res_signup_b.json()["access_token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # 3. User A submits a decision request
    decision_payload = {
        "title": "Grocery Category Margin Optimization",
        "business_question": "Evaluate margin levers across Walmart US grocery categories.",
        "objective": "Preserve 24.4% gross profit rate while expanding volume",
        "department": "Strategy",
        "priority": "high",
        "domain": "walmart_us",
        "options": [
            {"id": "1", "name": "Option A", "desc": "Maintain price floors"},
            {"id": "2", "name": "Option B", "desc": "Omnichannel pickup incentives"},
        ],
        "selected_agents": ["ceo", "market", "customer", "competitor", "finance", "recommendation"],
    }

    create_res = client.post("/api/decisions", json=decision_payload, headers=headers_a)
    assert create_res.status_code == 201
    data = create_res.json()
    decision_id = data["id"]
    assert data["title"] == "Grocery Category Margin Optimization"
    assert data["status"] in ("PENDING", "RUNNING", "COMPLETED")

    # 4. User A lists decisions -> exactly 1 decision
    list_a = client.get("/api/decisions", headers=headers_a)
    assert list_a.status_code == 200
    assert len(list_a.json()) == 1
    assert list_a.json()[0]["id"] == decision_id

    # 5. User B lists decisions -> 0 decisions (Strict user ownership)
    list_b = client.get("/api/decisions", headers=headers_b)
    assert list_b.status_code == 200
    assert len(list_b.json()) == 0

    # 6. User B attempts to access User A's decision detail -> 404 Not Found
    forbidden_res = client.get(f"/api/decisions/{decision_id}", headers=headers_b)
    assert forbidden_res.status_code == 404

    # 7. Unauthenticated user attempts access -> 401 Unauthorized
    from app.main import app
    clean_client = TestClient(app, base_url="http://testserver")
    unauth_res = clean_client.get(f"/api/decisions/{decision_id}")
    assert unauth_res.status_code == 401

    # 8. User A gets detail -> 200 OK with full execution trace
    detail_res = client.get(f"/api/decisions/{decision_id}", headers=headers_a)
    assert detail_res.status_code == 200
    detail_data = detail_res.json()
    assert detail_data["id"] == decision_id
    assert detail_data["title"] == "Grocery Category Margin Optimization"
    assert "execution_records" in detail_data
    assert len(detail_data["execution_records"]) >= 1
