"""Authentication, token rotation, verification, password reset, and session endpoints."""

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context
from app.core.config import get_settings
from app.core.constants import ACCESS_COOKIE_NAME, REFRESH_COOKIE_NAME
from app.core.errors import NotFoundError, UnauthorizedError
from app.core.security import generate_opaque_token, hash_password, hash_token
from app.database.session import get_db
from app.models.identity import User, UserSession
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    OrganizationResponse,
    RefreshTokenRequest,
    RegisterRequest,
    ResetPasswordRequest,
    SessionResponse,
    TokenResponse,
    UserResponse,
    VerifyEmailRequest,
)
from app.services.auth_service import login_user, register_user, rotate_refresh_token

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    sec = get_settings().security
    response.set_cookie(
        key=ACCESS_COOKIE_NAME,
        value=access_token,
        httponly=True,
        secure=sec.cookie_secure,
        samesite=sec.cookie_samesite,  # type: ignore[arg-type]
        max_age=sec.access_token_expire_minutes * 60,
    )
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=sec.cookie_secure,
        samesite=sec.cookie_samesite,  # type: ignore[arg-type]
        max_age=sec.refresh_token_expire_days * 86400,
    )


@router.post("/register", response_model=TokenResponse, status_code=201)
async def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Register a new user and isolated tenant organization."""
    user, org, access_token, refresh_token, _verify_token = await register_user(
        db,
        email=payload.email,
        full_name=payload.full_name,
        password=payload.password,
        organization_name=payload.organization_name,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )
    _set_auth_cookies(response, access_token, refresh_token)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=UserResponse.model_validate(user),
        organization=OrganizationResponse.model_validate(org),
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Authenticate using Argon2id and issue JWT + rotated refresh token."""
    user, org, access_token, refresh_token = await login_user(
        db,
        email=payload.email,
        password=payload.password,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )
    _set_auth_cookies(response, access_token, refresh_token)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=UserResponse.model_validate(user),
        organization=OrganizationResponse.model_validate(org),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    payload: RefreshTokenRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Rotate refresh token and return a new token pair."""
    raw = payload.refresh_token or request.cookies.get(REFRESH_COOKIE_NAME)
    if not raw:
        raise UnauthorizedError("Refresh token missing.")
    user, org, access_token, new_refresh = await rotate_refresh_token(db, raw)
    _set_auth_cookies(response, access_token, new_refresh)
    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh,
        user=UserResponse.model_validate(user),
        organization=OrganizationResponse.model_validate(org),
    )


@router.post("/logout")
async def logout(response: Response) -> dict[str, str]:
    """Clear HTTP-only auth cookies."""
    response.delete_cookie(ACCESS_COOKIE_NAME)
    response.delete_cookie(REFRESH_COOKIE_NAME)
    return {"message": "Logged out."}


@router.get("/me")
async def me(ctx: AuthContext = Depends(get_auth_context)) -> dict[str, object]:
    """Return current authenticated user, organization, and effective role."""
    return {
        "user": UserResponse.model_validate(ctx.user) if ctx.user else None,
        "organization": OrganizationResponse.model_validate(ctx.organization),
        "role": ctx.role,
    }


@router.post("/forgot-password")
async def forgot_password(
    payload: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)
) -> dict[str, str]:
    """Issue password reset token without leaking whether email exists."""
    user = (
        await db.execute(select(User).where(User.email == payload.email.lower()))
    ).scalar_one_or_none()
    if user:
        raw_token = generate_opaque_token()
        user.password_reset_token_hash = hash_token(raw_token)
        user.password_reset_expires_at = datetime.now(UTC) + timedelta(hours=1)
        await db.commit()
    return {"message": "If an account exists for that email, a reset link has been queued."}


@router.post("/reset-password")
async def reset_password(
    payload: ResetPasswordRequest, db: AsyncSession = Depends(get_db)
) -> dict[str, str]:
    """Reset password using a valid one-time reset token."""
    token_hash = hash_token(payload.token)
    user = (
        await db.execute(select(User).where(User.password_reset_token_hash == token_hash))
    ).scalar_one_or_none()
    if (
        user is None
        or user.password_reset_expires_at is None
        or user.password_reset_expires_at.replace(tzinfo=UTC) < datetime.now(UTC)
    ):
        raise UnauthorizedError("Invalid or expired reset token.")
    user.password_hash = hash_password(payload.new_password)
    user.password_reset_token_hash = None
    user.password_reset_expires_at = None
    await db.commit()
    return {"message": "Password updated successfully."}


@router.post("/verify-email")
async def verify_email(
    payload: VerifyEmailRequest, db: AsyncSession = Depends(get_db)
) -> dict[str, str]:
    """Mark user email as verified."""
    token_hash = hash_token(payload.token)
    user = (
        await db.execute(select(User).where(User.email_verification_token_hash == token_hash))
    ).scalar_one_or_none()
    if user is None:
        raise UnauthorizedError("Invalid verification token.")
    user.is_email_verified = True
    user.email_verification_token_hash = None
    await db.commit()
    return {"message": "Email verified."}


@router.get("/sessions", response_model=list[SessionResponse])
async def list_sessions(
    ctx: AuthContext = Depends(get_auth_context), db: AsyncSession = Depends(get_db)
) -> list[SessionResponse]:
    """List current user's active and historical sessions."""
    if not ctx.user_id:
        return []
    rows = (
        (
            await db.execute(
                select(UserSession)
                .where(UserSession.user_id == ctx.user_id)
                .order_by(UserSession.created_at.desc())
            )
        )
        .scalars()
        .all()
    )
    return [SessionResponse.model_validate(r) for r in rows]


@router.delete("/sessions/{session_id}")
async def revoke_session(
    session_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Revoke a specific user session."""
    row = (
        await db.execute(
            select(UserSession).where(
                UserSession.id == session_id, UserSession.user_id == ctx.user_id
            )
        )
    ).scalar_one_or_none()
    if row is None:
        raise NotFoundError("Session")
    row.revoked_at = datetime.now(UTC)
    await db.commit()
    return {"message": "Session revoked."}
