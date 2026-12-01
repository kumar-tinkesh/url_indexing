"""Symmetric encryption for secrets stored in the DB (e.g. OAuth refresh tokens)."""

import base64
import hashlib
from functools import lru_cache

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings


@lru_cache
def _fernet() -> Fernet:
    key = settings.TOKEN_ENCRYPTION_KEY or base64.urlsafe_b64encode(
        hashlib.sha256(f"fernet:{settings.SECRET_KEY}".encode()).digest()
    ).decode()
    return Fernet(key)


def encrypt(value: str) -> str:
    return _fernet().encrypt(value.encode()).decode()


def decrypt(value: str) -> str | None:
    """None if the value can't be decrypted (e.g. the key changed)."""
    try:
        return _fernet().decrypt(value.encode()).decode()
    except InvalidToken:
        return None
