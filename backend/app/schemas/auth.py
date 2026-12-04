"""Pydantic schemas for user authentication and authorization."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserSignupRequest(BaseModel):
    """Public user registration request.

    Notice: 'role' is intentionally NOT a field on signup.
    Public signups are strictly defaulted to USER to prevent privilege escalation.
    """

    email: EmailStr = Field(..., description="Valid user email address")
    password: str = Field(..., min_length=8, max_length=128, description="Strong user password")
    first_name: str = Field(..., min_length=1, max_length=100, description="User first name")
    last_name: str = Field(..., min_length=1, max_length=100, description="User last name")


class UserLoginRequest(BaseModel):
    """User credential login request."""

    email: EmailStr = Field(..., description="Registered user email address")
    password: str = Field(..., min_length=1, max_length=128, description="User password")


class UserResponse(BaseModel):
    """Safe user profile response.

    Strict security rule: password_hash is NEVER present in response models.
    """

    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    first_name: str
    last_name: str
    role: str
    is_active: bool
    created_at: datetime
    last_login_at: Optional[datetime] = None


class LoginResponse(BaseModel):
    """Successful authentication response."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class MessageResponse(BaseModel):
    """Simple status/confirmation response."""

    message: str


class AdminVerifyResponse(BaseModel):
    """Verification response for administrative access."""

    status: str = "verified"
    message: str
    admin_user: UserResponse
