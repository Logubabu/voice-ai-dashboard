"""Pydantic schemas for auth, users, organizations, and invitations."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=8, max_length=128)
    organization_name: str = Field(min_length=2, max_length=150)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshTokenRequest(BaseModel):
    refresh_token: str | None = None


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=16)
    new_password: str = Field(min_length=8, max_length=128)


class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=16)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    is_email_verified: bool
    avatar_url: str | None = None
    last_login_at: datetime | None = None
    created_at: datetime


class OrganizationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    slug: str
    is_active: bool
    settings: dict[str, object]
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserResponse
    organization: OrganizationResponse


class UserUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    avatar_url: str | None = Field(default=None, max_length=500)


class UserStatusUpdateRequest(BaseModel):
    is_active: bool


class AdminUserCreateRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=8, max_length=128)
    role: str = Field(default="user", pattern="^(super_admin|admin|client|user)$")


class AdminUserRoleUpdateRequest(BaseModel):
    role: str = Field(pattern="^(super_admin|admin|client|user)$")


class AdminUserDetailResponse(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    is_email_verified: bool
    avatar_url: str | None = None
    organization_id: str | None = None
    organization_name: str | None = None
    sessions_count: int = 0
    last_login_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class OrganizationUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    settings: dict[str, object] | None = None


class InviteMemberRequest(BaseModel):
    email: EmailStr
    role: str = "user"


class UpdateMemberRoleRequest(BaseModel):
    role: str


class MemberResponse(BaseModel):
    id: str
    user_id: str
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    joined_at: datetime


class SessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_agent: str | None = None
    ip_address: str | None = None
    expires_at: datetime
    revoked_at: datetime | None = None
    created_at: datetime


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str | None = None
    user_id: str | None = None
    action: str
    resource_type: str
    resource_id: str | None = None
    ip_address: str | None = None
    details: dict[str, object]
    created_at: datetime
