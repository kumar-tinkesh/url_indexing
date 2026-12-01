from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, get_session_user
from app.core.security import verify_password
from app.core.session import clear_session_cookie, set_session_cookie
from app.modules.auth.service import set_password
from app.modules.users.models import Role, User
from app.modules.users.schemas import AccountDeleteIn, PasswordChangeIn, ProfileUpdateIn, UserOut

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.patch("/me", response_model=UserOut)
def update_profile(body: ProfileUpdateIn, user: User = Depends(get_session_user), db: Session = Depends(get_db)):
    if "full_name" in body.model_fields_set:
        user.full_name = (body.full_name or "").strip() or None
    if body.email_notifications is not None:
        user.email_notifications = body.email_notifications
    db.commit()
    db.refresh(user)
    return user


@router.post("/me/password", response_model=UserOut)
def change_password(
    body: PasswordChangeIn,
    response: Response,
    user: User = Depends(get_session_user),
    db: Session = Depends(get_db),
):
    """Other devices are logged out; this one gets a fresh session."""
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is wrong")
    set_password(db, user, body.new_password)
    db.commit()
    db.refresh(user)
    set_session_cookie(response, user)
    return user


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(
    body: AccountDeleteIn,
    response: Response,
    user: User = Depends(get_session_user),
    db: Session = Depends(get_db),
):
    """Deletes the account and all its sites, submissions, keys and history."""
    if not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Password is wrong")
    if user.role == Role.ADMIN:
        others = db.scalar(
            select(func.count()).where(User.role == Role.ADMIN, User.is_active.is_(True), User.id != user.id)
        )
        if not others:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "You are the last admin; make someone else admin first")
    db.delete(user)
    db.commit()
    clear_session_cookie(response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response
