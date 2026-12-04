"""Unit and API integration tests for Authentication, RBAC, and Admin Bootstrap.

All tests run against an isolated in-memory test database and never persist
records into the development PostgreSQL database.
"""

from __future__ import annotations

import uuid
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password, validate_password_strength
from app.main import app
from app.models.user import User, UserRole
from app.scripts.create_admin import bootstrap_admin_user


def test_password_strength_validation():
    """Test password strength validation rules."""
    # Too short
    with pytest.raises(ValueError, match="at least 8 characters"):
        validate_password_strength("Short1!")

    # Missing uppercase
    with pytest.raises(ValueError, match="uppercase"):
        validate_password_strength("lowercase1!")

    # Missing lowercase
    with pytest.raises(ValueError, match="lowercase"):
        validate_password_strength("UPPERCASE1!")

    # Missing digit
    with pytest.raises(ValueError, match="digit"):
        validate_password_strength("NoDigitsHere!")

    # Missing special character
    with pytest.raises(ValueError, match="special character"):
        validate_password_strength("NoSpecial123")

    # Valid strong password should pass without exception
    validate_password_strength("P@ssw0rdEnterprise2026")


def test_signup_successful(client: TestClient):
    """Test successful user registration creates USER role with cookie and token."""
    unique_email = f"user_{uuid.uuid4().hex[:8]}@example.com"
    payload = {
        "email": unique_email,
        "password": "StrongPassword123!",
        "first_name": "Jane",
        "last_name": "Doe",
    }
    response = client.post("/api/auth/signup", json=payload)
    assert response.status_code == 201
    data = response.json()

    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert "user" in data
    user = data["user"]
    assert user["email"] == unique_email.lower()
    assert user["first_name"] == "Jane"
    assert user["last_name"] == "Doe"
    assert user["role"] == "USER"
    assert user["is_active"] is True
    # Verify password_hash is NEVER exposed
    assert "password_hash" not in user
    assert "password" not in user

    # Verify HTTP-only cookie was set
    assert settings.cookie_name in response.cookies


def test_signup_duplicate_email(client: TestClient):
    """Test that duplicate email registration is rejected."""
    unique_email = f"duplicate_{uuid.uuid4().hex[:8]}@example.com"
    payload = {
        "email": unique_email,
        "password": "StrongPassword123!",
        "first_name": "Alice",
        "last_name": "Smith",
    }
    res1 = client.post("/api/auth/signup", json=payload)
    assert res1.status_code == 201

    # Second attempt with same email
    res2 = client.post("/api/auth/signup", json=payload)
    assert res2.status_code == 409
    assert "already exists" in res2.json()["detail"].lower()


def test_signup_weak_password_rejected(client: TestClient):
    """Test that weak passwords are rejected during signup."""
    payload = {
        "email": f"weak_{uuid.uuid4().hex[:8]}@example.com",
        "password": "simple",
        "first_name": "Bob",
        "last_name": "Jones",
    }
    response = client.post("/api/auth/signup", json=payload)
    # Fails Pydantic validation min_length or custom validator
    assert response.status_code in (400, 422)


def test_signup_privilege_escalation_prevented(client: TestClient):
    """Test that client cannot assign themselves ADMIN role through signup."""
    unique_email = f"attacker_{uuid.uuid4().hex[:8]}@example.com"
    payload = {
        "email": unique_email,
        "password": "StrongPassword123!",
        "first_name": "Malicious",
        "last_name": "User",
        "role": "ADMIN",  # Attempted privilege escalation
    }
    response = client.post("/api/auth/signup", json=payload)
    assert response.status_code == 201
    user = response.json()["user"]
    # Role MUST strictly be USER, never ADMIN
    assert user["role"] == "USER"


def test_login_successful_and_me_with_cookie(client: TestClient):
    """Test login with credentials and accessing /me using cookie."""
    unique_email = f"login_cookie_{uuid.uuid4().hex[:8]}@example.com"
    password = "StrongPassword123!"
    client.post(
        "/api/auth/signup",
        json={
            "email": unique_email,
            "password": password,
            "first_name": "Cookie",
            "last_name": "User",
        },
    )

    # Login
    login_res = client.post(
        "/api/auth/login",
        json={"email": unique_email, "password": password},
    )
    assert login_res.status_code == 200
    assert settings.cookie_name in login_res.cookies

    # Access /api/auth/me using the cookie set by login
    me_res = client.get("/api/auth/me")
    assert me_res.status_code == 200
    me_data = me_res.json()
    assert me_data["email"] == unique_email.lower()
    assert me_data["role"] == "USER"
    assert "password_hash" not in me_data


def test_login_with_bearer_token(client: TestClient):
    """Test accessing /me using Bearer token in Authorization header."""
    unique_email = f"bearer_{uuid.uuid4().hex[:8]}@example.com"
    password = "StrongPassword123!"
    client.post(
        "/api/auth/signup",
        json={
            "email": unique_email,
            "password": password,
            "first_name": "Token",
            "last_name": "User",
        },
    )

    # Login
    login_res = client.post(
        "/api/auth/login",
        json={"email": unique_email, "password": password},
    )
    token = login_res.json()["access_token"]

    # Create client without cookies to test pure Bearer header
    clean_client = TestClient(app, base_url="http://testserver")
    me_res = clean_client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["email"] == unique_email.lower()


def test_login_invalid_credentials_prevent_enumeration(client: TestClient):
    """Test that incorrect passwords or nonexistent emails return generic message."""
    # Nonexistent user
    res1 = client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": "WrongPassword123!"},
    )
    assert res1.status_code == 401
    assert res1.json()["detail"] == "Invalid email or password."

    # Existing user with wrong password
    unique_email = f"wrongpw_{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/api/auth/signup",
        json={
            "email": unique_email,
            "password": "RealPassword123!",
            "first_name": "Test",
            "last_name": "User",
        },
    )
    res2 = client.post(
        "/api/auth/login",
        json={"email": unique_email, "password": "IncorrectPassword123!"},
    )
    assert res2.status_code == 401
    assert res2.json()["detail"] == "Invalid email or password."


def test_inactive_user_rejected_at_login_and_me(client: TestClient):
    """Test that inactive / deactivated users are rejected at login and /me."""
    inactive_email = f"inactive_{uuid.uuid4().hex[:8]}@example.com"
    password = "StrongPassword123!"

    # Create account through signup then deactivate directly
    signup_res = client.post(
        "/api/auth/signup",
        json={
            "email": inactive_email,
            "password": password,
            "first_name": "Inactive",
            "last_name": "Person",
        },
    )
    assert signup_res.status_code == 201
    active_token = signup_res.json()["access_token"]

    # Access current test DB session through app dependency override
    from app.db.session import _require_session_factory
    session = _require_session_factory()()
    try:
        user = session.execute(
            select(User).where(User.email == inactive_email)
        ).scalar_one()
        user.is_active = False
        session.commit()
    finally:
        session.close()

    # Attempt login with deactivated user
    login_res = client.post(
        "/api/auth/login",
        json={"email": inactive_email, "password": password},
    )
    assert login_res.status_code == 403
    assert "deactivated" in login_res.json()["detail"].lower()

    # Attempt calling /me with a previously issued token
    clean_client = TestClient(app, base_url="http://testserver")
    me_res = clean_client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {active_token}"},
    )
    assert me_res.status_code == 403
    assert "deactivated" in me_res.json()["detail"].lower()


def test_logout_clears_cookie(client: TestClient):
    """Test logout removes session cookie."""
    unique_email = f"logout_{uuid.uuid4().hex[:8]}@example.com"
    password = "StrongPassword123!"
    client.post(
        "/api/auth/signup",
        json={
            "email": unique_email,
            "password": password,
            "first_name": "Logout",
            "last_name": "User",
        },
    )

    logout_res = client.post("/api/auth/logout")
    assert logout_res.status_code == 200
    assert logout_res.json()["message"] == "Logged out successfully."

    # Verify cookie was expired/cleared
    set_cookie = logout_res.headers.get("set-cookie", "")
    assert settings.cookie_name in set_cookie
    assert "max-age=0" in set_cookie.lower() or "expires=" in set_cookie.lower()


def test_unauthenticated_access_fails():
    """Test unauthenticated request to protected endpoint fails with 401."""
    clean_client = TestClient(app, base_url="http://testserver")
    response = clean_client.get("/api/auth/me")
    assert response.status_code == 401
    assert "not provided" in response.json()["detail"].lower()


def test_rbac_user_forbidden_from_admin_route(client: TestClient):
    """Test that a standard USER is forbidden (403) from admin endpoints."""
    unique_email = f"standard_{uuid.uuid4().hex[:8]}@example.com"
    password = "StrongPassword123!"
    signup_res = client.post(
        "/api/auth/signup",
        json={
            "email": unique_email,
            "password": password,
            "first_name": "Standard",
            "last_name": "User",
        },
    )
    token = signup_res.json()["access_token"]

    clean_client = TestClient(app, base_url="http://testserver")
    admin_res = clean_client.get(
        "/api/admin/verify",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert admin_res.status_code == 403
    assert "administrator privileges required" in admin_res.json()["detail"].lower()


def test_rbac_admin_allowed_access_to_admin_route(client: TestClient):
    """Test that an ADMIN user is granted access (200) to admin endpoints."""
    from app.db.session import _require_session_factory
    session = _require_session_factory()()
    admin_email = f"admin_{uuid.uuid4().hex[:8]}@example.com"
    password = "AdminSecurePassword123!"
    try:
        admin_user = User(
            email=admin_email,
            password_hash=hash_password(password),
            first_name="Super",
            last_name="Admin",
            role=UserRole.ADMIN.value,
            is_active=True,
        )
        session.add(admin_user)
        session.commit()
    finally:
        session.close()

    clean_client = TestClient(app, base_url="http://testserver")
    login_res = clean_client.post(
        "/api/auth/login",
        json={"email": admin_email, "password": password},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    admin_res = clean_client.get(
        "/api/admin/verify",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert admin_res.status_code == 200
    data = admin_res.json()
    assert data["status"] == "verified"
    assert data["admin_user"]["role"] == "ADMIN"
    assert "password_hash" not in data["admin_user"]


def test_admin_bootstrap_creates_admin_and_rejects_overwrite():
    """Test administrator bootstrap utility creates ADMIN and refuses overwrite."""
    from app.db.session import _require_session_factory
    session = _require_session_factory()()
    admin_email = f"bootstrap_{uuid.uuid4().hex[:8]}@enterprise.com"
    password = "StrongAdminPassword123!"

    try:
        # 1. Successfully bootstrap an admin
        admin = bootstrap_admin_user(
            email=admin_email,
            password=password,
            first_name="Bootstrap",
            last_name="Admin",
            session=session,
        )
        assert admin.email == admin_email
        assert admin.role == "ADMIN"
        assert admin.is_active is True

        # 2. Refuse duplicate overwrite
        with pytest.raises(ValueError, match="already exists"):
            bootstrap_admin_user(
                email=admin_email,
                password="AnotherPassword123!",
                first_name="Duplicate",
                last_name="Admin",
                session=session,
            )

        # 3. Reject weak password
        weak_email = f"weak_{uuid.uuid4().hex[:8]}@enterprise.com"
        with pytest.raises(ValueError, match="at least 8 characters"):
            bootstrap_admin_user(
                email=weak_email,
                password="short",
                first_name="Weak",
                last_name="Admin",
                session=session,
            )
    finally:
        session.close()


def test_tests_leave_no_persistent_users_in_production_database():
    """Verify that tests execute in test isolation and never pollute production DB."""
    # Under test isolation, app.db.session._require_engine() points to SQLite in-memory,
    # NOT PostgreSQL.
    from app.db.session import _require_engine
    engine = _require_engine()
    assert "sqlite" in str(engine.url).lower()
