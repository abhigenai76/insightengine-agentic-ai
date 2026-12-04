"""Executive Decision Report API endpoints (Phase 6)."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import require_authenticated_user
from app.core.logging import logger
from app.db.session import get_db
from app.models.user import User
from app.reporting.service import ReportService
from app.schemas.report import (
    ReportCreateRequest,
    ReportDetailResponse,
    ReportSection,
    ReportSummaryResponse,
)

router = APIRouter(tags=["Reports"])


@router.post(
    "/decisions/{decision_id}/reports",
    response_model=ReportDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate a versioned Executive Decision Report",
)
def create_report(
    decision_id: str,
    body: Optional[ReportCreateRequest] = None,
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> ReportDetailResponse:
    """Compile and persist an auditable 20-section Executive Decision Report with PDF export."""
    custom_title = body.title if body else None

    try:
        report = ReportService.generate_report(
            db=db,
            decision_id=decision_id,
            user_id=current_user.id,
            custom_title=custom_title,
        )
    except ValueError as val_err:
        logger.warning("Report generation rejected: %s", val_err)
        # Check if it was because decision not found vs recommendation missing
        err_msg = str(val_err)
        if "not found" in err_msg.lower():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Decision '{decision_id}' not found.",
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=err_msg,
        )
    except Exception as exc:
        logger.exception("Unexpected error generating report for decision %s: %s", decision_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while generating the executive report.",
        )

    sections_list = [
        ReportSection.model_validate(s)
        for s in (report.sections_data.get("sections", []) if report.sections_data else [])
    ]

    return ReportDetailResponse(
        id=report.id,
        decision_id=report.decision_id,
        user_id=report.user_id,
        title=report.title,
        status=report.status,
        report_version=report.report_version,
        generated_at=report.generated_at,
        created_at=report.created_at,
        updated_at=report.updated_at,
        sections=sections_list,
        metadata_info=report.metadata_info or {},
        pdf_available=bool(report.pdf_path),
    )


@router.get(
    "/decisions/{decision_id}/reports",
    response_model=List[ReportSummaryResponse],
    summary="List all report versions for a decision",
)
def list_decision_reports(
    decision_id: str,
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> List[ReportSummaryResponse]:
    """Retrieve all report versions generated for a specific decision owned by the user."""
    try:
        reports = ReportService.get_reports_for_decision(
            db=db,
            decision_id=decision_id,
            user_id=current_user.id,
        )
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Decision '{decision_id}' not found.",
        )

    return [
        ReportSummaryResponse(
            id=r.id,
            decision_id=r.decision_id,
            user_id=r.user_id,
            title=r.title,
            status=r.status,
            report_version=r.report_version,
            generated_at=r.generated_at,
            created_at=r.created_at,
            updated_at=r.updated_at,
            pdf_available=bool(r.pdf_path),
            confidence_score=(r.metadata_info or {}).get("confidence_score"),
            evidence_coverage_pct=(r.metadata_info or {}).get("evidence_coverage_pct"),
        )
        for r in reports
    ]


@router.get(
    "/reports",
    response_model=List[ReportSummaryResponse],
    summary="List all executive reports for authenticated user",
)
def list_user_reports(
    decision_id: Optional[str] = Query(None, description="Filter by decision ID"),
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> List[ReportSummaryResponse]:
    """Retrieve all reports owned by the authenticated user."""
    if decision_id:
        try:
            reports = ReportService.get_reports_for_decision(
                db=db,
                decision_id=decision_id,
                user_id=current_user.id,
            )
        except ValueError:
            return []
    else:
        reports = ReportService.get_all_reports_for_user(
            db=db,
            user_id=current_user.id,
        )

    return [
        ReportSummaryResponse(
            id=r.id,
            decision_id=r.decision_id,
            user_id=r.user_id,
            title=r.title,
            status=r.status,
            report_version=r.report_version,
            generated_at=r.generated_at,
            created_at=r.created_at,
            updated_at=r.updated_at,
            pdf_available=bool(r.pdf_path),
            confidence_score=(r.metadata_info or {}).get("confidence_score"),
            evidence_coverage_pct=(r.metadata_info or {}).get("evidence_coverage_pct"),
        )
        for r in reports
    ]


@router.get(
    "/reports/{report_id}",
    response_model=ReportDetailResponse,
    summary="Retrieve report detail including all 20 sections",
)
def get_report(
    report_id: str,
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> ReportDetailResponse:
    """Retrieve complete report artifact with strict user isolation."""
    try:
        report = ReportService.get_report_by_id(
            db=db,
            report_id=report_id,
            user_id=current_user.id,
        )
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Report '{report_id}' not found.",
        )

    sections_list = [
        ReportSection.model_validate(s)
        for s in (report.sections_data.get("sections", []) if report.sections_data else [])
    ]

    return ReportDetailResponse(
        id=report.id,
        decision_id=report.decision_id,
        user_id=report.user_id,
        title=report.title,
        status=report.status,
        report_version=report.report_version,
        generated_at=report.generated_at,
        created_at=report.created_at,
        updated_at=report.updated_at,
        sections=sections_list,
        metadata_info=report.metadata_info or {},
        pdf_available=bool(report.pdf_path),
    )


@router.get(
    "/reports/{report_id}/pdf",
    summary="Download the compiled report PDF artifact",
)
def download_report_pdf(
    report_id: str,
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    """Stream authorized PDF export with path traversal protections."""
    try:
        pdf_path = ReportService.get_report_pdf_path(
            db=db,
            report_id=report_id,
            user_id=current_user.id,
        )
    except ValueError as val_err:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(val_err),
        )
    except PermissionError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden file access attempt.",
        )
    except FileNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The requested PDF document file is not found on disk.",
        )

    filename = f"InsightEngine_Report_{report_id[:8]}.pdf"
    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        filename=filename,
    )


@router.delete(
    "/reports/{report_id}",
    summary="Delete an executive report artifact",
)
def delete_report(
    report_id: str,
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> dict:
    """Delete report record and clean up associated disk files."""
    try:
        ReportService.delete_report(
            db=db,
            report_id=report_id,
            user_id=current_user.id,
        )
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Report '{report_id}' not found.",
        )

    return {"status": "SUCCESS", "message": f"Report '{report_id}' successfully deleted."}
