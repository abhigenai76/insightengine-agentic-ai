"""Administrator bootstrap CLI script for InsightEngine.

Safely provisions a system administrator account in PostgreSQL with:
- Interactive prompt with hidden password input (via getpass)
- Optional non-interactive CLI flags for automation / CI
- Strict password complexity enforcement
- Bcrypt salted password hashing
- Existing account overwrite protection
- Audit logging without credential exposure
"""

from __future__ import annotations

import argparse
import getpass
import os
import re
import sys
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.logging import logger
from app.core.security import hash_password, validate_password_strength
from app.db.session import _require_session_factory
from app.models.user import User, UserRole

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def bootstrap_admin_user(
    email: str,
    password: str,
    first_name: str,
    last_name: str,
    session: Optional[Session] = None,
) -> User:
    """Core logic to validate, create, and persist an administrator user.

    Parameters
    ----------
    email : str
        The administrator's email address.
    password : str
        Plaintext password subject to complexity validation.
    first_name : str
        First name.
    last_name : str
        Last name.
    session : Optional[Session]
        Optional active SQLAlchemy session. If None, acquires one from _require_session_factory().

    Returns
    -------
    User
        The persisted User ORM instance with role=ADMIN.
    """
    # 1. Format and validate email
    normalized_email = email.strip().lower()
    if not EMAIL_REGEX.match(normalized_email):
        raise ValueError(f"Invalid email address format: '{normalized_email}'")

    # 2. Format names
    clean_first = first_name.strip()
    clean_last = last_name.strip()
    if not clean_first or not clean_last:
        raise ValueError("First name and last name must not be empty.")

    # 3. Validate password strength
    validate_password_strength(password)

    # 4. Check for existing user
    close_session_at_end = False
    if session is None:
        session_factory = _require_session_factory()
        session = session_factory()
        close_session_at_end = True

    try:
        existing = session.execute(
            select(User).where(User.email == normalized_email)
        ).scalar_one_or_none()

        if existing:
            raise ValueError(
                f"An account with email '{normalized_email}' already exists (Role: {existing.role}). "
                "Refusing to overwrite existing account."
            )

        # 5. Create user model with ADMIN role
        admin_user = User(
            email=normalized_email,
            password_hash=hash_password(password),
            first_name=clean_first,
            last_name=clean_last,
            role=UserRole.ADMIN.value,
            is_active=True,
        )

        session.add(admin_user)
        session.commit()
        session.refresh(admin_user)

        logger.info(
            f"Successfully created administrator user ID={admin_user.id} email={admin_user.email} role={admin_user.role}"
        )
        return admin_user
    finally:
        if close_session_at_end:
            session.close()


def main(argv: Optional[list[str]] = None) -> int:
    """CLI entrypoint for administrator account bootstrapping."""
    parser = argparse.ArgumentParser(
        description="Bootstrap an administrator account for InsightEngine."
    )
    parser.add_argument("--email", help="Administrator email address")
    parser.add_argument("--first-name", help="Administrator first name")
    parser.add_argument("--last-name", help="Administrator last name")
    parser.add_argument(
        "--password-env",
        help="Name of environment variable containing the admin password (for automated scripting/CI)",
    )

    args = parser.parse_args(argv)

    print("\n=== InsightEngine Administrator Bootstrap ===")

    # Prompt or take email
    email = args.email
    if not email:
        email = input("Admin Email: ").strip()

    # Prompt or take names
    first_name = args.first_name
    if not first_name:
        first_name = input("First Name: ").strip()

    last_name = args.last_name
    if not last_name:
        last_name = input("Last Name: ").strip()

    # Prompt or take password
    password = None
    if args.password_env:
        password = os.environ.get(args.password_env)
        if not password:
            print(
                f"Error: Environment variable '{args.password_env}' is not set or empty.",
                file=sys.stderr,
            )
            return 1
    else:
        # Secure interactive prompt via getpass
        password = getpass.getpass("Enter Administrator Password: ")
        confirm_password = getpass.getpass("Confirm Administrator Password: ")
        if password != confirm_password:
            print("Error: Passwords do not match.", file=sys.stderr)
            return 1

    try:
        admin_user = bootstrap_admin_user(
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
        )
        print("\n[SUCCESS] Administrator account successfully created:")
        print(f"  ID:         {admin_user.id}")
        print(f"  Email:      {admin_user.email}")
        print(f"  Name:       {admin_user.first_name} {admin_user.last_name}")
        print(f"  Role:       {admin_user.role}")
        print(f"  Active:     {admin_user.is_active}")
        print("  Password:   [PROTECTED / NEVER LOGGED]")
        return 0
    except ValueError as e:
        print(f"\n[ERROR] Failed to create administrator: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"\n[ERROR] An unexpected database error occurred: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
