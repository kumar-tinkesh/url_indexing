"""Manage your API keys. Login session only: an API key can't create or revoke keys."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.config import settings
from app.core.deps import get_session_user
from app.core.permissions import Permission
from app.modules.apikeys import service
from app.modules.apikeys.schemas import ApiKeyCreatedOut, ApiKeyCreateIn, ApiKeyOut
from app.modules.users.models import User

router = APIRouter(prefix="/apikeys", tags=["apikeys"])


def _api_user(user: User = Depends(get_session_user)) -> User:
    if not user.has_permission(Permission.API_ACCESS):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "API access is not enabled for your account")
    if settings.REQUIRE_EMAIL_VERIFICATION and not user.email_verified:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Please verify your email address first")
    return user


@router.get("", response_model=list[ApiKeyOut])
def list_keys(user: User = Depends(get_session_user), db: Session = Depends(get_db)):
    return service.list_keys(db, user.id)


@router.post("", response_model=ApiKeyCreatedOut, status_code=status.HTTP_201_CREATED)
def create_key(body: ApiKeyCreateIn, user: User = Depends(_api_user), db: Session = Depends(get_db)):
    """The full key is in the response only this once. Store it safely."""
    try:
        key, raw = service.create_key(db, user.id, body.name)
    except service.TooManyKeys as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Limit of {e} active keys reached") from None
    return ApiKeyCreatedOut(**ApiKeyOut.model_validate(key).model_dump(), key=raw)


@router.delete("/{key_id}", response_model=ApiKeyOut)
def revoke_key(key_id: int, user: User = Depends(get_session_user), db: Session = Depends(get_db)):
    key = service.revoke_key(db, user.id, key_id)
    if key is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "API key not found")
    return key
