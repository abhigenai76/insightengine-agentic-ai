"""Tests for domain-aware automotive report assembly and PDF generation."""
import uuid
import pytest
from datetime import datetime, timezone
from unittest.mock import MagicMock

from app.models.decision import Decision, DecisionExecutionRecord
from app.models.recommendation import (
    Recommendation,
    RecommendationOption,
    RecommendationCriterionResult,
    RecommendationEvidence,
)
from app.reporting.assembler import ReportAssembler
from app.reporting.pdf import ReportPdfGenerator
from app.reporting.provenance import REAL_PUBLIC_DATA, DERIVED_DATA, INSUFFICIENT_EVIDENCE


@pytest.fixture
def automotive_decision_fixture():
    decision_id = str(uuid.uuid4())
    decision = Decision(
        id=decision_id,
        user_id="test-user",
        title="Ford EV Portfolio – Strategic Market Focus",
        business_question="Which Ford BEV model should receive prioritized capital allocation?",
        objective="Prioritize strategic focus across Mustang Mach-E, F-150 Lightning, and E-Transit",
        department="automotive_bev",
        status="COMPLETED",
        created_at=datetime.now(timezone.utc),
    )

    # 4 Specialist records + CEO
    ceo_rec = DecisionExecutionRecord(
        id=str(uuid.uuid4()),
        decision_id=decision_id,
        agent_name="ceo",
        status="COMPLETED",
        structured_output={
            "agent": "ceo",
            "status": "COMPLETED",
            "executive_summary": "CEO plan executed across Ford EV portfolio.",
            "workflow_steps": ["step1", "step2"],
        },
    )
    fin_rec = DecisionExecutionRecord(
        id=str(uuid.uuid4()),
        decision_id=decision_id,
        agent_name="finance",
        status="COMPLETED",
        structured_output={
            "agent": "finance",
            "status": "COMPLETED",
            "executive_summary": "Audited FY2023 SEC Form 10-K disclosures indicate Ford Model e segment EBIT loss of -$4,701M offset by Ford Blue and Pro.",
            "metrics": {
                "ford_model_e_revenue_million_usd": 5897.0,
                "ford_model_e_ebit_loss_million_usd": -4701.0,
            },
            "calculations": {},
        },
    )
    mkt_rec = DecisionExecutionRecord(
        id=str(uuid.uuid4()),
        decision_id=decision_id,
        agent_name="market",
        status="COMPLETED",
        structured_output={
            "agent": "market",
            "status": "COMPLETED",
            "executive_summary": "Verified CY2023 U.S. sales show 72,608 total Ford BEVs.",
            "findings": ["E-Transit 7,672 sales (+18%)", "F-150 Lightning 24,165 (+54.7%)"],
        },
    )
    cust_rec = DecisionExecutionRecord(
        id=str(uuid.uuid4()),
        decision_id=decision_id,
        agent_name="customer",
        status="COMPLETED",
        structured_output={
            "agent": "customer",
            "status": "COMPLETED",
            "executive_summary": "NHTSA ODI complaints totaled 1,611 across 6 BEVs, with Ford BEVs at 387.",
            "findings": ["E-Transit lowest complaints (59)", "Mustang Mach-E 123 complaints"],
        },
    )
    comp_rec = DecisionExecutionRecord(
        id=str(uuid.uuid4()),
        decision_id=decision_id,
        agent_name="competitor",
        status="COMPLETED",
        structured_output={
            "agent": "competitor",
            "status": "COMPLETED",
            "executive_summary": "Ford Pro creates strong moat for E-Transit; Tesla holds scale advantage.",
            "findings": ["Tesla 1.7M Model 3/Y deliveries", "Rivian -$5,432M net loss"],
        },
    )

    records = [ceo_rec, fin_rec, mkt_rec, cust_rec, comp_rec]

    # Recommendation
    rec_id = str(uuid.uuid4())
    rec = Recommendation(
        id=rec_id,
        decision_id=decision_id,
        user_id="test-user",
        recommendation_summary="Prioritize commercial EV leadership through E-Transit and Ford Pro ecosystem.",
        confidence_score=100.0,
        confidence_level="HIGH",
        evidence_coverage_pct=100.0,
        methodology_version="METHODOLOGY_V2",
        assumptions=["Audited Form 10-K reports constitute authoritative public financial sources."],
        uncertainties=["Model-level profitability not disclosed in public filings."],
        evidence_gaps=[
            "Model-level profitability for Mustang Mach-E, F-150 Lightning, and E-Transit cannot be calculated.",
            "Competitor domestic sales denominators are unavailable from global disclosures.",
        ],
    )

    opt1 = RecommendationOption(
        id=str(uuid.uuid4()),
        recommendation_id=rec_id,
        option_id="OPT-AUTO-01",
        rank=1,
        title="Commercial Moat Prioritization (E-Transit & Ford Pro)",
        description="Allocate growth capital to commercial electric van fleet solutions.",
        composite_score=None,
        score_status="WITHHELD",
        score_reason="Available public evidence does not substantiate a defensible numerical score.",
        is_recommended=True,
    )
    opt1.criterion_results = [
        RecommendationCriterionResult(
            id=str(uuid.uuid4()),
            option_id=opt1.id,
            criterion_name="Financial Feasibility",
            weight=0.30,
            raw_score=None,
            weighted_score=None,
            calculation="Score withheld",
            provenance="INSUFFICIENT_EVIDENCE",
        )
    ]

    opt2 = RecommendationOption(
        id=str(uuid.uuid4()),
        recommendation_id=rec_id,
        option_id="OPT-AUTO-02",
        rank=2,
        title="Balanced Commercial and Truck Expansion",
        description="Expand Lightning and E-Transit simultaneously.",
        composite_score=None,
        score_status="WITHHELD",
        score_reason="Available public evidence does not substantiate a defensible numerical score.",
        is_recommended=False,
    )
    opt2.criterion_results = [
        RecommendationCriterionResult(
            id=str(uuid.uuid4()),
            option_id=opt2.id,
            criterion_name="Financial Feasibility",
            weight=0.30,
            raw_score=None,
            weighted_score=None,
            calculation="Score withheld",
            provenance="INSUFFICIENT_EVIDENCE",
        )
    ]
    rec.options = [opt1, opt2]

    rec.evidence_items = [
        RecommendationEvidence(
            id=str(uuid.uuid4()),
            recommendation_id=rec_id,
            source_id="SRC-SEC-FORD-2023-10K",
            chunk_id="DOC-SRC-SEC-FORD-2023-10K-chk-0000",
            citation="Ford Motor Company Form 10-K Annual Report FY2023 (SRC-SEC-FORD-2023-10K)",
            domain="FINANCE",
            provenance_class=REAL_PUBLIC_DATA,
        ),
        RecommendationEvidence(
            id=str(uuid.uuid4()),
            recommendation_id=rec_id,
            source_id="SRC-SEC-TSLA-2023-DELIVERIES-8K-EX99",
            chunk_id="DOC-SRC-SEC-TSLA-2023-DELIVERIES-8K-EX99-chk-0000",
            citation="Tesla, Inc. Q4 and Full Year 2023 Production and Deliveries Release (SRC-SEC-TSLA-2023-DELIVERIES-8K-EX99)",
            domain="COMPETITOR",
            provenance_class=REAL_PUBLIC_DATA,
        ),
        RecommendationEvidence(
            id=str(uuid.uuid4()),
            recommendation_id=rec_id,
            source_id="SRC-SEC-RIVN-2023-DELIVERIES-8K-EX99",
            chunk_id="WMT-10K-ITEM8-FINANCIALS",  # Intentionally stale to test reconciliation
            citation="Rivian Automotive, Inc. Q4 and Full Year 2023 Production and Deliveries Release (SRC-SEC-RIVN-2023-DELIVERIES-8K-EX99)",
            domain="COMPETITOR",
            provenance_class=REAL_PUBLIC_DATA,
        ),
    ]

    rec.risks = []

    return decision, rec, records


def test_automotive_report_assembly_sections(automotive_decision_fixture):
    decision, rec, records = automotive_decision_fixture
    assembler = ReportAssembler(decision=decision, recommendation=rec, execution_records=records, simulations=[])
    sections = assembler.assemble()

    assert assembler.is_automotive is True
    assert len(sections) == 20

    # Section 1: Executive Summary
    sec1 = sections[0]
    assert sec1.section_number == 1
    assert "Ford EV Portfolio" in sec1.content
    assert "$648,125M" not in sec1.content
    assert "Walmart" not in sec1.content

    # Section 4: Evidence Coverage
    sec4 = sections[3]
    assert sec4.section_number == 4
    assert "100.0%" in sec4.content
    assert "4 of 4 domains verified" in sec4.content
    assert "1 of 4" not in sec4.content

    # Section 6: Market Intelligence
    sec6 = sections[5]
    assert sec6.section_number == 6
    assert sec6.provenance_class == REAL_PUBLIC_DATA
    assert "72,608" in sec6.content
    assert "CPI trends" not in sec6.content

    # Section 7: Customer Behavior
    sec7 = sections[6]
    assert sec7.section_number == 7
    assert sec7.provenance_class == REAL_PUBLIC_DATA
    assert "NHTSA" in sec7.content
    assert "CSAT" not in sec7.content

    # Section 8: Competitor Intelligence
    sec8 = sections[7]
    assert sec8.section_number == 8
    assert sec8.provenance_class == REAL_PUBLIC_DATA
    assert "E-Transit" in sec8.content
    assert "Amazon / Target / Costco" not in sec8.content

    # Section 9: Financial Analysis
    sec9 = sections[8]
    assert sec9.section_number == 9
    assert sec9.provenance_class == REAL_PUBLIC_DATA
    assert "Ford Model e" in sec9.content
    assert "$648,125M" not in sec9.content
    assert "27,011M" not in sec9.content
    model_e_rows = [row for row in sec9.data["financial_table"] if row["metric"] == "Ford Model e Revenue"]
    assert len(model_e_rows) == 1
    assert model_e_rows[0]["value"] == "$5,897M"

    # Section 12 & 13: Withheld Criteria Scores
    sec12 = sections[11]
    assert sec12.data["score_status"] == "WITHHELD"
    assert sec12.data["composite_score"] is None
    for cr in sec12.data["criteria_scores"]:
        assert cr["raw_score"] is None
        assert cr["weighted_score"] is None
        assert cr["is_withheld"] is True

    # Section 15: Evidence Gaps
    sec15 = sections[14]
    assert "Model-level profitability" in sec15.content
    assert "grocery price elasticity" not in sec15.content
    assert "Amazon, Target, and Costco" not in sec15.content

    # Section 16: Confidence Assessment
    sec16 = sections[15]
    assert "100.0 / 100" in sec16.content
    assert "cannot exceed 40" not in sec16.content
    assert sec16.data["confidence_score"] == 100.0

    # Section 19: Evidence & Sources
    sec19 = sections[18]
    assert "Automotive Knowledge Base" in sec19.content
    assert "14,549" not in sec19.content
    chunked_sources = {
        "SRC-SEC-FORD-2023-10K",
        "SRC-SEC-GM-2023-10K",
        "SRC-SEC-RIVN-2023-10K",
        "SRC-SEC-TSLA-2023-10K",
        "SRC-FORD-SALES-CY2023",
    }
    for ev in sec19.data["evidence_sources"]:
        cid = ev.get("chunk_id")
        if cid:
            assert not cid.startswith("WMT-")
            assert cid.startswith("DOC-")
            assert ev["source_id"] in chunked_sources
        else:
            assert ev["source_id"] not in chunked_sources

    # Section 20: Methodology Audit
    sec20 = sections[19]
    assert sec20.data["qdrant_collection"] == "automotive_knowledge_base"


def test_automotive_pdf_generation(automotive_decision_fixture):
    decision, rec, records = automotive_decision_fixture
    assembler = ReportAssembler(decision=decision, recommendation=rec, execution_records=records, simulations=[])
    sections = assembler.assemble()

    pdf_gen = ReportPdfGenerator(
        title=f"Executive Decision Brief — {decision.title}",
        decision_id=decision.id,
        report_version=1,
        generated_at=datetime.now(timezone.utc),
        sections=sections,
        metadata_info={
            "evidence_coverage_pct": 100.0,
            "confidence_score": 100.0,
            "confidence_level": "HIGH",
            "domain": "automotive_bev",
        },
    )

    import io
    buf = io.BytesIO()
    pdf_gen.generate(buf)
    pdf_bytes = buf.getvalue()

    assert len(pdf_bytes) > 1000
    assert pdf_bytes.startswith(b"%PDF-")


def test_walmart_decision_preserves_walmart_reporting():
    decision_id = str(uuid.uuid4())
    decision = Decision(
        id=decision_id,
        user_id="test-user",
        title="Walmart Omnichannel Grocery Expansion",
        business_question="Should Walmart expand store-fulfilled grocery delivery?",
        objective="Evaluate store-fulfilled delivery",
        department="grocery_operations",
        status="COMPLETED",
        created_at=datetime.now(timezone.utc),
    )

    rec_id = str(uuid.uuid4())
    rec = Recommendation(
        id=rec_id,
        decision_id=decision_id,
        user_id="test-user",
        recommendation_summary="Disciplined margin focus for Walmart US.",
        confidence_score=35.0,
        confidence_level="PRELIMINARY_EVIDENCE_LIMITED",
        evidence_coverage_pct=25.0,
        methodology_version="METHODOLOGY_V2",
    )

    opt = RecommendationOption(
        id=str(uuid.uuid4()),
        recommendation_id=rec_id,
        option_id="OPT-WMT-01",
        rank=1,
        title="Cost Containment Strategy",
        description="Focus on internal operating productivity.",
        composite_score=78.5,
        score_status="AVAILABLE",
        is_recommended=True,
    )
    opt.criterion_results = [
        RecommendationCriterionResult(
            id=str(uuid.uuid4()),
            option_id=opt.id,
            criterion_name="Financial Return",
            weight=0.30,
            raw_score=80.0,
            weighted_score=24.0,
            calculation="80.0 * 0.30 = 24.0",
            provenance=DERIVED_DATA,
        )
    ]
    rec.options = [opt]
    rec.evidence_items = []
    rec.risks = []

    assembler = ReportAssembler(decision=decision, recommendation=rec, execution_records=[], simulations=[])
    sections = assembler.assemble()

    assert assembler.is_automotive is False
    assert len(sections) == 20

    # Check Walmart financial section
    sec9 = sections[8]
    assert "$648,125M" in sec9.content
    assert "$27,011M" in sec9.content

    # Check insufficient evidence domains
    sec6 = sections[5]
    assert sec6.provenance_class == INSUFFICIENT_EVIDENCE
    assert "retail industry benchmark reports" in sec6.content

    sec16 = sections[15]
    assert "Confidence cannot exceed 40.0/100 until multi-domain verification is achieved" in sec16.content
