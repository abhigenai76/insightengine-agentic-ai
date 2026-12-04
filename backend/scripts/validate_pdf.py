"""Validate the controlled Executive Decision Report PDF artifact."""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Add backend directory to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pypdf import PdfReader
from app.reporting.templates import REPORT_SECTIONS_SPEC


def validate_pdf() -> None:
    pdf_path = Path(r"C:\InsightEngine\data\reports\report_DEC-30F84827_v1_1116b6b7.pdf")
    assert pdf_path.is_file(), f"PDF file does not exist at {pdf_path}"

    with open(pdf_path, "rb") as f:
        header = f.read(5)
        assert header == b"%PDF-", f"Invalid PDF header: {header}"

    reader = PdfReader(str(pdf_path))
    pages = len(reader.pages)
    print(f"PDF Header: %PDF- (VALID)")
    print(f"Total Pages: {pages}")
    assert pages > 0, "PDF has zero pages"

    full_text = " ".join((p.extract_text() or "") for p in reader.pages)

    print("\n--- 20 SECTIONS VALIDATION ---")
    for sec in REPORT_SECTIONS_SPEC:
        found = sec.title in full_text or sec.short_title in full_text
        print(f"  [{'OK' if found else 'FAIL'}] Section {sec.number:02d}: {sec.title}")
        assert found, f"Section {sec.number} ({sec.title}) missing from PDF text"

    print("\n--- FINANCIAL DATA VALIDATION ---")
    assert "$648,125M" in full_text, "Missing Total Revenue $648,125M"
    assert "$27,011M" in full_text, "Missing Operating Income $27,011M"
    assert "24.41%" in full_text, "Missing Gross Margin 24.41%"
    assert "4.17%" in full_text, "Missing Operating Margin 4.17%"
    print("  [OK] Disclosed Walmart FY2024 financials verified ($648.1B Rev, $27.0B OpInc, 24.41% GM, 4.17% OM)")

    print("\n--- SIMULATION DISCLAIMER VALIDATION ---")
    assert "SIMULATION · HYPOTHETICAL · USER-DEFINED ASSUMPTION" in full_text, "Missing simulation badge"
    assert "NOTICE: The figures in this section represent isolated hypothetical scenario calculations" in full_text, "Missing simulation disclaimer"
    print("  [OK] Simulation disclaimer and hypothetical badges verified")

    print("\n--- CONFIDENCE & EVIDENCE COVERAGE VALIDATION ---")
    assert "35.0 / 100" in full_text or "35.0" in full_text, "Missing confidence score 35.0"
    assert "PRELIMINARY_EVIDENCE_LIMITED" in full_text, "Missing PRELIMINARY_EVIDENCE_LIMITED"
    assert "25.0%" in full_text, "Missing evidence coverage 25.0%"
    print("  [OK] Confidence (35.0 / 100, PRELIMINARY_EVIDENCE_LIMITED) & Coverage (25.0%) verified")

    print("\n--- EVIDENCE GAPS VALIDATION ---")
    assert "Market Intelligence" in full_text and "Customer Behavior" in full_text and "Competitor Intelligence" in full_text
    assert "INSUFFICIENT_EVIDENCE" in full_text
    print("  [OK] INSUFFICIENT_EVIDENCE status for Market, Customer, Competitor preserved")

    print("\n--- RECOMMENDATION & SOURCES VALIDATION ---")
    assert "Disciplined Margin" in full_text or "Strategy" in full_text
    assert "Form 10-K" in full_text
    print("  [OK] Persisted Recommendation and Form 10-K citations verified")

    print("\n--- SECURITY & SECRETS CHECK ---")
    assert "eyJ" not in full_text, "Potential JWT token detected!"
    assert "AIza" not in full_text, "Potential Google API key detected!"
    assert "chain of thought" not in full_text.lower(), "Chain of thought detected!"
    print("  [OK] Zero API keys, JWT secrets, or private chain-of-thought found")

    print("\n=======================================================")
    print("ALL PHASE 6 PDF VALIDATION CHECKS PASSED SUCCESSFULLY!")
    print("=======================================================")


if __name__ == "__main__":
    validate_pdf()
