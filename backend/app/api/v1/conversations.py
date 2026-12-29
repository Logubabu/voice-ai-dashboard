"""Conversation history, search, filter, transcript export, and deletion endpoints."""

import json

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import AuthContext, get_auth_context
from app.core.errors import NotFoundError
from app.database.session import get_db
from app.models.conversation import Conversation
from app.schemas.platform import (
    ConversationDetailResponse,
    ConversationMessageResponse,
    ConversationResponse,
)

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.get("/", response_model=list[ConversationResponse])
async def list_conversations(
    agent_id: str | None = Query(default=None),
    status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[ConversationResponse]:
    stmt = select(Conversation).where(Conversation.organization_id == ctx.organization.id)
    if agent_id:
        stmt = stmt.where(Conversation.agent_id == agent_id)
    if status:
        stmt = stmt.where(Conversation.status == status)
    stmt = stmt.order_by(Conversation.started_at.desc()).limit(limit)
    rows = (await db.execute(stmt)).scalars().all()
    return [ConversationResponse.model_validate(r) for r in rows]


@router.get("/{conversation_id}", response_model=ConversationDetailResponse)
async def get_conversation(
    conversation_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> ConversationDetailResponse:
    stmt = (
        select(Conversation)
        .options(selectinload(Conversation.messages))
        .where(
            Conversation.id == conversation_id,
            Conversation.organization_id == ctx.organization.id,
        )
    )
    convo = (await db.execute(stmt)).scalar_one_or_none()
    if convo is None:
        raise NotFoundError("Conversation")
    detail = ConversationDetailResponse.model_validate(convo)
    detail.messages = [
        ConversationMessageResponse.model_validate(m)
        for m in sorted(convo.messages, key=lambda x: x.created_at)
    ]
    return detail


@router.get("/{conversation_id}/export")
async def export_transcript(
    conversation_id: str,
    format: str = Query(default="txt", pattern="^(txt|json)$"),
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> Response:
    stmt = (
        select(Conversation)
        .options(selectinload(Conversation.messages))
        .where(
            Conversation.id == conversation_id,
            Conversation.organization_id == ctx.organization.id,
        )
    )
    convo = (await db.execute(stmt)).scalar_one_or_none()
    if convo is None:
        raise NotFoundError("Conversation")
    ordered = sorted(convo.messages, key=lambda x: x.created_at)
    if format == "json":
        payload = {
            "conversation_id": convo.id,
            "started_at": convo.started_at.isoformat(),
            "duration_seconds": convo.duration_seconds,
            "messages": [
                {"role": m.role, "content": m.content, "interrupted": m.is_interrupted}
                for m in ordered
            ],
        }
        return Response(
            content=json.dumps(payload, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="transcript-{convo.id}.json"'},
        )
    lines = [f"[{m.role.upper()}] {m.content}" for m in ordered]
    return Response(
        content="\n".join(lines),
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="transcript-{convo.id}.txt"'},
    )


@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    convo = (
        await db.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if convo is None:
        raise NotFoundError("Conversation")
    await db.delete(convo)
    await db.commit()
    return {"message": "Conversation deleted."}
