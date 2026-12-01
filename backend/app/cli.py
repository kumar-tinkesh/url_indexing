"""Command-line helpers.

Admin from .env (runs automatically on backend start):
    docker compose exec backend python -m app.cli ensure-admin
Create/promote any admin (password asked interactively):
    docker compose exec backend python -m app.cli create-admin someone@example.com
"""

import argparse
import getpass
import sys

from pydantic import EmailStr, TypeAdapter, ValidationError

from app.db import models as _all_models  # noqa: F401  (registers every table so FKs resolve)
from app.core.database import SessionLocal
from app.core.config import settings
from app.core.security import verify_password
from app.modules.users import service as users_service
from app.modules.users.models import Role


def _upsert_admin(db, email: str, password: str) -> str:
    """Create or update an admin. Only changes the password if it differs (keeps sessions)."""
    from datetime import UTC, datetime

    from app.modules.auth.service import set_password

    user = users_service.get_by_email(db, email)
    if user is None:
        user = users_service.create_user(db, email, password, role=Role.ADMIN)
        action = "created"
    else:
        action = "updated"
        if not verify_password(password, user.password_hash):
            set_password(db, user, password, notify=False)
            action = "updated (password synced)"
    user.role = Role.ADMIN
    user.is_active = True
    if not user.email_verified:
        user.email_verified = True
        user.email_verified_at = datetime.now(UTC)
    db.commit()
    return f"Admin {user.email} {action}"


def _validate(email: str, password: str) -> str:
    try:
        email = TypeAdapter(EmailStr).validate_python(email)  # same check as signup
    except ValidationError:
        sys.exit(f"Invalid email: {email}")
    if not 8 <= len(password) <= 72:
        sys.exit("Password must be 8-72 characters")
    return email


def create_admin(email: str) -> None:
    password = getpass.getpass("Password (8-72 chars): ")
    email = _validate(email, password)
    with SessionLocal() as db:
        print(_upsert_admin(db, email, password))


def ensure_admin() -> None:
    """Run on every backend start: keep the ADMIN_EMAIL / ADMIN_PASSWORD account in sync."""
    if not settings.ADMIN_EMAIL or not settings.ADMIN_PASSWORD:
        print("ensure-admin: ADMIN_EMAIL / ADMIN_PASSWORD not set, skipping")
        return
    email = _validate(settings.ADMIN_EMAIL, settings.ADMIN_PASSWORD)
    with SessionLocal() as db:
        print("ensure-admin:", _upsert_admin(db, email, settings.ADMIN_PASSWORD))


def main() -> None:
    parser = argparse.ArgumentParser(prog="app.cli")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("create-admin", help="create/promote an admin (asks for password)")
    p.add_argument("email")
    sub.add_parser("ensure-admin", help="sync the admin from ADMIN_EMAIL / ADMIN_PASSWORD")
    args = parser.parse_args()
    if args.cmd == "create-admin":
        create_admin(args.email)
    elif args.cmd == "ensure-admin":
        ensure_admin()


if __name__ == "__main__":
    main()
