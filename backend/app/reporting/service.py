"""Report Orchestration Service for InsightEngine (Phase 6).

Responsibilities:
- Validate decision ownership and completed recommendation requirement.
- Deterministically assemble 20 logical sections.
- Allocate next version safely with transaction concurrency retry logic.
- Render and persist PDF artifact under data/reports/.
- Manage secure report retrieval, deletion, and path traversal protection.
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.logging import logger
from app.models.decision import Decision
from app.models.recommendation import Recommendation
from app.models.report import Report
from app.reporting.assembler import ReportAssembler
from app.reporting.pdf import ReportPdfGenerator
from app.schemas.report import ReportSection


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _get_reports_dir() -> Path:
    """Resolve and ensure the report storage directory exists."""
    # Preferred storage location: <project_root>/data/reports
    # We resolve relative to this file: app/reporting/service.py -> backend -> project_root -> data/reports
    project_root = Path(__file__).resolve().parent.parent.parent.parent
    reports_dir = project_root / "data" / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    return reports_dir


class ReportService:
    """Service handling executive decision report compilation and lifecycle."""

    @classmethod
    def generate_report(
        cls,
        db: Session,
        decision_id: str,
        user_id: str,
        custom_title: Optional[str] = None,
    ) -> Report:
        """Generate a new versioned report for a decision with completed recommendation."""
        # 1. Validate Decision and ownership
        decision = db.execute(
            select(Decision).where(Decision.id == decision_id)
        ).scalar_one_or_none()

        if not decision or decision.user_id != user_id:
            raise ValueError(f"Decision '{decision_id}' not found or unauthorized.")

        # 2. Require existing completed recommendation
        rec = db.execute(
            select(Recommendation).where(Recommendation.decision_id == decision_id)
        ).scalar_one_or_none()

        if not rec:
            raise ValueError(
                f"Cannot generate report: Decision '{decision_id}' does not have a synthesized recommendation."
            )

        # 3. Assemble all 20 logical sections deterministically
        assembler = ReportAssembler(db=db, decision_id=decision_id)
        sections = assembler.assemble()

        report_title = custom_title or f"Executive Decision Brief — {decision.title}"
        metadata_info = {
            "confidence_score": rec.confidence_score,
            "confidence_level": rec.confidence_level,
            "evidence_coverage_pct": rec.evidence_coverage_pct,
            "methodology_version": rec.methodology_version,
            "recommended_option_id": rec.recommended_option_id,
            "domain": "automotive_bev" if assembler.is_automotive else "walmart_us",
        }

        # 4. Concurrency-safe version allocation and database insertion
        max_retries = 5
        report: Optional[Report] = None
        now = _utc_now()

        for attempt in range(max_retries):
            current_max = db.execute(
                select(func.max(Report.report_version)).where(Report.decision_id == decision_id)
            ).scalar() or 0
            allocated_version = current_max + 1

            # Prepare report model
            sections_data = [sec.model_dump() for sec in sections]
            report = Report(
                decision_id=decision_id,
                user_id=user_id,
                title=report_title,
                status="COMPLETED",
                report_version=allocated_version,
                sections_data={"sections": sections_data},
                metadata_info=metadata_info,
                generated_at=now,
                created_at=now,
                updated_at=now,
            )

            try:
                db.add(report)
                db.commit()
                db.refresh(report)
                break
            except IntegrityError:
                db.rollback()
                logger.warning(
                    "Report version conflict for decision %s on version %d. Retrying (%d/%d)...",
                    decision_id,
                    allocated_version,
                    attempt + 1,
                    max_retries,
                )
                if attempt == max_retries - 1:
                    raise RuntimeError("Failed to allocate report version after multiple concurrent retries.")

        if not report:
            raise RuntimeError("Failed to generate report entity.")

        # 5. Generate and persist PDF artifact
        reports_dir = _get_reports_dir()
        pdf_filename = f"report_{decision.id}_v{report.report_version}_{report.id[:8]}.pdf"
        pdf_full_path = reports_dir / pdf_filename

        try:
            pdf_gen = ReportPdfGenerator(
                title=report.title,
                decision_id=decision.id,
                report_version=report.report_version,
                generated_at=report.generated_at,
                sections=sections,
                metadata_info=metadata_info,
            )
            pdf_gen.generate(str(pdf_full_path))

            # Store relative or canonical path
            report.pdf_path = str(pdf_full_path.resolve())
            db.add(report)
            db.commit()
            db.refresh(report)
        except Exception as exc:
            logger.error(f"Error generating PDF for report {report.id}: {exc}")
            # Keep report record but log error

        return report

    @classmethod
    def get_reports_for_decision(
        cls,
        db: Session,
        decision_id: str,
        user_id: str,
    ) -> List[Report]:
        """List all report versions for a given decision, enforcing ownership."""
        decision = db.execute(
            select(Decision).where(Decision.id == decision_id)
        ).scalar_one_or_none()

        if not decision or decision.user_id != user_id:
            raise ValueError(f"Decision '{decision_id}' not found.")

        reports = db.execute(
            select(Report)
            .where(Report.decision_id == decision_id, Report.user_id == user_id)
            .order_by(Report.report_version.desc())
        ).scalars().all()

        return list(reports)

    @classmethod
    def get_all_reports_for_user(
        cls,
        db: Session,
        user_id: str,
    ) -> List[Report]:
        """List all reports generated by a given user."""
        reports = db.execute(
            select(Report)
            .where(Report.user_id == user_id)
            .order_by(Report.created_at.desc())
        ).scalars().all()

        return list(reports)

    @classmethod
    def get_report_by_id(
        cls,
        db: Session,
        report_id: str,
        user_id: str,
    ) -> Report:
        """Retrieve a specific report with strict ownership check."""
        report = db.execute(
            select(Report).where(Report.id == report_id)
        ).scalar_one_or_none()

        if not report or report.user_id != user_id:
            raise ValueError(f"Report '{report_id}' not found.")

        return report

    @classmethod
    def get_report_pdf_path(
        cls,
        db: Session,
        report_id: str,
        user_id: str,
    ) -> Path:
        """Safely resolve PDF path with strict ownership and path traversal validation."""
        report = cls.get_report_by_id(db=db, report_id=report_id, user_id=user_id)

        if not report.pdf_path:
            raise ValueError("PDF artifact has not been generated for this report.")

        pdf_path = Path(report.pdf_path).resolve()
        reports_dir = _get_reports_dir().resolve()

        # Strict path traversal check: the target PDF must reside within the allowed reports directory
        try:
            pdf_path.relative_to(reports_dir)
        except ValueError:
            logger.error(f"Security Alert: Path traversal attempt on report PDF: {pdf_path}")
            raise PermissionError("Access to the requested file path is forbidden.")

        if not pdf_path.is_file():
            raise FileNotFoundError("The PDF artifact file could not be found on disk.")

        return pdf_path

    @classmethod
    def delete_report(
        cls,
        db: Session,
        report_id: str,
        user_id: str,
    ) -> None:
        """Delete report record and remove associated PDF file from disk."""
        report = cls.get_report_by_id(db=db, report_id=report_id, user_id=user_id)

        # Remove PDF file if it exists
        if report.pdf_path:
            try:
                pdf_path = Path(report.pdf_path).resolve()
                reports_dir = _get_reports_dir().resolve()
                if pdf_path.is_file() and pdf_path.is_relative_to(reports_dir):
                    pdf_path.unlink(missing_ok=True)
            except Exception as exc:
                logger.warning(f"Failed to delete PDF file on disk: {exc}")

        db.delete(report)
        db.commit()
