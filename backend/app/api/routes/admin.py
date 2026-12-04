"""Admin API routes: verification and administrative authorization foundation."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import require_admin
from app.models.user import User
from app.schemas.auth import AdminVerifyResponse, UserResponse

router = APIRouter(prefix="/admin", tags=["Administration"])


@router.get(
    "/verify",
    response_model=AdminVerifyResponse,
    summary="Verify administrator privileges",
)
def verify_admin(
    admin_user: User = Depends(require_admin),
) -> AdminVerifyResponse:
    """Protected endpoint verifying that caller holds active ADMIN privileges.

    Returns 403 Forbidden for standard USER role or unauthenticated callers.
    """
    return AdminVerifyResponse(
        status="verified",
        message="Administrator authorization verified successfully.",
        admin_user=UserResponse.model_validate(admin_user),
    )
