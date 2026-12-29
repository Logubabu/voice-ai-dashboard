"""Audit logging service with automatic secret redaction."""

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import redact_dict
from app.models.platform import AuditLog


async def record_audit_event(
    session: AsyncSession,
    *,
    action: str,
    resource_type: str,
    organization_id: str | None = None,
    user_id: str | None = None,
    resource_id: str | None = None,
    ip_address: str | None = None,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    """Persist an immutable, redacted audit log record."""
    entry = AuditLog(
        organization_id=organization_id,
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        ip_address=ip_address,
        details=redact_dict(details or {}),
    )
    session.add(entry)
    return entry
