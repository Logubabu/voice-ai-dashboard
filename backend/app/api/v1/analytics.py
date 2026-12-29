"""Real database-backed analytics endpoints (ZERO fabricated statistics)."""

from collections import defaultdict
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context
from app.core.constants import ConversationStatus
from app.database.session import get_db
from app.models.agent import Agent
from app.models.conversation import Conversation

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/overview")
async def analytics_overview(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    """Return real tenant-scoped dashboard KPI metrics."""
    org_id = ctx.organization.id
    total_agents = int(
        (
            await db.execute(select(func.count(Agent.id)).where(Agent.organization_id == org_id))
        ).scalar_one()
    )
    active_agents = int(
        (
            await db.execute(
                select(func.count(Agent.id)).where(
                    Agent.organization_id == org_id, Agent.is_active.is_(True)
                )
            )
        ).scalar_one()
    )
    stats_row = (
        await db.execute(
            select(
                func.count(Conversation.id),
                func.coalesce(func.sum(Conversation.duration_seconds), 0.0),
                func.avg(Conversation.duration_seconds),
                func.avg(Conversation.avg_total_latency_ms),
                func.coalesce(func.sum(Conversation.tokens_used), 0),
            ).where(Conversation.organization_id == org_id)
        )
    ).one()

    total_conversations = int(stats_row[0] or 0)
    failed_count = int(
        (
            await db.execute(
                select(func.count(Conversation.id)).where(
                    Conversation.organization_id == org_id,
                    Conversation.status == ConversationStatus.FAILED,
                )
            )
        ).scalar_one()
    )
    completed_count = int(
        (
            await db.execute(
                select(func.count(Conversation.id)).where(
                    Conversation.organization_id == org_id,
                    Conversation.status == ConversationStatus.COMPLETED,
                )
            )
        ).scalar_one()
    )

    recent_rows = (
        (
            await db.execute(
                select(Conversation)
                .where(Conversation.organization_id == org_id)
                .order_by(Conversation.started_at.desc())
                .limit(5)
            )
        )
        .scalars()
        .all()
    )

    return {
        "total_agents": total_agents,
        "active_agents": active_agents,
        "total_conversations": total_conversations,
        "total_voice_minutes": round(float(stats_row[1] or 0.0) / 60.0, 2),
        "avg_conversation_duration_seconds": (
            round(float(stats_row[2]), 2) if stats_row[2] is not None else None
        ),
        "avg_response_latency_ms": (
            round(float(stats_row[3]), 2) if stats_row[3] is not None else None
        ),
        "total_tokens_used": int(stats_row[4] or 0),
        "error_rate_percent": (
            round((failed_count / total_conversations) * 100, 2) if total_conversations else 0.0
        ),
        "completion_rate_percent": (
            round((completed_count / total_conversations) * 100, 2) if total_conversations else 0.0
        ),
        "recent_conversations": [
            {
                "id": c.id,
                "agent_id": c.agent_id,
                "status": c.status,
                "channel": c.channel,
                "started_at": c.started_at.isoformat(),
                "duration_seconds": c.duration_seconds,
                "avg_total_latency_ms": c.avg_total_latency_ms,
            }
            for c in recent_rows
        ],
    }


@router.get("/trends")
async def analytics_trends(
    days: int = Query(default=14, ge=1, le=90),
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    """Aggregate real daily conversation counts and voice minutes."""
    cutoff = datetime.now(UTC) - timedelta(days=days)
    rows = (
        (
            await db.execute(
                select(Conversation).where(
                    Conversation.organization_id == ctx.organization.id,
                    Conversation.started_at >= cutoff,
                )
            )
        )
        .scalars()
        .all()
    )
    buckets: dict[str, dict[str, float]] = defaultdict(lambda: {"conversations": 0, "minutes": 0.0})
    for convo in rows:
        day_key = convo.started_at.date().isoformat()
        buckets[day_key]["conversations"] += 1
        buckets[day_key]["minutes"] += (convo.duration_seconds or 0.0) / 60.0

    series = [
        {
            "date": day,
            "conversations": int(vals["conversations"]),
            "voice_minutes": round(vals["minutes"], 2),
        }
        for day, vals in sorted(buckets.items())
    ]
    return {"days": days, "series": series}


@router.get("/providers")
async def analytics_providers(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    """Summarize actual LLM provider usage across conversations."""
    rows = (
        await db.execute(
            select(Conversation.llm_provider, func.count(Conversation.id))
            .where(Conversation.organization_id == ctx.organization.id)
            .group_by(Conversation.llm_provider)
        )
    ).all()
    return {
        "llm_usage": [
            {"provider": prov or "unassigned", "conversations": int(count)} for prov, count in rows
        ]
    }
