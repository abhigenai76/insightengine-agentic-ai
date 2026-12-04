# InsightEngine — Authentication & Role-Based Access Control (RBAC) Specification

**Document Version:** 1.0.0  
**Implementation Date:** September 10, 2026  
**Status:** Fully Implemented and Verified  

---

## 1. Executive Overview

InsightEngine provides a production-grade, secure authentication and Role-Based Access Control (RBAC) foundation designed for enterprise decision intelligence. The subsystem supports user account lifecycle management, strong password enforcement, bcrypt hashing, dual authentication transport (secure HTTP-only cookies and Bearer tokens), user isolation for future tenant workflows, and fine-grained administrative authorization.

---

## 2. Authentication Architecture

```text
                               ┌────────────────────────────────────────┐
                               │       Client (Browser / API Client)    │
                               └──────────────────┬─────────────────────┘
                                                  │
                  ┌───────────────────────────────┴───────────────────────────────┐
                  │ 1. POST /api/auth/signup                                      │ 2. POST /api/auth/login
                  │    (Email, Password, First/Last Name)                         │    (Email, Password)
                  ▼                                                               ▼
┌──────────────────────────────────┐                            ┌──────────────────────────────────┐
│ Password Strength Validation     │                            │ Verify Bcrypt Hash (Constant-Time│
│ Check Duplicate Email            │                            │ Generic Error on Mismatch        │
│ Hash with Bcrypt (Salted)        │                            │ Update last_login_at Timestamp   │
│ Force Role = 'USER'              │                            │ Issue Signed JWT (HS256)         │
└─────────────────┬────────────────┘                            └─────────────────┬────────────────┘
                  │                                                               │
                  └───────────────────────────────┬───────────────────────────────┘
                                                  ▼
                               ┌────────────────────────────────────────┐
                               │ Set HTTP-Only Cookie + Return JWT DTO  │
                               │ (Cookie: SameSite=Lax, Secure in Prod) │
                               └──────────────────┬─────────────────────┘
                                                  │
                                                  ▼
                               ┌────────────────────────────────────────┐
                               │  FastAPI Dependencies (app/api/deps.py)│
                               │  - extract_token_from_request          │
                               │  - require_authenticated_user          │
                               │  - require_admin                       │
                               └──────────────────┬─────────────────────┘
                                                  │
                 ┌────────────────────────────────┴────────────────────────────────┐
                 ▼                                                                 ▼
┌─────────────────────────────────┐                               ┌─────────────────────────────────┐
│ /api/auth/me (USER or ADMIN)    │                               │ /api/admin/* (ADMIN ONLY)       │
│ Status: 200 OK                  │                               │ USER -> 403 Forbidden           │
│ User Profile (No password hash) │                               │ ADMIN -> 200 OK                 │
└─────────────────────────────────┘                               └─────────────────────────────────┘
```

---

## 3. Data Model & Database Schema

The `users` table is managed via SQLAlchemy ORM (`app/models/user.py`) and versioned using Alembic migration revision `0003_add_users_table`.

```sql
CREATE TABLE users (
    id VARCHAR(36) PRIMARY KEY,
    email VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'USER',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    last_login_at TIMESTAMP WITH TIME ZONE
);

CREATE UNIQUE INDEX ix_users_email ON users (email);
CREATE INDEX ix_users_role ON users (role);
```

### User Isolation Preparedness
The `users.id` primary key is an immutable UUID string (`String(36)`), indexed and ready to be referenced as foreign keys by future scenario (`scenarios.user_id`), report (`reports.user_id`), and audit records.

---

## 4. Password Security & Hashing

1. **Algorithm:** `bcrypt` (`bcrypt` package, 5.0.0, abi3 wheel).
2. **Salt Generation:** Random cryptographic salt per password (`bcrypt.gensalt()`).
3. **Password Validation Rules:**
   - Minimum 8 characters (max 128 characters).
   - At least one uppercase ASCII letter (`[A-Z]`).
   - At least one lowercase ASCII letter (`[a-z]`).
   - At least one decimal digit (`\d`).
   - At least one special symbol (`[!@#$%^&*()_+\-=\[\]{}|;:,.<>?/~`]`).
4. **Data Leakage Safeguards:**
   - `password_hash` is explicitly excluded from all Pydantic response models (`UserResponse`).
   - Password hashes are never logged or returned over any network API.

---

## 5. Session & Token Architecture

### Dual Transport Support
To serve both browser users and programmatic API callers / future agent workers, InsightEngine supports dual token transport:
1. **HTTP-Only Cookies (`insightengine_access_token`):**
   - Automatically attached by browsers on same-origin and trusted CORS requests (`credentials: 'include'`).
   - `HttpOnly`: Mitigates JavaScript access and Cross-Site Scripting (XSS) token theft.
   - `SameSite=Lax`: Standard protection for top-level navigation in local browser architecture.
   - `Secure`: Configurable via `COOKIE_SECURE` (`False` for local HTTP, `True` for production HTTPS).
2. **Bearer Authorization Header:**
   - Format: `Authorization: Bearer <token>`.
   - Used by automated scripts, test clients, and mobile/headless services.

### JWT Secret Security Rule
In accordance with security guidelines:
- **No hardcoded secret fallbacks:** If `JWT_SECRET` is not provided in environment variables or is less than 32 characters, the application raises a fatal `RuntimeError` immediately rather than using an insecure default.
- Development `.env.example` provides placeholder values only (`JWT_SECRET=replace-with-a-random-secret-of-at-least-32-characters`).

---

## 6. Roles & Role-Based Access Control (RBAC)

The role structure uses `UserRole` enumeration and supports easy future extension:

| Role | Intended Scope | Permissions |
| :--- | :--- | :--- |
| `USER` | Standard organizational users, business analysts, students | Scenario submission, decision report viewing, Knowledge Base search, profile management |
| `ADMIN` | Platform administrators, IT, professors | System settings, tenant management, ingestion controls, audit inspections |
| `ANALYST` | *(Extensible placeholder)* | Quantitative scenario tuning and parameter sensitivity overrides |
| `EXECUTIVE` | *(Extensible placeholder)* | High-level executive report approval and sign-off |

### Privilege Escalation Defenses
- Public registration (`POST /api/auth/signup`) explicitly excludes `role` from the request schema.
- All new public accounts are hardcoded to `UserRole.USER.value`. Any client attempting to supply `role: "ADMIN"` in the JSON body is ignored by the schema parser.
- Administrator accounts can only be provisioned through secure database seeding or future admin invitation APIs.

---

## 7. Protected Routes & Authorization Dependencies

FastAPI dependencies in `app/api/deps.py`:

```python
# Reusable dependency for any authenticated user
@router.get("/protected")
def protected_view(current_user: User = Depends(require_authenticated_user)):
    return {"user_id": current_user.id}

# Reusable dependency for administrator-only routes
@router.get("/admin-only")
def admin_view(admin_user: User = Depends(require_admin)):
    return {"status": "admin_granted"}
```

---

## 8. API Endpoint Reference

| Route | Method | Access | Request Body | Response | Security Behavior |
| :--- | :---: | :---: | :--- | :--- | :--- |
| `/api/auth/signup` | `POST` | Public | `{email, password, first_name, last_name}` | `LoginResponse` (User + Token) | Enforces password rules, sets cookie, forces `role=USER`. |
| `/api/auth/login` | `POST` | Public | `{email, password}` | `LoginResponse` (User + Token) | Constant-time bcrypt check, generic 401 error message prevents email enumeration. |
| `/api/auth/logout` | `POST` | Public | None | `MessageResponse` | Deletes `insightengine_access_token` cookie immediately. |
| `/api/auth/me` | `GET` | Authenticated | None | `UserResponse` | Returns profile of caller; 401 if unauthenticated. |
| `/api/admin/verify` | `GET` | Admin Only | None | `AdminVerifyResponse` | 403 Forbidden for `USER`, 200 OK for `ADMIN`. |

---

## 9. Frontend Integration

1. **`AuthContext` (`frontend/components/AuthContext.tsx`):**
   - Global React context providing `user`, `loading`, `login()`, `signup()`, `logout()`, `refreshUser()`.
   - On page load, calls `/api/auth/me` with `credentials: 'include'` to restore session from cookie.
2. **Authentication Pages:**
   - `/login`: Form with email/password, error feedback, loading spinner, and redirect.
   - `/signup`: Form with name, email, password strength requirements, confirm password, and auto-login.
   - `/admin`: Minimal verification portal testing RBAC access control.
3. **Navigation Integration (`UserNav.tsx`):**
   - Unauthenticated: Displays "Sign In" and "Register".
   - Authenticated: Displays user name, role badge (`USER` / `ADMIN`), link to `/admin` if admin, and "Sign Out".
4. **Knowledge Base Explorer Non-Regression:**
   - `/knowledge-base` remains completely public and functional.

---

## 10. Automated Test Coverage

Suite: `backend/tests/test_auth.py` (12 tests) + Full Suite (53 tests total, 0 failures):
1. `test_password_strength_validation`: Verifies rejection of weak passwords (missing upper/lower/digits/symbols).
2. `test_signup_successful`: Verifies 201 response, token generation, user creation, cookie setting, and absence of `password_hash`.
3. `test_signup_duplicate_email`: Verifies 409 Conflict.
4. `test_signup_weak_password_rejected`: Verifies 400/422 Bad Request.
5. `test_signup_privilege_escalation_prevented`: Verifies role is strictly `USER` when client sends `role: "ADMIN"`.
6. `test_login_successful_and_me_with_cookie`: Verifies browser cookie flow.
7. `test_login_with_bearer_token`: Verifies Bearer header flow.
8. `test_login_invalid_credentials_prevent_enumeration`: Verifies uniform 401 error message.
9. `test_logout_clears_cookie`: Verifies cookie expiration header.
10. `test_unauthenticated_access_fails`: Verifies 401 Unauthorized.
11. `test_rbac_user_forbidden_from_admin_route`: Verifies 403 Forbidden.
12. `test_rbac_admin_allowed_access_to_admin_route`: Verifies 200 OK for ADMIN.
