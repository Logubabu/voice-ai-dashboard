"""Integrations vault (Fernet-encrypted credentials) and telephony adapter catalog."""

import json

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context
from app.core.errors import NotFoundError
from app.core.security import encrypt_secret
from app.database.session import get_db
from app.integrations.telephony import list_telephony_adapters
from app.models.platform import Integration
from app.schemas.platform import IntegrationCreateRequest, IntegrationResponse

router = APIRouter(prefix="/integrations", tags=["integrations"])


@router.get("/", response_model=list[IntegrationResponse])
async def list_integrations(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[IntegrationResponse]:
    rows = (
        (
            await db.execute(
                select(Integration)
                .where(Integration.organization_id == ctx.organization.id)
                .order_by(Integration.created_at.desc())
            )
        )
        .scalars()
        .all()
    )
    return [
        IntegrationResponse(
            id=r.id,
            name=r.name,
            connector_type=r.connector_type,
            is_enabled=r.is_enabled,
            config=r.config,
            has_credentials=bool(r.encrypted_credentials),
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.post("/", response_model=IntegrationResponse, status_code=201)
async def create_integration(
    payload: IntegrationCreateRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> IntegrationResponse:
    encrypted = encrypt_secret(json.dumps(payload.credentials)) if payload.credentials else None
    item = Integration(
        organization_id=ctx.organization.id,
        name=payload.name.strip(),
        connector_type=payload.connector_type.strip().lower(),
        is_enabled=payload.is_enabled,
        config=payload.config,
        encrypted_credentials=encrypted,
    )
    db.add(item)
    await db.commit()
    return IntegrationResponse(
        id=item.id,
        name=item.name,
        connector_type=item.connector_type,
        is_enabled=item.is_enabled,
        config=item.config,
        has_credentials=bool(item.encrypted_credentials),
        created_at=item.created_at,
    )


@router.delete("/{integration_id}")
async def delete_integration(
    integration_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    item = (
        await db.execute(
            select(Integration).where(
                Integration.id == integration_id,
                Integration.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if item is None:
        raise NotFoundError("Integration")
    await db.delete(item)
    await db.commit()
    return {"message": "Integration deleted."}


@router.get("/telephony-adapters")
async def get_telephony_adapters() -> dict[str, object]:
    """List optional telephony/SIP adapters preserved from legacy audit."""
    return {
        "adapters": [
            {
                "provider": a.provider,
                "is_open_source": a.is_open_source,
                "configured": a.configured,
                "notes": a.notes,
            }
            for a in list_telephony_adapters()
        ]
    }
