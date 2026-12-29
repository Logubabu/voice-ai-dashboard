"""Authentication and tenant onboarding service."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import DEFAULT_FREE_MAX_AGENTS, DEFAULT_FREE_MAX_MONTHLY_MINUTES, UserRole
from app.core.errors import ConflictError, UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    verify_hash_constant_time,
    verify_password,
)
from app.models.identity import Organization, OrganizationMember, User, UserSession
from app.models.platform import Subscription
from app.services.audit_service import record_audit_event
from app.utils.common import slugify


async def _unique_org_slug(session: AsyncSession, name: str) -> str:
    base = slugify(name)
    slug = base
    counter = 1
    while (
        await session.execute(select(Organization.id).where(Organization.slug == slug))
    ).scalar_one_or_none():
        counter += 1
        slug = f"{base}-{counter}"
    return slug


async def register_user(
    session: AsyncSession,
    *,
    email: str,
    full_name: str,
    password: str,
    organization_name: str,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> tuple[User, Organization, str, str, str]:
    """Create user, tenant organization, membership, free subscription, and session tokens."""
    normalized_email = email.strip().lower()
    existing = (
        await session.execute(select(User.id).where(User.email == normalized_email))
    ).scalar_one_or_none()
    if existing:
        raise ConflictError("An account with this email already exists.")

    org_slug = await _unique_org_slug(session, organization_name)
    org = Organization(name=organization_name.strip(), slug=org_slug)
    session.add(org)
    await session.flush()

    verify_token = generate_opaque_token()
    user = User(
        email=normalized_email,
        full_name=full_name.strip(),
        password_hash=hash_password(password),
        role=UserRole.ADMIN,
        is_active=True,
        is_email_verified=False,
        email_verification_token_hash=hash_token(verify_token),
        last_login_at=datetime.now(UTC),
    )
    session.add(user)
    await session.flush()

    session.add(
        OrganizationMember(
            organization_id=org.id, user_id=user.id, role=UserRole.ADMIN, is_default=True
        )
    )
    session.add(
        Subscription(
            organization_id=org.id,
            plan_code="free",
            status="active",
            monthly_minute_limit=DEFAULT_FREE_MAX_MONTHLY_MINUTES,
            max_agents=DEFAULT_FREE_MAX_AGENTS,
        )
    )

    user_session = UserSession(
        user_id=user.id,
        organization_id=org.id,
        refresh_token_hash="pending",
        user_agent=user_agent,
        ip_address=ip_address,
        expires_at=datetime.now(UTC) + timedelta(days=7),
    )
    session.add(user_session)
    await session.flush()

    access_token = create_access_token(user.id, org.id, user.role)
    refresh_token, expires_at = create_refresh_token(user.id, org.id, user_session.id)
    user_session.refresh_token_hash = hash_token(refresh_token)
    user_session.expires_at = expires_at

    await record_audit_event(
        session,
        action="auth.register",
        resource_type="user",
        organization_id=org.id,
        user_id=user.id,
        resource_id=user.id,
        ip_address=ip_address,
        details={"email": normalized_email, "organization": org.name},
    )
    await session.commit()
    return user, org, access_token, refresh_token, verify_token


async def login_user(
    session: AsyncSession,
    *,
    email: str,
    password: str,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> tuple[User, Organization, str, str]:
    """Verify credentials with Argon2id and rotate a new session token pair."""
    normalized_email = email.strip().lower()
    user = (
        await session.execute(select(User).where(User.email == normalized_email))
    ).scalar_one_or_none()
    if user is None or not verify_password(password, user.password_hash):
        raise UnauthorizedError("Invalid email or password.")
    if not user.is_active:
        raise UnauthorizedError("Account is deactivated.")

    membership = (
        (
            await session.execute(
                select(OrganizationMember)
                .where(OrganizationMember.user_id == user.id)
                .order_by(OrganizationMember.is_default.desc())
            )
        )
        .scalars()
        .first()
    )
    if membership is None:
        raise UnauthorizedError("User does not belong to any organization.")

    org = (
        await session.execute(
            select(Organization).where(Organization.id == membership.organization_id)
        )
    ).scalar_one()
    user.last_login_at = datetime.now(UTC)

    user_session = UserSession(
        user_id=user.id,
        organization_id=org.id,
        refresh_token_hash="pending",
        user_agent=user_agent,
        ip_address=ip_address,
        expires_at=datetime.now(UTC) + timedelta(days=7),
    )
    session.add(user_session)
    await session.flush()

    access_token = create_access_token(user.id, org.id, membership.role)
    refresh_token, expires_at = create_refresh_token(user.id, org.id, user_session.id)
    user_session.refresh_token_hash = hash_token(refresh_token)
    user_session.expires_at = expires_at

    await record_audit_event(
        session,
        action="auth.login",
        resource_type="user",
        organization_id=org.id,
        user_id=user.id,
        resource_id=user.id,
        ip_address=ip_address,
    )
    await session.commit()
    return user, org, access_token, refresh_token


async def rotate_refresh_token(
    session: AsyncSession, raw_refresh_token: str
) -> tuple[User, Organization, str, str]:
    """Rotate refresh token securely; revoke reuse attempts."""
    try:
        payload = decode_token(raw_refresh_token, expected_type="refresh")
    except Exception as exc:
        raise UnauthorizedError("Invalid or expired refresh token.") from exc

    session_id = str(payload.get("sid", ""))
    user_session = (
        await session.execute(select(UserSession).where(UserSession.id == session_id))
    ).scalar_one_or_none()
    if user_session is None or user_session.revoked_at is not None:
        raise UnauthorizedError("Session has been revoked.")
    if not verify_hash_constant_time(raw_refresh_token, user_session.refresh_token_hash):
        user_session.revoked_at = datetime.now(UTC)
        await session.commit()
        raise UnauthorizedError("Refresh token reuse detected. Session revoked.")

    user = (
        await session.execute(select(User).where(User.id == user_session.user_id))
    ).scalar_one_or_none()
    org = (
        await session.execute(
            select(Organization).where(Organization.id == user_session.organization_id)
        )
    ).scalar_one_or_none()
    if user is None or org is None or not user.is_active:
        raise UnauthorizedError("Account unavailable.")

    membership = (
        await session.execute(
            select(OrganizationMember).where(
                OrganizationMember.user_id == user.id,
                OrganizationMember.organization_id == org.id,
            )
        )
    ).scalar_one_or_none()
    role = membership.role if membership else user.role

    access_token = create_access_token(user.id, org.id, role)
    new_refresh, expires_at = create_refresh_token(user.id, org.id, user_session.id)
    user_session.refresh_token_hash = hash_token(new_refresh)
    user_session.expires_at = expires_at
    await session.commit()
    return user, org, access_token, new_refresh
