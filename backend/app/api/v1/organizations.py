"""Organization profile, team management, invitations, and audit log endpoints."""

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context, require_roles
from app.core.constants import UserRole
from app.core.errors import ConflictError, NotFoundError
from app.core.security import generate_opaque_token, hash_token
from app.database.session import get_db
from app.models.identity import OrganizationMember, User, UserInvitation
from app.models.platform import AuditLog
from app.schemas.auth import (
    AuditLogResponse,
    InviteMemberRequest,
    MemberResponse,
    OrganizationResponse,
    OrganizationUpdateRequest,
    UpdateMemberRoleRequest,
)
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.get("/current", response_model=OrganizationResponse)
async def get_current_org(ctx: AuthContext = Depends(get_auth_context)) -> OrganizationResponse:
    """Return the authenticated caller's organization."""
    return OrganizationResponse.model_validate(ctx.organization)


@router.patch("/current", response_model=OrganizationResponse)
async def update_current_org(
    payload: OrganizationUpdateRequest,
    ctx: AuthContext = Depends(require_roles(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> OrganizationResponse:
    """Update organization name or settings."""
    if payload.name is not None:
        ctx.organization.name = payload.name.strip()
    if payload.settings is not None:
        ctx.organization.settings = payload.settings
    await record_audit_event(
        db,
        action="organization.update",
        resource_type="organization",
        organization_id=ctx.organization.id,
        user_id=ctx.user_id,
        resource_id=ctx.organization.id,
    )
    await db.commit()
    return OrganizationResponse.model_validate(ctx.organization)


@router.get("/members", response_model=list[MemberResponse])
async def list_members(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[MemberResponse]:
    """List members belonging strictly to the caller's organization."""
    stmt = (
        select(OrganizationMember, User)
        .join(User, User.id == OrganizationMember.user_id)
        .where(OrganizationMember.organization_id == ctx.organization.id)
        .order_by(OrganizationMember.created_at.asc())
    )
    rows = (await db.execute(stmt)).all()
    return [
        MemberResponse(
            id=member.id,
            user_id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=member.role,
            is_active=user.is_active,
            joined_at=member.created_at,
        )
        for member, user in rows
    ]


@router.post("/invites", status_code=201)
async def invite_member(
    payload: InviteMemberRequest,
    ctx: AuthContext = Depends(require_roles(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Create a tenant-scoped team invitation."""
    email = payload.email.lower()
    existing_member = (
        await db.execute(
            select(OrganizationMember.id)
            .join(User, User.id == OrganizationMember.user_id)
            .where(
                OrganizationMember.organization_id == ctx.organization.id,
                User.email == email,
            )
        )
    ).scalar_one_or_none()
    if existing_member:
        raise ConflictError("User is already a member of this organization.")

    raw_token = generate_opaque_token()
    invite = UserInvitation(
        organization_id=ctx.organization.id,
        email=email,
        role=payload.role,
        token_hash=hash_token(raw_token),
        invited_by_user_id=ctx.user_id,
        expires_at=datetime.now(UTC) + timedelta(days=7),
    )
    db.add(invite)
    await record_audit_event(
        db,
        action="team.invite",
        resource_type="invitation",
        organization_id=ctx.organization.id,
        user_id=ctx.user_id,
        details={"email": email, "role": payload.role},
    )
    await db.commit()
    return {"id": invite.id, "email": email, "status": "pending", "role": payload.role}


@router.patch("/members/{member_id}")
async def update_member_role(
    member_id: str,
    payload: UpdateMemberRoleRequest,
    ctx: AuthContext = Depends(require_roles(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Update a team member's role within the organization."""
    member = (
        await db.execute(
            select(OrganizationMember).where(
                OrganizationMember.id == member_id,
                OrganizationMember.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if member is None:
        raise NotFoundError("Organization member")
    member.role = payload.role
    await record_audit_event(
        db,
        action="team.role_update",
        resource_type="organization_member",
        organization_id=ctx.organization.id,
        user_id=ctx.user_id,
        resource_id=member.id,
        details={"new_role": payload.role},
    )
    await db.commit()
    return {"id": member.id, "role": member.role}


@router.delete("/members/{member_id}")
async def remove_member(
    member_id: str,
    ctx: AuthContext = Depends(require_roles(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Remove a member from the organization."""
    member = (
        await db.execute(
            select(OrganizationMember).where(
                OrganizationMember.id == member_id,
                OrganizationMember.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if member is None:
        raise NotFoundError("Organization member")
    await db.delete(member)
    await record_audit_event(
        db,
        action="team.remove",
        resource_type="organization_member",
        organization_id=ctx.organization.id,
        user_id=ctx.user_id,
        resource_id=member_id,
    )
    await db.commit()
    return {"message": "Member removed."}


@router.get("/audit-logs", response_model=list[AuditLogResponse])
async def list_audit_logs(
    ctx: AuthContext = Depends(require_roles(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> list[AuditLogResponse]:
    """Return latest 100 tenant-scoped audit logs."""
    rows = (
        (
            await db.execute(
                select(AuditLog)
                .where(AuditLog.organization_id == ctx.organization.id)
                .order_by(AuditLog.created_at.desc())
                .limit(100)
            )
        )
        .scalars()
        .all()
    )
    return [AuditLogResponse.model_validate(r) for r in rows]
