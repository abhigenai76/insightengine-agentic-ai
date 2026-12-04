"""Report presentation structure, tokens, and templates (Phase 6).

Defines the exact 20 logical sections of the InsightEngine Executive Decision Report,
along with styling tokens, visual typography standards, and color palettes.
Contains no business logic or calculations.
"""

from __future__ import annotations

from typing import Any, Dict, List, NamedTuple


class SectionMeta(NamedTuple):
    number: int
    title: str
    short_title: str
    default_provenance: str
    description: str


REPORT_SECTIONS_SPEC: List[SectionMeta] = [
    SectionMeta(1, "Executive Summary", "Exec Summary", "DERIVED_DATA", "High-level strategic briefing synthesizing core findings, recommended posture, and evidence bounds."),
    SectionMeta(2, "Decision Context", "Context", "REAL_PUBLIC_DATA", "Organizational and business background framing the decision request."),
    SectionMeta(3, "Objective & Business Question", "Objective", "REAL_PUBLIC_DATA", "Core strategic inquiry, department boundaries, and explicit evaluation criteria."),
    SectionMeta(4, "Evidence Coverage", "Coverage", "DERIVED_DATA", "Quantitative audit of accessible versus missing domain knowledge base information."),
    SectionMeta(5, "CEO / Strategic Planning Analysis", "CEO Planning", "DERIVED_DATA", "Decomposition, strategic coordination, and objective alignment synthesis."),
    SectionMeta(6, "Market Intelligence", "Market Intel", "INSUFFICIENT_EVIDENCE", "Industry trends, macroeconomic indicators, and public market reports."),
    SectionMeta(7, "Customer Behavior", "Customer Intel", "INSUFFICIENT_EVIDENCE", "Consumer review sentiment, price sensitivity, and shopper segment signals."),
    SectionMeta(8, "Competitor Intelligence", "Competitor Intel", "INSUFFICIENT_EVIDENCE", "Peer retailer positioning, competitive pricing pressure, and threat vectors."),
    SectionMeta(9, "Financial Analysis", "Financial Analysis", "REAL_PUBLIC_DATA", "SEC Form 10-K reported metrics, margins, cost structures, and deterministic ratios."),
    SectionMeta(10, "Scenario Simulation", "Scenario Simulation", "SIMULATION_ASSUMPTION", "Deterministic what-if scenario testing under user-defined hypothetical inputs."),
    SectionMeta(11, "Cross-Agent Findings", "Cross-Agent", "DERIVED_DATA", "Reconciliation of specialist findings, concordances, and domain contradictions."),
    SectionMeta(12, "Recommendation", "Primary Strategy", "DERIVED_DATA", "Evidence-grounded recommended option, composite score, and strategic justification."),
    SectionMeta(13, "Alternative Strategies", "Alternatives", "DERIVED_DATA", "Secondary evaluated options, comparative trade-offs, and rank ordering."),
    SectionMeta(14, "Risk Assessment", "Risk Audit", "DERIVED_DATA", "Audited operational, financial, and market risks with concrete mitigation plans."),
    SectionMeta(15, "Evidence Gaps", "Evidence Gaps", "INSUFFICIENT_EVIDENCE", "Unverified claims, missing domain data, and strategic blinds spots requiring future research."),
    SectionMeta(16, "Confidence Assessment", "Confidence", "DERIVED_DATA", "Multi-factor audit rating explaining why confidence is limited or high."),
    SectionMeta(17, "Assumptions", "Assumptions", "DERIVED_DATA", "Core baseline and governance assumptions underpinning all conclusions."),
    SectionMeta(18, "Limitations", "Limitations", "DERIVED_DATA", "Analytical constraints, historical data cutoffs, and strict non-operational scope."),
    SectionMeta(19, "Evidence & Sources", "Evidence & Sources", "REAL_PUBLIC_DATA", "Exact SEC Form 10-K filing citations, chunk identifiers, and document metadata."),
    SectionMeta(20, "Methodology / Audit Information", "Methodology & Audit", "DERIVED_DATA", "Deterministic synthesis version, criteria weights, system verification, and sign-off."),
]

# Editorial Color Palette (Restrained Enterprise)
COLORS = {
    "primary": "#0A2540",        # Deep Navy / Midnight
    "secondary": "#20639B",      # Slate Blue
    "accent": "#00838F",         # Cyan / Teal
    "accent_light": "#E0F7FA",   # Very soft cyan
    "dark": "#1A1F36",           # Dark charcoal for primary text
    "body": "#3C4257",           # Neutral slate for body text
    "muted": "#697386",          # Muted gray for metadata and captions
    "light_bg": "#F7FAFC",       # Warm off-white for table alternations
    "card_bg": "#FFFFFF",        # White for panel backgrounds
    "border": "#E3E8EE",         # Crisp light gray border
    "danger": "#D93F4C",         # Controlled red for high risks
    "danger_bg": "#FDF2F2",      # Soft red
    "warning": "#F59E0B",        # Amber
    "warning_bg": "#FEF3C7",     # Soft amber
    "success": "#0E9F6E",        # Emerald
    "success_bg": "#DEF7EC",     # Soft emerald
}
