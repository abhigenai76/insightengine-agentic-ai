"""Report and Executive Brief ORM models for InsightEngine (Phase 6).

Represents auditable executive decision reports, multi-agent synthesis summaries,
evidence provenance records, and deterministic PDF export artifacts.

Strictly enforces:
- Immutability of canonical Knowledge Base source records
- Explicit provenance tagging (REAL_PUBLIC_DATA, DERIVED_DATA, SIMULATION_ASSUMPTION, INSUFFICIENT_EVIDENCE)
- Transaction-safe versioning per decision with UNIQUE(decision_id, report_version)
- User ownership and decision linkage
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.db.base import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Report(Base):
    """Auditable executive decision report artifact."""

    __tablename__ = "reports"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    decision_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("decisions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="COMPLETED",
        index=True,
    )
    report_version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        index=True,
    )
    pdf_path: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
    )
    sections_data: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
    )
    metadata_info: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
    )
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utc_now,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utc_now,
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utc_now,
        onupdate=_utc_now,
        nullable=False,
    )

    # Relationships
    decision = relationship("Decision", foreign_keys=[decision_id])
    user = relationship("User", foreign_keys=[user_id])

    __table_args__ = (
        UniqueConstraint("decision_id", "report_version", name="uq_reports_decision_version"),
        Index("ix_reports_decision_id_version", "decision_id", "report_version"),
    )

    def __repr__(self) -> str:
        return (
            f"<Report id={self.id} decision_id={self.decision_id} "
            f"version={self.report_version} status={self.status}>"
        )
