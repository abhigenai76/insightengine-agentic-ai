"""Pydantic schemas for Executive Decision Reports (Phase 6)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class ReportSection(BaseModel):
    """Structured representation of a single logical report section."""

    model_config = ConfigDict(from_attributes=True)

    section_number: int = Field(..., description="Section ordinal number (1-20)")
    title: str = Field(..., description="Formal section header title")
    provenance_class: str = Field(
        ...,
        description="Section-level provenance classification (REAL_PUBLIC_DATA, DERIVED_DATA, SIMULATION_ASSUMPTION, INSUFFICIENT_EVIDENCE)",
    )
    content: str = Field(..., description="Primary narrative or structured summary text")
    data: Optional[Dict[str, Any]] = Field(default=None, description="Section-specific structured payload")
    citations: Optional[List[Dict[str, Any]]] = Field(default=None, description="Audited citations and source references")
    disclaimer: Optional[str] = Field(default=None, description="Mandatory audit or hypothetical disclaimer banner")


class ReportCreateRequest(BaseModel):
    """Request payload for generating a report."""

    title: Optional[str] = Field(default=None, description="Optional custom title for the executive brief")


class ReportSummaryResponse(BaseModel):
    """Summary representation for reports list views."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    decision_id: str
    user_id: str
    title: str
    status: str
    report_version: int
    generated_at: datetime
    created_at: datetime
    updated_at: datetime
    pdf_available: bool = True
    confidence_score: Optional[float] = None
    evidence_coverage_pct: Optional[float] = None


class ReportDetailResponse(BaseModel):
    """Detailed representation of an executive decision report including all 20 sections."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    decision_id: str
    user_id: str
    title: str
    status: str
    report_version: int
    generated_at: datetime
    created_at: datetime
    updated_at: datetime
    sections: List[ReportSection]
    metadata_info: Dict[str, Any]
    pdf_available: bool = True


class ReportAuditMetadata(BaseModel):
    """Methodological audit metadata embedded in the final report section."""

    report_id: str
    decision_id: str
    user_id: str
    report_version: int
    generated_at: datetime
    confidence_score: float
    confidence_level: str
    evidence_coverage_pct: float
    synthesis_methodology_version: str
    dataset_truth_store: str
    provenance_classes_used: List[str]
    human_in_the_loop_requirement: str
