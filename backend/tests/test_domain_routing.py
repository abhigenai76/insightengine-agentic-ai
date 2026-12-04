"""Tests for Phase 2F.1: Domain-Aware API and Retrieval Routing.

Verifies:
1. Request without domain follows default "walmart_us"
2. Explicit "walmart_us" selects "walmart_knowledge_base"
3. Explicit "automotive_bev" selects "automotive_knowledge_base"
4. Alias "automotive" resolves to "automotive_bev" and selects "automotive_knowledge_base"
5. Unsupported explicit domain is rejected with validation error (422)
6. Normalized domain reaches graph state and configured retrieval service
7. Backward compatibility for Walmart decisions
"""

from unittest.mock import MagicMock, patch
import uuid
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api.routes.decisions import execute_decision_pipeline_background
from app.core.config import settings
from app.schemas.decision import DecisionCreateRequest
from app.services.retrieval import KnowledgeBaseRetrievalService


def test_decision_create_request_domain_defaults_to_walmart():
    """1. A request without a domain follows the existing Walmart default."""
    req = DecisionCreateRequest(
        title="Test Default Domain",
        business_question="Evaluate general performance drivers.",
        objective="Analyze margin levers",
    )
    assert req.domain == "walmart_us"


def test_decision_create_request_explicit_walmart():
    """2. An explicit 'walmart_us' request is accepted and preserved."""
    req = DecisionCreateRequest(
        title="Test Explicit Walmart",
        business_question="Evaluate Walmart grocery category levers.",
        objective="Preserve profit margin",
        domain="walmart_us",
    )
    assert req.domain == "walmart_us"

    # Also test 'walmart' normalization
    req2 = DecisionCreateRequest(
        title="Test Walmart Alias",
        business_question="Evaluate Walmart grocery category levers.",
        objective="Preserve profit margin",
        domain="Walmart",
    )
    assert req2.domain == "walmart_us"


def test_decision_create_request_explicit_automotive_bev():
    """3. An explicit 'automotive_bev' request is accepted."""
    req = DecisionCreateRequest(
        title="Test Explicit Automotive BEV",
        business_question="Evaluate Ford Model e electrification strategy.",
        objective="Determine strategic vehicle segment prioritization",
        domain="automotive_bev",
    )
    assert req.domain == "automotive_bev"


def test_decision_create_request_automotive_alias():
    """4. The existing 'automotive' alias resolves to 'automotive_bev'."""
    req = DecisionCreateRequest(
        title="Test Automotive Alias",
        business_question="Evaluate Ford Model e electrification strategy.",
        objective="Determine strategic vehicle segment prioritization",
        domain="Automotive",
    )
    assert req.domain == "automotive_bev"


def test_decision_create_request_rejects_unsupported_domain():
    """5. An unsupported explicit domain is rejected with validation error."""
    with pytest.raises(ValidationError) as exc_info:
        DecisionCreateRequest(
            title="Test Invalid Domain",
            business_question="Evaluate airline operations.",
            objective="Route optimization",
            domain="aviation_airline",
        )
    err = str(exc_info.value)
    assert "Unsupported domain 'aviation_airline'" in err


def test_api_domain_validation_integration(client: TestClient):
    """Test API endpoint rejection of unsupported domains and acceptance of valid ones."""
    # Register test user
    email = f"routing_test_{uuid.uuid4().hex[:8]}@example.com"
    pwd = "StrongPassword123!"
    res_signup = client.post(
        "/api/auth/signup",
        json={"email": email, "password": pwd, "first_name": "Route", "last_name": "Tester"},
    )
    assert res_signup.status_code == 201
    token = res_signup.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Case A: Unsupported domain -> 422 Unprocessable Entity
    invalid_payload = {
        "title": "Invalid Domain Test",
        "business_question": "Should we optimize flight network frequencies?",
        "objective": "Minimize aircraft turn times",
        "domain": "airline_cargo",
    }
    res_invalid = client.post("/api/decisions", json=invalid_payload, headers=headers)
    assert res_invalid.status_code == 422

    # Case B: Automotive BEV domain -> 201 Created
    auto_payload = {
        "title": "Ford BEV Segment Focus",
        "business_question": "Which vehicle platform should Ford prioritize for capital investment?",
        "objective": "Evaluate Model e capital allocation",
        "domain": "automotive_bev",
    }
    res_auto = client.post("/api/decisions", json=auto_payload, headers=headers)
    assert res_auto.status_code == 201

    # Case C: Alias 'automotive' -> 201 Created
    alias_payload = {
        "title": "Ford Electrification Review",
        "business_question": "Assess competitor positioning against Tesla Model Y.",
        "objective": "Assess EV delivery market shares",
        "domain": "automotive",
    }
    res_alias = client.post("/api/decisions", json=alias_payload, headers=headers)
    assert res_alias.status_code == 201

    # Case D: Default (no domain field) -> 201 Created
    default_payload = {
        "title": "Walmart Omnichannel Acceleration",
        "business_question": "Evaluate automated fulfillment center return on investment.",
        "objective": "Improve e-commerce delivery density",
    }
    res_default = client.post("/api/decisions", json=default_payload, headers=headers)
    assert res_default.status_code == 201


def test_worker_routing_configures_retrieval_collection_correctly():
    """6 & 7. Verify collection selection in the execution worker based on domain."""
    with patch("app.api.routes.decisions.create_decision_graph") as mock_graph_factory, \
         patch("app.api.routes.decisions._require_session_factory") as mock_sess_factory:

        # Mock DB session and decision record
        mock_db = MagicMock()
        mock_sess_factory.return_value = MagicMock(return_value=mock_db)

        mock_decision = MagicMock()
        mock_decision.id = "dec-test-routing"
        mock_decision.user_id = "user-123"
        mock_decision.title = "EV Strategy"
        mock_decision.business_question = "Which Ford EV to prioritize?"
        mock_decision.objective = "Strategic focus"
        mock_decision.department = "Strategy"
        mock_decision.priority = "high"
        mock_decision.context = None
        mock_decision.constraints = None
        mock_decision.execution_records = []
        mock_db.execute.return_value.scalar_one_or_none.return_value = mock_decision

        mock_graph = MagicMock()
        mock_graph.invoke.return_value = {
            "execution_status": "COMPLETED",
            "specialist_findings": {},
            "agent_status": {},
            "agent_errors": {},
        }
        mock_graph_factory.return_value = mock_graph

        # Scenario 1: Automotive BEV
        execute_decision_pipeline_background(
            decision_id="dec-test-routing",
            options=[],
            selected_agents=["ceo", "market"],
            domain="automotive_bev",
        )

        assert mock_graph_factory.call_count == 1
        call_kwargs = mock_graph_factory.call_args.kwargs
        retrieval_service: KnowledgeBaseRetrievalService = call_kwargs["retrieval_service"]
        assert retrieval_service is not None
        assert retrieval_service.vector_store.collection_name == "automotive_knowledge_base"

        # Verify initial_state passed to graph.invoke had normalized domain
        invoke_state = mock_graph.invoke.call_args[0][0]
        assert invoke_state["domain"] == "automotive_bev"

        # Scenario 2: Walmart US default
        mock_graph_factory.reset_mock()
        mock_graph.reset_mock()

        execute_decision_pipeline_background(
            decision_id="dec-test-routing",
            options=[],
            selected_agents=["ceo", "market"],
            domain="walmart_us",
        )

        assert mock_graph_factory.call_count == 1
        call_kwargs = mock_graph_factory.call_args.kwargs
        retrieval_service_wmt: KnowledgeBaseRetrievalService = call_kwargs["retrieval_service"]
        assert retrieval_service_wmt is not None
        assert retrieval_service_wmt.vector_store.collection_name == "walmart_knowledge_base"

        invoke_state_wmt = mock_graph.invoke.call_args[0][0]
        assert invoke_state_wmt["domain"] == "walmart_us"
