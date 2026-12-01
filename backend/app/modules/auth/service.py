"""Signup, login, email verification, password reset."""

import logging
from datetime import UTC, datetime
from urllib.parse import quote

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import email_templates
from app.core.config import settings
from app.core.disposable_domains import is_disposable
from app.core.email import queue_email
from app.core.security import (
    RESET_PASSWORD,
    VERIFY_EMAIL,
    create_purpose_token,
    decode_purpose_token,
    hash_password,
    verify_password,
)
from app.modules.credits.models import CreditReason, CreditTransaction
from app.modules.credits.service import change_credits
from app.modules.users import service as users_service
from app.modules.users.models import User

log = logging.getLogger(__name__)

# bcrypt of a random string: lets failed logins for unknown emails take as long as real ones
_DUMMY_HASH = hash_password("timing-equalizer-not-a-real-password")


class EmailTaken(Exception):
    pass


class InvalidCredentials(Exception):
    pass


class DisposableEmail(Exception):
    pass


class InvalidToken(Exception):
    pass


def _link(path: str, token: str) -> str:
    return f"{settings.FRONTEND_URL.rstrip('/')}{path}?token={quote(token)}"


def grant_signup_bonus(db: Session, user: User) -> None:
    """Once per user, ever (checked in the ledger)."""
    if settings.SIGNUP_BONUS_CREDITS <= 0:
        return
    already = db.scalar(
        select(CreditTransaction.id).where(
            CreditTransaction.user_id == user.id, CreditTransaction.reason == CreditReason.SIGNUP_BONUS
        )
    )
    if not already:
        change_credits(db, user.id, settings.SIGNUP_BONUS_CREDITS, CreditReason.SIGNUP_BONUS)


def mark_verified(db: Session, user: User) -> None:
    if not user.email_verified:
        user.email_verified = True
        user.email_verified_at = datetime.now(UTC)
        grant_signup_bonus(db, user)


def send_verification(user: User) -> None:
    token = create_purpose_token(VERIFY_EMAIL, user.id, email=user.email)
    queue_email(user.email, *email_templates.verify_email(_link("/verify-email", token)))


def signup(db: Session, email: str, password: str, full_name: str | None) -> User:
    if settings.BLOCK_DISPOSABLE_EMAILS and is_disposable(email):
        raise DisposableEmail
    if users_service.get_by_email(db, email):
        raise EmailTaken
    user = users_service.create_user(db, email, password, full_name)
    if settings.REQUIRE_EMAIL_VERIFICATION:
        db.commit()
        send_verification(user)
    else:
        mark_verified(db, user)
        db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, email: str, password: str) -> User:
    user = users_service.get_by_email(db, email)
    if user is None:
        verify_password(password, _DUMMY_HASH)
        raise InvalidCredentials
    if not verify_password(password, user.password_hash):
        raise InvalidCredentials
    return user


def verify_email(db: Session, token: str) -> User:
    p = decode_purpose_token(token, VERIFY_EMAIL)
    user = db.get(User, int(p["sub"])) if p else None
    if user is None or p.get("email") != user.email:
        raise InvalidToken
    mark_verified(db, user)
    db.commit()
    db.refresh(user)
    return user


def request_password_reset(db: Session, email: str) -> None:
    """Always 'succeeds' so the response doesn't reveal which emails exist."""
    user = users_service.get_by_email(db, email)
    if user is None or not user.is_active:
        return
    # token_version in the token -> link stops working once the password changes (single use)
    token = create_purpose_token(RESET_PASSWORD, user.id, ver=user.token_version)
    queue_email(user.email, *email_templates.password_reset(_link("/reset-password", token)))


def reset_password(db: Session, token: str, new_password: str) -> User:
    p = decode_purpose_token(token, RESET_PASSWORD)
    user = db.get(User, int(p["sub"])) if p else None
    if user is None or p.get("ver") != user.token_version or not user.is_active:
        raise InvalidToken
    set_password(db, user, new_password)
    mark_verified(db, user)  # they proved they own the inbox
    db.commit()
    db.refresh(user)
    return user


def set_password(db: Session, user: User, new_password: str, notify: bool = True) -> None:
    """Change password and log out every other session. Caller commits."""
    user.password_hash = hash_password(new_password)
    user.token_version += 1
    if notify:
        queue_email(user.email, *email_templates.password_changed())
