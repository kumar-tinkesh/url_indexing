"""API keys: create, list, revoke, authenticate.

Keys look like "uix_<43 random chars>". Only a SHA-256 hash is stored (keys are long and
random, so a slow hash like bcrypt isn't needed). The full key is shown once on creation.
"""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.modules.apikeys.models import ApiKey
from app.modules.users.models import User

PREFIX = "uix_"
PREFIX_SHOWN = 12  # "uix_" + 8 chars, displayed so users can tell keys apart
LAST_USED_RESOLUTION = timedelta(minutes=1)  # avoid a DB write on every request


class TooManyKeys(Exception):
    pass


def looks_like_api_key(token: str) -> bool:
    return token.startswith(PREFIX)


def hash_key(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def create_key(db: Session, user_id: int, name: str) -> tuple[ApiKey, str]:
    active = db.scalar(
        select(func.count()).where(ApiKey.user_id == user_id, ApiKey.revoked.is_(False))
    ) or 0
    if active >= settings.MAX_API_KEYS_PER_USER:
        raise TooManyKeys(settings.MAX_API_KEYS_PER_USER)
    raw = PREFIX + secrets.token_urlsafe(32)
    key = ApiKey(user_id=user_id, name=name.strip(), key_prefix=raw[:PREFIX_SHOWN], key_hash=hash_key(raw))
    db.add(key)
    db.commit()
    db.refresh(key)
    return key, raw


def list_keys(db: Session, user_id: int) -> list[ApiKey]:
    return list(
        db.scalars(
            select(ApiKey)
            .where(ApiKey.user_id == user_id)
            .order_by(ApiKey.revoked, ApiKey.id.desc())
        )
    )


def revoke_key(db: Session, user_id: int, key_id: int) -> ApiKey | None:
    key = db.scalar(select(ApiKey).where(ApiKey.id == key_id, ApiKey.user_id == user_id))
    if key is None:
        return None
    if not key.revoked:
        key.revoked = True
        db.commit()
        db.refresh(key)
    return key


def authenticate(db: Session, raw: str) -> tuple[ApiKey, User] | None:
    """Valid, non-revoked key -> (key, owner). Also records last use."""
    key = db.scalar(select(ApiKey).where(ApiKey.key_hash == hash_key(raw), ApiKey.revoked.is_(False)))
    if key is None:
        return None
    user = db.get(User, key.user_id)
    if user is None:
        return None
    now = datetime.now(UTC)
    if key.last_used_at is None or now - key.last_used_at > LAST_USED_RESOLUTION:
        key.last_used_at = now
        db.commit()
    return key, user
