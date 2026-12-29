"""User profile management endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context, require_roles
from app.core.constants import UserRole
from app.core.errors import NotFoundError
from app.database.session import get_db
from app.models.identity import User
from app.schemas.auth import UserResponse, UserStatusUpdateRequest, UserUpdateRequest

router = APIRouter(prefix="/users", tags=["users"])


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


@router.patch("/{user_id}/status", response_model=UserResponse)
async def set_user_status(
    user_id: str,
    payload: UserStatusUpdateRequest,
    _ctx: AuthContext = Depends(require_roles(UserRole.SUPER_ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """Activate or deactivate a platform user (super admin only)."""
    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if user is None:
        raise NotFoundError("User")
    user.is_active = payload.is_active
    await db.commit()
    return UserResponse.model_validate(user)
