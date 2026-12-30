"""User profile and admin user-management endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context, require_roles
from app.core.constants import UserRole
from app.core.errors import AppError, ConflictError, ForbiddenError, NotFoundError
from app.core.security import hash_password
from app.database.session import get_db
from app.models.identity import Organization, OrganizationMember, User, UserSession
from app.schemas.auth import (
    AdminUserCreateRequest,
    AdminUserDetailResponse,
    AdminUserRoleUpdateRequest,
    UserResponse,
    UserStatusUpdateRequest,
    UserUpdateRequest,
)
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/users", tags=["users"])


async def _load_target_membership(
    db: AsyncSession, ctx: AuthContext, user_id: str
) -> tuple[User, OrganizationMember | None]:
    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if user is None:
        raise NotFoundError("User")
    membership = (
        await db.execute(
            select(OrganizationMember).where(
                OrganizationMember.user_id == user_id,
                OrganizationMember.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if ctx.role != UserRole.SUPER_ADMIN and membership is None:
        raise NotFoundError("User")
    return user, membership


@router.get("/me", response_model=UserResponse)
async def get_profile(ctx: AuthContext = Depends(get_auth_context)) -> UserResponse:
    """Return authenticated user profile."""
    if ctx.user is None:
        raise NotFoundError("User profile")
    return UserResponse.model_validate(ctx.user)


@router.patch("/me", response_model=UserResponse)
async def update_profile(
    payload: UserUpdateRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """Update authenticated user profile fields."""
    if ctx.user is None:
        raise NotFoundError("User profile")
    if payload.full_name is not None:
        ctx.user.full_name = payload.full_name.strip()
    if payload.avatar_url is not None:
        ctx.user.avatar_url = payload.avatar_url.strip()
    await db.commit()
    return UserResponse.model_validate(ctx.user)


@router.get("/", response_model=list[AdminUserDetailResponse])
async def list_users(
    search: str | None = Query(default=None),
    role: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    ctx: AuthContext = Depends(require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> list[AdminUserDetailResponse]:
    """List users with full details (scoped to organization for admins, global for super_admin)."""
    stmt = (
        select(User, OrganizationMember, Organization)
        .join(OrganizationMember, OrganizationMember.user_id == User.id)
        .join(Organization, Organization.id == OrganizationMember.organization_id)
    )
    if ctx.role != UserRole.SUPER_ADMIN:
        stmt = stmt.where(OrganizationMember.organization_id == ctx.organization.id)
    if role:
        stmt = stmt.where(OrganizationMember.role == role)
    if is_active is not None:
        stmt = stmt.where(User.is_active.is_(is_active))
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where((User.email.ilike(pattern)) | (User.full_name.ilike(pattern)))
    stmt = stmt.order_by(User.created_at.desc())

    rows = (await db.execute(stmt)).all()
    user_ids = [u.id for u, _, _ in rows]
    session_counts: dict[str, int] = {}
    if user_ids:
        count_rows = (
            await db.execute(
                select(UserSession.user_id, func.count(UserSession.id))
                .where(UserSession.user_id.in_(user_ids), UserSession.revoked_at.is_(None))
                .group_by(UserSession.user_id)
            )
        ).all()
        session_counts = {str(uid): int(cnt) for uid, cnt in count_rows}

    return [
        AdminUserDetailResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=member.role,
            is_active=user.is_active,
            is_email_verified=user.is_email_verified,
            avatar_url=user.avatar_url,
            organization_id=org.id,
            organization_name=org.name,
            sessions_count=session_counts.get(user.id, 0),
            last_login_at=user.last_login_at,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )
        for user, member, org in rows
    ]


@router.post("/", response_model=AdminUserDetailResponse, status_code=201)
async def create_user(
    payload: AdminUserCreateRequest,
    ctx: AuthContext = Depends(require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> AdminUserDetailResponse:
    """Create a user directly inside the caller's organization."""
    normalized_email = payload.email.strip().lower()
    existing = (
        await db.execute(select(User.id).where(User.email == normalized_email))
    ).scalar_one_or_none()
    if existing:
        raise ConflictError("A user with this email already exists.")

    user = User(
        email=normalized_email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=payload.role,
        is_active=True,
        is_email_verified=True,
    )
    db.add(user)
    await db.flush()

    member = OrganizationMember(
        organization_id=ctx.organization.id,
        user_id=user.id,
        role=payload.role,
        is_default=True,
    )
    db.add(member)
    await record_audit_event(
        db,
        action="user.create",
        resource_type="user",
        organization_id=ctx.organization.id,
        user_id=ctx.user_id,
        resource_id=user.id,
        details={"email": normalized_email, "role": payload.role},
    )
    await db.commit()
    return AdminUserDetailResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=member.role,
        is_active=user.is_active,
        is_email_verified=user.is_email_verified,
        avatar_url=user.avatar_url,
        organization_id=ctx.organization.id,
        organization_name=ctx.organization.name,
        sessions_count=0,
        last_login_at=user.last_login_at,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


@router.patch("/{user_id}/status", response_model=UserResponse)
async def set_user_status(
    user_id: str,
    payload: UserStatusUpdateRequest,
    ctx: AuthContext = Depends(require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """Activate or deactivate a user within the admin's organization."""
    if ctx.user_id == user_id and not payload.is_active:
        raise AppError("SELF_DEACTIVATE", "You cannot deactivate your own active account.", 400)
    user, _member = await _load_target_membership(db, ctx, user_id)
    user.is_active = payload.is_active
    await record_audit_event(
        db,
        action="user.status_update",
        resource_type="user",
        organization_id=ctx.organization.id,
        user_id=ctx.user_id,
        resource_id=user.id,
        details={"is_active": payload.is_active},
    )
    await db.commit()
    return UserResponse.model_validate(user)


@router.patch("/{user_id}/role", response_model=UserResponse)
async def set_user_role(
    user_id: str,
    payload: AdminUserRoleUpdateRequest,
    ctx: AuthContext = Depends(require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """Update a user's role within the organization."""
    if payload.role == UserRole.SUPER_ADMIN and ctx.role != UserRole.SUPER_ADMIN:
        raise ForbiddenError("Only a super_admin can assign the super_admin role.")
    user, member = await _load_target_membership(db, ctx, user_id)
    user.role = payload.role
    if member is not None:
        member.role = payload.role
    await record_audit_event(
        db,
        action="user.role_update",
        resource_type="user",
        organization_id=ctx.organization.id,
        user_id=ctx.user_id,
        resource_id=user.id,
        details={"role": payload.role},
    )
    await db.commit()
    return UserResponse.model_validate(user)
