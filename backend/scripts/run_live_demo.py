"""Controlled Live Demonstration Script for Phase 3A.

Executes exactly ONE authenticated decision using live Gemini LLM adapter and
real Knowledge Base retrieval from the Walmart FY2024 Form 10-K.

Objective:
"Evaluate Walmart's FY2024 business performance and identify areas requiring further strategic investigation."
"""

from __future__ import annotations

import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

# Add backend to path
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(_PROJECT_ROOT / "backend"))

from sqlalchemy import select
from app.core.config import settings
from app.db.session import _require_session_factory
from app.models.user import User
from app.models.decision import Decision, DecisionExecutionRecord
from app.agents.llm import get_llm_adapter
from app.agents.graph import create_decision_graph
from app.agents.state import DecisionState
from app.services.retrieval import KnowledgeBaseRetrievalService


def run_live_demo():
    print("=" * 70)
    print("INSIGHTENGINE — PHASE 3A CONTROLLED LIVE DEMONSTRATION")
    print("=" * 70)

    # 1. Verify environment and LLM
    print(f"[1] Environment: {settings.app_env}")
    print(f"[2] Gemini Model: {settings.gemini_model}")
    print(f"[3] Database URL configured: {bool(settings.database_url)}")

    llm_adapter = get_llm_adapter("gemini")
    print(f"[4] LLM Adapter initialized: {type(llm_adapter).__name__}")
    if type(llm_adapter).__name__ != "GeminiLLMAdapter":
        print("ERROR: Expected GeminiLLMAdapter for live demonstration!")
        sys.exit(1)

    # 2. Setup user and session
    session_factory = _require_session_factory()
    db = session_factory()
    try:
        # Fetch or create an executive user
        user = db.execute(select(User).where(User.email == "admin@insightengine.local")).scalar_one_or_none()
        if not user:
            user = db.execute(select(User)).first()
            if user:
                user = user[0]
            else:
                user = User(
                    id=str(uuid.uuid4()),
                    email="analyst@insightengine.local",
                    full_name="Executive Analyst",
                    hashed_password="hashed_demo_pw",
                    role="ADMIN",
                    is_active=True,
                )
                db.add(user)
                db.commit()

        print(f"[5] Executing as User: {user.email} (ID: {user.id})")

        # 3. Create Decision record
        decision_id = f"DEC-{uuid.uuid4().hex[:8].upper()}"
        decision_title = "Evaluate Walmart's FY2024 business performance and identify areas requiring further strategic investigation."
        question = "Evaluate Walmart's FY2024 business performance and identify areas requiring further strategic investigation."
        objective = (
            "Evaluate Walmart's FY2024 operating and financial performance from the official SEC Form 10-K "
            "filing. Separate reported data from deterministic ratios, identify areas with insufficient "
            "market/customer/competitor evidence, and reconcile strategic implications."
        )

        decision = Decision(
            id=decision_id,
            user_id=user.id,
            title=decision_title,
            business_question=question,
            objective=objective,
            department="Executive Strategy",
            priority="HIGH",
            context="Enterprise FY2024 Annual Performance Review; Form 10-K grounding.",
            constraints="No hallucinated competitor/market trends. Deterministic arithmetic for all financial metrics.",
            status="PENDING",
        )
        db.add(decision)

        # Initialize execution records
        selected_agents = ["ceo_planning", "market", "customer", "competitor", "finance", "recommendation"]
        now = datetime.now(timezone.utc)
        for agent_name in selected_agents:
            rec = DecisionExecutionRecord(
                decision_id=decision.id,
                agent_name=agent_name,
                status="PENDING",
                started_at=None,
                completed_at=None,
            )
            db.add(rec)
        db.commit()
        print(f"[6] Decision registered in PostgreSQL: {decision.id} (Status: PENDING)")

        # 4. Prepare initial state and LangGraph
        retrieval_service = KnowledgeBaseRetrievalService()
        graph = create_decision_graph(
            retrieval_service=retrieval_service,
            llm_adapter=llm_adapter,
        )

        initial_state: DecisionState = {
            "decision_id": decision.id,
            "user_id": user.id,
            "title": decision.title,
            "business_question": decision.business_question,
            "objective": decision.objective,
            "department": decision.department,
            "priority": decision.priority,
            "domain": "walmart_us",
            "context": decision.context or "",
            "constraints": decision.constraints or "",
            "strategic_options": [],
            "active_agents": selected_agents,
            "retrieved_evidence": [],
            "citations": [],
            "specialist_findings": {},
            "agent_status": {},
            "agent_errors": {},
            "execution_status": "RUNNING",
            "started_at": now.isoformat(),
            "completed_at": None,
        }

        # Update decision status to RUNNING
        decision.status = "RUNNING"
        db.commit()
        print(f"[7] Dispatched LangGraph state machine... Invoking workflow nodes.")

        # 5. Execute LangGraph
        final_state = graph.invoke(initial_state)

        # 6. Persist results in PostgreSQL
        completion_time = datetime.now(timezone.utc)
        decision.status = final_state.get("execution_status", "COMPLETED")
        decision.updated_at = completion_time

        existing_records = {r.agent_name: r for r in decision.execution_records}
        specialist_findings = final_state.get("specialist_findings", {})
        agent_statuses = final_state.get("agent_status", {})
        agent_errors = final_state.get("agent_errors", {})

        for agent_name in selected_agents:
            finding = specialist_findings.get(agent_name, {})
            status_val = agent_statuses.get(agent_name, "COMPLETED")
            error_val = agent_errors.get(agent_name)

            if agent_name in existing_records:
                rec = existing_records[agent_name]
                rec.status = status_val
                rec.completed_at = completion_time
                rec.structured_output = finding
                rec.error_message = error_val

        db.commit()
        print(f"[8] LangGraph execution finished and committed to PostgreSQL! Status: {decision.status}\n")

        # 7. Print Detailed Audit of the Run
        print("=" * 70)
        print("EXECUTIVE AUDIT RESULTS")
        print("=" * 70)

        print("\n--- A. CEO PLANNING AGENT ---")
        ceo_out = specialist_findings.get("ceo_planning", {})
        print(f"Status: {agent_statuses.get('ceo_planning')}")
        print("Structured Sub-Questions:")
        for q in ceo_out.get("sub_questions", []):
            print(f"  [{q.get('agent')}] {q.get('question')}")
        print(f"Required Evidence: {ceo_out.get('required_evidence')}")

        print("\n--- B. FINANCE ANALYSIS AGENT ---")
        fin_out = specialist_findings.get("finance", {})
        print(f"Status: {agent_statuses.get('finance')}")
        print("Reported Metrics Extracted from 10-K ($M):")
        for k, v in fin_out.get("reported_metrics", {}).items():
            print(f"  {k}: ${v:,.1f}M")
        print("Deterministic Python Calculations (Zero LLM Arithmetic):")
        for k, v in fin_out.get("calculated_metrics", {}).items():
            print(f"  {k}: {v}%")
        print("Formulas Used:")
        for k, v in fin_out.get("formulas_used", {}).items():
            print(f"  {k}: {v}")
        print("Citations Attached:")
        for c in fin_out.get("citations", []):
            print(f"  - {c}")

        print("\n--- C. MARKET INTELLIGENCE AGENT ---")
        mkt_out = specialist_findings.get("market", {})
        print(f"Status: {agent_statuses.get('market')}")
        print(f"Limitations: {mkt_out.get('limitations')}")
        print(f"Missing Evidence: {mkt_out.get('missing_evidence')}")

        print("\n--- D. CUSTOMER BEHAVIOR AGENT ---")
        cust_out = specialist_findings.get("customer", {})
        print(f"Status: {agent_statuses.get('customer')}")
        print(f"Limitations: {cust_out.get('limitations')}")
        print(f"Missing Evidence: {cust_out.get('missing_evidence')}")

        print("\n--- E. COMPETITOR INTELLIGENCE AGENT ---")
        comp_out = specialist_findings.get("competitor", {})
        print(f"Status: {agent_statuses.get('competitor')}")
        print(f"Limitations: {comp_out.get('limitations')}")
        print(f"Missing Evidence: {comp_out.get('missing_evidence')}")

        print("\n--- F. RECOMMENDATION AGENT (RECONCILIATION ONLY) ---")
        rec_out = specialist_findings.get("recommendation", {})
        print(f"Status: {rec_out.get('status')}")
        print(f"Summary: {rec_out.get('summary')}")
        print("Agreements:")
        for a in rec_out.get("agreements", []):
            print(f"  - {a}")
        print("Conflicts:")
        for c in rec_out.get("conflicts", []):
            print(f"  - {c}")
        print("Limitations:")
        for l in rec_out.get("limitations", []):
            print(f"  - {l}")
        print("Unresolved Questions:")
        for u in rec_out.get("unresolved_questions", []):
            print(f"  - {u}")

        print("\n--- TOTAL CITATIONS ACCUMULATED ---")
        citations = final_state.get("citations", [])
        print(f"Count: {len(citations)}")
        for i, c in enumerate(citations[:5]):
            print(f"  [{i+1}] {c}")

        print("\n" + "=" * 70)
        print(f"DEMO RUN SUCCESSFUL: Decision ID = {decision_id}")
        print("=" * 70)

        return decision_id
    finally:
        db.close()


if __name__ == "__main__":
    run_live_demo()
