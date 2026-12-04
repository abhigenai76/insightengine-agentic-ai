"""Data provenance classification, validation, and presentation formatting (Phase 6).

Strictly enforces AGENTS.md rules:
- REAL_PUBLIC_DATA: Disclosed public source information with direct citation.
- DERIVED_DATA: Deterministic calculation or transformation of public source data.
- SIMULATION_ASSUMPTION: User-defined hypothetical input; never real-world operational truth.
- SYNTHETIC_DATA: Explicitly labeled mock/test data; not present in production audit records.
- INSUFFICIENT_EVIDENCE: Explicit classification when domain knowledge base evidence is absent.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Set

# Non-negotiable provenance classifications
REAL_PUBLIC_DATA = "REAL_PUBLIC_DATA"
DERIVED_DATA = "DERIVED_DATA"
SIMULATION_ASSUMPTION = "SIMULATION_ASSUMPTION"
SYNTHETIC_DATA = "SYNTHETIC_DATA"
INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"

VALID_PROVENANCE_CLASSES: Set[str] = {
    REAL_PUBLIC_DATA,
    DERIVED_DATA,
    SIMULATION_ASSUMPTION,
    SYNTHETIC_DATA,
    INSUFFICIENT_EVIDENCE,
}

# Standardized presentation badges
SIMULATION_BADGE = "SIMULATION · HYPOTHETICAL · USER-DEFINED ASSUMPTION"
DERIVED_BADGE = "DERIVED · DETERMINISTIC BACKEND CALCULATION"
OBSERVED_BADGE = "OBSERVED · SEC FORM 10-K PUBLIC FILING"
INSUFFICIENT_BADGE = "INSUFFICIENT EVIDENCE · AUDIT RESTRICTION"

SIMULATION_DISCLAIMER_TEXT = (
    "NOTICE: The figures in this section represent isolated hypothetical scenario calculations "
    "produced deterministically from user-defined assumptions. They do NOT constitute financial "
    "forecasts, internal operational metrics, or observed real-world performance."
)


def validate_provenance_class(provenance: str) -> str:
    """Validate that the provenance classification is an approved AGENTS.md constant."""
    if provenance not in VALID_PROVENANCE_CLASSES:
        raise ValueError(
            f"Invalid provenance class '{provenance}'. Must be one of: {sorted(VALID_PROVENANCE_CLASSES)}"
        )
    return provenance


def format_provenance_badge(provenance_class: str) -> str:
    """Return a formatted visual badge label for presentation layers."""
    if provenance_class == SIMULATION_ASSUMPTION:
        return SIMULATION_BADGE
    elif provenance_class == DERIVED_DATA:
        return DERIVED_BADGE
    elif provenance_class == REAL_PUBLIC_DATA:
        return OBSERVED_BADGE
    elif provenance_class == INSUFFICIENT_EVIDENCE:
        return INSUFFICIENT_BADGE
    return provenance_class


def convert_speculative_framing(
    text: str,
    assumption_desc: str = "user-defined hypothetical assumptions",
) -> str:
    """Ensure simulation statements use strict hypothetical framing rather than predictive claims."""
    # Replace predictive patterns like "Walmart will increase" with "under hypothetical assumptions..."
    patterns = [
        (r"\bWalmart will\b", "Under hypothetical scenario assumptions, Walmart would"),
        (r"\brevenue will increase\b", "revenue would increase under the assumed parameters"),
        (r"\boperating income will be\b", "operating income would equal"),
        (r"\bwe forecast\b", "the deterministic simulation calculates"),
        (r"\bwe predict\b", "under the hypothetical scenario"),
    ]
    formatted = text
    for pat, repl in patterns:
        formatted = re.sub(pat, repl, formatted, flags=re.IGNORECASE)
    return formatted
