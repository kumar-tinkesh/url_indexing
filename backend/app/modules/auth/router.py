from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_session_user
from app.core.ratelimit import blocked_for, hit
from app.core.session import clear_session_cookie, set_session_cookie
from app.modules.auth import service
from app.modules.auth.schemas import (
    AuthOut,
    ForgotPasswordIn,
    LoginIn,
    MessageOut,
    ResetPasswordIn,
    SignupIn,
    TokenIn,
)
from app.modules.users.models import User

router = APIRouter(prefix="/auth", tags=["auth"])


def _ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _limit(bucket: str, limit: int, window: int, what: str) -> None:
    retry = hit(bucket, limit, window)
    if retry is not None:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"Too many {what}. Try again in {max(1, retry // 60)} minute(s).",
            headers={"Retry-After": str(retry)},
        )


@router.post("/signup", response_model=AuthOut, status_code=status.HTTP_201_CREATED)
def signup(body: SignupIn, request: Request, response: Response, db: Session = Depends(get_db)):
    _limit(f"signup:ip:{_ip(request)}", 5, 3600, "sign-ups from your network")
    try:
        user = service.signup(db, body.email, body.password, body.full_name)
    except service.EmailTaken:
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered") from None
    except service.DisposableEmail:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY, "Please use a permanent email address"
        ) from None
    set_session_cookie(response, user)
    return AuthOut(user=user)


LOGIN_FAILS = [("ip", 30), ("email", 10)]  # max failed logins per 15 min
LOGIN_WINDOW = 900


@router.post("/login", response_model=AuthOut)
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    """Only failed attempts count towards the limit."""
    buckets = {"ip": f"login:ip:{_ip(request)}", "email": f"login:email:{body.email.lower()}"}
    for kind, limit in LOGIN_FAILS:
        retry = blocked_for(buckets[kind], limit, LOGIN_WINDOW)
        if retry is not None:
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS,
                f"Too many failed logins. Try again in {max(1, retry // 60)} minute(s).",
                headers={"Retry-After": str(retry)},
            )
    try:
        user = service.authenticate(db, body.email, body.password)
    except service.InvalidCredentials:
        for kind, limit in LOGIN_FAILS:
            hit(buckets[kind], limit, LOGIN_WINDOW)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong email or password") from None
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Account is blocked")
    set_session_cookie(response, user)
    return AuthOut(user=user)


@router.post("/logout", response_model=MessageOut)
def logout(response: Response):
    clear_session_cookie(response)
    return MessageOut(message="Logged out")


@router.post("/verify-email", response_model=AuthOut)
def verify_email(body: TokenIn, db: Session = Depends(get_db)):
    try:
        user = service.verify_email(db, body.token)
    except service.InvalidToken:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This link is invalid or has expired") from None
    return AuthOut(user=user)


@router.post("/resend-verification", response_model=MessageOut)
def resend_verification(user: User = Depends(get_session_user)):
    if user.email_verified:
        return MessageOut(message="Your email is already verified")
    _limit(f"verify:user:{user.id}", 3, 3600, "verification emails")
    service.send_verification(user)
    return MessageOut(message=f"Verification email sent to {user.email}")


@router.post("/forgot-password", response_model=MessageOut)
def forgot_password(body: ForgotPasswordIn, request: Request, db: Session = Depends(get_db)):
    _limit(f"forgot:ip:{_ip(request)}", 10, 3600, "reset requests")
    _limit(f"forgot:email:{body.email.lower()}", 3, 3600, "reset requests for this email")
    service.request_password_reset(db, body.email)
    return MessageOut(message="If that email has an account, a reset link is on its way.")


@router.post("/reset-password", response_model=AuthOut)
def reset_password(body: ResetPasswordIn, response: Response, db: Session = Depends(get_db)):
    try:
        user = service.reset_password(db, body.token, body.new_password)
    except service.InvalidToken:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This link is invalid or has expired") from None
    set_session_cookie(response, user)  # logged in with the new password
    return AuthOut(user=user)
