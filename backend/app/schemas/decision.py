"""Pydantic schemas for Decision API requests and responses."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrategicOptionInput(BaseModel):
    """Option alternative under evaluation."""

    id: str
    name: str
    desc: str


class DecisionCreateRequest(BaseModel):
    """Payload to submit and initiate a strategic decision analysis."""

    title: str = Field(..., min_length=3, max_length=255, description="Decision brief title")
    business_question: str = Field(..., min_length=10, description="Core business question")
    objective: str = Field(..., min_length=5, description="Primary business objective")
    department: str = Field(default="Strategy", max_length=100)
    priority: str = Field(default="medium", max_length=50)
    domain: str = Field(
        default="walmart_us",
        max_length=100,
        description="Business domain: 'walmart_us' or 'automotive_bev' (alias 'automotive')",
    )
    context: Optional[str] = Field(default=None, description="Scope, background context")
    constraints: Optional[str] = Field(default=None, description="Fiduciary, operational constraints")
    options: List[StrategicOptionInput] = Field(default_factory=list)
    selected_agents: List[str] = Field(
        default_factory=lambda: ["ceo", "market", "customer", "competitor", "finance", "recommendation"]
    )

    @field_validator("domain")
    @classmethod
    def validate_and_normalize_domain(cls, v: str) -> str:
        """Validate and normalize supported business domains.
        
        Supported domains:
        - walmart_us (default)
        - automotive_bev (with 'automotive' as documented alias)
        """
        raw = (v or "").strip().lower()
        if raw in ("", "walmart_us", "walmart"):
            return "walmart_us"
        if raw in ("automotive_bev", "automotive"):
            return "automotive_bev"
        raise ValueError(
            f"Unsupported domain '{v}'. Supported domains: 'walmart_us', 'automotive_bev' (alias 'automotive')."
        )


class AgentExecutionResponse(BaseModel):
    """Execution status and structured output for an individual agent."""

    id: str
    agent_name: str
    status: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    structured_output: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class DecisionSummaryResponse(BaseModel):
    """Summary representation for listing decision records."""

    id: str
    user_id: str
    title: str
    business_question: str
    objective: str
    department: str
    priority: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DecisionDetailResponse(BaseModel):
    """Complete detail of a strategic decision run, including all specialist traces."""

    id: str
    user_id: str
    title: str
    business_question: str
    objective: str
    department: str
    priority: str
    context: Optional[str] = None
    constraints: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime
    execution_records: List[AgentExecutionResponse] = Field(default_factory=list)
    citations: List[str] = Field(default_factory=list)
    findings: Dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(from_attributes=True)
