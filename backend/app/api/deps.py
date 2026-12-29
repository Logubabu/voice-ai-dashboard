"""FastAPI authentication, tenant isolation, and RBAC dependencies."""

from dataclasses import dataclass
from datetime import UTC, datetime

from fastapi import Depends, Header, Query, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import ACCESS_COOKIE_NAME, API_KEY_DISPLAY_LEN, UserRole
from app.core.errors import ForbiddenError, UnauthorizedError
from app.core.security import decode_token, verify_hash_constant_time
from app.database.session import get_db, set_tenant_rls_context
from app.models.identity import Organization, User
from app.models.platform import ApiKey


@dataclass(slots=True)
class AuthContext:
    """Resolved authenticated caller bound to a single tenant organization."""

    user: User | None
    organization: Organization
    role: str
    auth_method: str  # "jwt" | "api_key"
    api_key_id: str | None = None

    @property
    def user_id(self) -> str | None:
        return self.user.id if self.user else None


def _extract_bearer(authorization: str | None) -> str | None:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization.split(" ", 1)[1].strip()
    return None


async def get_auth_context(
    request: Request,
    authorization: str | None = Header(default=None),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    token_query: str | None = Query(default=None, alias="token"),
    db: AsyncSession = Depends(get_db),
) -> AuthContext:
    """Authenticate caller via JWT Bearer, HTTP-only cookie, or prefix-indexed API key."""
    # 1. Check API key first (O(1) prefix index lookup)
    if x_api_key:
        prefix = x_api_key[:API_KEY_DISPLAY_LEN]
        candidates = (
            (
                await db.execute(
                    select(ApiKey).where(ApiKey.key_prefix == prefix, ApiKey.revoked_at.is_(None))
                )
            )
            .scalars()
            .all()
        )
        for key in candidates:
            if verify_hash_constant_time(x_api_key, key.key_hash):
                if key.expires_at and key.expires_at.replace(tzinfo=UTC) < datetime.now(UTC):
                    raise UnauthorizedError("API key has expired.")
                org = (
                    await db.execute(
                        select(Organization).where(Organization.id == key.organization_id)
                    )
                ).scalar_one_or_none()
                if org is None or not org.is_active:
                    raise UnauthorizedError("Organization is inactive.")
                key.usage_count += 1
                key.last_used_at = datetime.now(UTC)
                await db.commit()
                await set_tenant_rls_context(db, org.id)
                return AuthContext(
                    user=None,
                    organization=org,
                    role=UserRole.CLIENT,
                    auth_method="api_key",
                    api_key_id=key.id,
                )
        raise UnauthorizedError("Invalid API key.")

    # 2. Check JWT (header, cookie, or query token for WS handshake)
    raw_token = (
        _extract_bearer(authorization) or request.cookies.get(ACCESS_COOKIE_NAME) or token_query
    )
    if not raw_token:
        raise UnauthorizedError("Authentication credentials required.")
    try:
        payload = decode_token(raw_token, expected_type="access")
    except Exception as exc:
        raise UnauthorizedError("Invalid or expired access token.") from exc

    user_id = str(payload.get("sub", ""))
    org_id = str(payload.get("org_id", ""))
    role = str(payload.get("role", UserRole.USER))

    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if user is None or not user.is_active:
        raise UnauthorizedError("User account is inactive or missing.")
    org = (
        await db.execute(select(Organization).where(Organization.id == org_id))
    ).scalar_one_or_none()
    if org is None or not org.is_active:
        raise UnauthorizedError("Organization is inactive or missing.")

    await set_tenant_rls_context(db, org.id)
    return AuthContext(user=user, organization=org, role=role, auth_method="jwt")


def require_roles(*allowed_roles: str):
    """Return a dependency restricting access to explicit RBAC roles."""

    async def _guard(ctx: AuthContext = Depends(get_auth_context)) -> AuthContext:
        if ctx.role not in allowed_roles and ctx.role != UserRole.SUPER_ADMIN:
            raise ForbiddenError("Insufficient role permissions.")
        return ctx

    return _guard
