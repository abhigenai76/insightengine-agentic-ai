"""Security utilities: password hashing, strength validation, and JWT handling.

Follows strict safety principles:
- No hardcoded secret fallbacks: fails safely if JWT_SECRET is missing or < 32 characters.
- Bcrypt hashing for password storage.
- Password strength enforcement (length, upper, lower, digits, symbols).
- Token generation and verification.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import bcrypt
import jwt

from app.core.config import settings


def _require_jwt_secret() -> str:
    """Return JWT secret from settings; fail safely if missing or insecure."""
    secret = settings.jwt_secret
    if not secret or len(secret.strip()) < 32:
        raise RuntimeError(
            "JWT_SECRET is not configured or is too short (minimum 32 characters required). "
            "Set a secure random JWT_SECRET in your environment or .env file before using authentication."
        )
    return secret.strip()


def validate_password_strength(password: str) -> None:
    """Validate that password meets enterprise security requirements.

    Requirements:
    - At least 8 characters
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one digit
    - At least one special character
    """
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    if not re.search(r"[A-Z]", password):
        raise ValueError("Password must contain at least one uppercase letter.")
    if not re.search(r"[a-z]", password):
        raise ValueError("Password must contain at least one lowercase letter.")
    if not re.search(r"\d", password):
        raise ValueError("Password must contain at least one digit.")
    if not re.search(r"[!@#$%^&*()_+\-=\[\]{}|;:,.<>?/~`]", password):
        raise ValueError("Password must contain at least one special character.")


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password with bcrypt and return the hash string."""
    password_bytes = plain_password.encode("utf-8")
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password_bytes, salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify that a plaintext password matches a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except Exception:
        return False


def create_access_token(
    subject: str,
    role: str,
    email: str,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a signed JWT access token.

    Payload includes:
    - sub: user ID
    - email: user email
    - role: user role (USER, ADMIN)
    - iat: issued at
    - exp: expiration
    """
    secret = _require_jwt_secret()
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=settings.jwt_access_token_expire_minutes)

    payload: Dict[str, Any] = {
        "sub": str(subject),
        "email": str(email).lower(),
        "role": str(role),
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }

    return jwt.encode(payload, secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> Dict[str, Any]:
    """Decode and validate a JWT access token.

    Raises ValueError if token is expired, tampered with, or invalid.
    """
    secret = _require_jwt_secret()
    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=[settings.jwt_algorithm],
        )
        return payload
    except jwt.ExpiredSignatureError as e:
        raise ValueError("Authentication token has expired.") from e
    except jwt.InvalidTokenError as e:
        raise ValueError("Invalid authentication token.") from e
