"""Authentication API routes: signup, login, logout, and current user profile."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_authenticated_user
from app.core.config import settings
from app.core.security import (
    create_access_token,
    hash_password,
    validate_password_strength,
    verify_password,
)
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.auth import (
    LoginResponse,
    MessageResponse,
    UserLoginRequest,
    UserResponse,
    UserSignupRequest,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _set_auth_cookie(response: Response, token: str) -> None:
    """Set HTTP-only authentication cookie with appropriate security flags."""
    max_age_seconds = settings.jwt_access_token_expire_minutes * 60
    response.set_cookie(
        key=settings.cookie_name,
        value=token,
        max_age=max_age_seconds,
        expires=max_age_seconds,
        httponly=True,
        samesite=settings.cookie_samesite,
        secure=settings.cookie_secure,
        path="/",
    )


def _clear_auth_cookie(response: Response) -> None:
    """Clear authentication cookie upon logout."""
    response.delete_cookie(
        key=settings.cookie_name,
        path="/",
        samesite=settings.cookie_samesite,
    )


@router.post(
    "/signup",
    response_model=LoginResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new public user account",
)
def signup(
    body: UserSignupRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> LoginResponse:
    """Register a new user account.

    Security guarantees:
    - Enforces password strength rules.
    - New accounts are strictly assigned USER role (client cannot specify ADMIN).
    - Stores only bcrypt password hash.
    - Sets secure HTTP-only session cookie.
    """
    # 1. Validate password strength
    try:
        validate_password_strength(body.password)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    # 2. Check for duplicate email
    normalized_email = body.email.strip().lower()
    existing_user = db.execute(
        select(User).where(User.email == normalized_email)
    ).scalar_one_or_none()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    # 3. Create user record strictly with USER role
    new_user = User(
        email=normalized_email,
        password_hash=hash_password(body.password),
        first_name=body.first_name.strip(),
        last_name=body.last_name.strip(),
        role=UserRole.USER.value,
        is_active=True,
        last_login_at=datetime.now(timezone.utc),
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    # 4. Issue token and set cookie
    token = create_access_token(
        subject=new_user.id,
        role=new_user.role,
        email=new_user.email,
    )
    _set_auth_cookie(response, token)

    return LoginResponse(
        access_token=token,
        token_type="bearer",
        user=UserResponse.model_validate(new_user),
    )


@router.post(
    "/login",
    response_model=LoginResponse,
    summary="Authenticate with email and password",
)
def login(
    body: UserLoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> LoginResponse:
    """Authenticate an existing user.

    Security guarantees:
    - Safe uniform error message preventing user enumeration.
    - Verifies password with constant-time bcrypt comparison.
    - Checks account active status.
    - Updates last_login_at timestamp.
    """
    normalized_email = body.email.strip().lower()
    user = db.execute(
        select(User).where(User.email == normalized_email)
    ).scalar_one_or_none()

    # Constant-time comparison check; generic error message prevents enumeration
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated.",
        )

    # Update last login
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)

    # Issue token and set cookie
    token = create_access_token(
        subject=user.id,
        role=user.role,
        email=user.email,
    )
    _set_auth_cookie(response, token)

    return LoginResponse(
        access_token=token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Log out and clear session cookie",
)
def logout(response: Response) -> MessageResponse:
    """Clear session cookie and terminate active browser session."""
    _clear_auth_cookie(response)
    return MessageResponse(message="Logged out successfully.")


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get profile of authenticated user",
)
def get_me(
    current_user: User = Depends(require_authenticated_user),
) -> UserResponse:
    """Return profile data for caller. Requires valid cookie or Bearer token."""
    return UserResponse.model_validate(current_user)
