import os
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_database
from app.models import LoginSession, User
from app.schemas import LoginRequest, RegisterRequest, VerifyEmailRequest
from app.services.email_service import send_email
from app.services.security import (
    create_token,
    hash_password,
    hash_token,
    normalize_email,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
bearer_scheme = HTTPBearer(auto_error=False)
SESSION_HOURS = 12
VERIFICATION_MINUTES = 30


def utc_now():
    return datetime.now(UTC).replace(tzinfo=None)


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(
    data: RegisterRequest,
    database: Session = Depends(get_database),
):
    email = normalize_email(data.email)

    existing_user = database.scalar(
        select(User).where(User.email == email)
    )
    if existing_user:
        raise HTTPException(status_code=409, detail="Email is already registered")

    verification_token = create_token()
    expires_at = utc_now() + timedelta(minutes=VERIFICATION_MINUTES)

    user = User(
        email=email,
        password_hash=hash_password(data.password),
        role="manager",
        email_verified=False,
        verification_token_hash=hash_token(verification_token),
        verification_expires_at=expires_at,
    )
    database.add(user)

    try:
        database.commit()
    except IntegrityError:
        database.rollback()
        raise HTTPException(status_code=409, detail="Email is already registered")

    frontend_url = os.getenv("FRONTEND_URL", "http://127.0.0.1:8000")
    verification_link = (
        f"{frontend_url}/?verify_token={verification_token}"
    )

    try:
        send_email(
            email,
            "Verify your StockPilot email",
            f"Open this link to verify your email within 30 minutes:\n\n"
            f"{verification_link}",
        )
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Account created, but verification email could not be sent",
        )

    return {"message": "Check your email for the verification link"}


@router.post("/verify-email")
def verify_email(
    data: VerifyEmailRequest,
    database: Session = Depends(get_database),
):
    user = database.scalar(
        select(User).where(
            User.verification_token_hash == hash_token(data.token)
        )
    )

    if (
        user is None
        or user.verification_expires_at is None
        or user.verification_expires_at < utc_now()
    ):
        raise HTTPException(
            status_code=400,
            detail="Verification link is invalid or expired",
        )

    user.email_verified = True
    user.verification_token_hash = None
    user.verification_expires_at = None
    database.commit()

    return {"message": "Email verified. You can now log in."}


@router.post("/login")
def login(
    data: LoginRequest,
    database: Session = Depends(get_database),
):
    email = normalize_email(data.email)
    user = database.scalar(select(User).where(User.email == email))

    if user is None or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email or password is incorrect")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="This account is inactive")

    if not user.email_verified:
        raise HTTPException(status_code=403, detail="Verify your email before logging in")

    token = create_token()
    expires_at = utc_now() + timedelta(hours=SESSION_HOURS)

    database.add(
        LoginSession(
            user_id=user.id,
            token_hash=hash_token(token),
            expires_at=expires_at,
        )
    )
    database.commit()

    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": SESSION_HOURS * 60 * 60,
        "role": user.role,
    }


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    database: Session = Depends(get_database),
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Please log in",
            headers={"WWW-Authenticate": "Bearer"},
        )

    login_session = database.scalar(
        select(LoginSession).where(
            LoginSession.token_hash == hash_token(credentials.credentials),
            LoginSession.revoked.is_(False),
            LoginSession.expires_at > utc_now(),
        )
    )

    if login_session is None:
        raise HTTPException(status_code=401, detail="Login session is invalid or expired")

    user = database.get(User, login_session.user_id)
    if user is None or not user.is_active or not user.email_verified:
        raise HTTPException(status_code=401, detail="Account is unavailable")

    return user


def require_manager(user: User = Depends(get_current_user)):
    if user.role != "manager":
        raise HTTPException(status_code=403, detail="Manager access required")
    return user