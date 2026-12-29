"""Prefix-indexed SHA-256 API key management endpoints."""

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context, require_roles
from app.core.constants import UserRole
from app.core.errors import NotFoundError
from app.core.security import generate_api_key
from app.database.session import get_db
from app.models.platform import ApiKey
from app.schemas.platform import ApiKeyCreatedResponse, ApiKeyCreateRequest, ApiKeyResponse
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/api-keys", tags=["api-keys"])


@router.get("/", response_model=list[ApiKeyResponse])
async def list_api_keys(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[ApiKeyResponse]:
    rows = (
        (
            await db.execute(
                select(ApiKey)
                .where(ApiKey.organization_id == ctx.organization.id)
                .order_by(ApiKey.created_at.desc())
            )
        )
        .scalars()
        .all()
    )
    return [ApiKeyResponse.model_validate(r) for r in rows]


@router.post("/", response_model=ApiKeyCreatedResponse, status_code=201)
async def create_api_key(
    payload: ApiKeyCreateRequest,
    ctx: AuthContext = Depends(require_roles(UserRole.ADMIN, UserRole.CLIENT)),
    db: AsyncSession = Depends(get_db),
) -> ApiKeyCreatedResponse:
    """Create a new API key; plaintext value is returned ONLY once."""
    plaintext, prefix, key_hash = generate_api_key()
    expires_at = (
        datetime.now(UTC) + timedelta(days=payload.expires_in_days)
        if payload.expires_in_days
        else None
    )
    key = ApiKey(
        organization_id=ctx.organization.id,
        created_by_user_id=ctx.user_id,
        name=payload.name.strip(),
        key_prefix=prefix,
        key_hash=key_hash,
        scopes=payload.scopes,
        rate_limit_per_minute=payload.rate_limit_per_minute,
        expires_at=expires_at,
    )
    db.add(key)
    await record_audit_event(
        db,
        action="api_key.create",
        resource_type="api_key",
        organization_id=ctx.organization.id,
        user_id=ctx.user_id,
        details={"name": key.name, "prefix": prefix},
    )
    await db.commit()
    base = ApiKeyResponse.model_validate(key).model_dump()
    return ApiKeyCreatedResponse(**base, api_key=plaintext)


@router.delete("/{key_id}")
async def revoke_api_key(
    key_id: str,
    ctx: AuthContext = Depends(require_roles(UserRole.ADMIN, UserRole.CLIENT)),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    key = (
        await db.execute(
            select(ApiKey).where(ApiKey.id == key_id, ApiKey.organization_id == ctx.organization.id)
        )
    ).scalar_one_or_none()
    if key is None:
        raise NotFoundError("API key")
    key.revoked_at = datetime.now(UTC)
    await record_audit_event(
        db,
        action="api_key.revoke",
        resource_type="api_key",
        organization_id=ctx.organization.id,
        user_id=ctx.user_id,
        resource_id=key.id,
    )
    await db.commit()
    return {"message": "API key revoked."}
