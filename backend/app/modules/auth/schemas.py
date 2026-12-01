from pydantic import BaseModel, EmailStr, Field

from app.modules.users.schemas import UserOut

PasswordField = Field(min_length=8, max_length=72)  # bcrypt limit: 72 bytes


class SignupIn(BaseModel):
    email: EmailStr
    password: str = PasswordField
    full_name: str | None = Field(default=None, max_length=255)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(max_length=72)


class AuthOut(BaseModel):
    """The session itself is in an httpOnly cookie; it's never sent to JavaScript."""

    user: UserOut


class TokenIn(BaseModel):
    token: str = Field(min_length=10, max_length=2000)


class ForgotPasswordIn(BaseModel):
    email: EmailStr


class ResetPasswordIn(BaseModel):
    token: str = Field(min_length=10, max_length=2000)
    new_password: str = PasswordField


class MessageOut(BaseModel):
    message: str
