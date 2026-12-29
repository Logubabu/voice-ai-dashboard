"""Voice Agent CRUD, duplicate, toggle, and real usage endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import AuthContext, get_auth_context
from app.core.errors import NotFoundError
from app.database.session import get_db
from app.models.agent import Agent, AgentConfiguration
from app.models.conversation import Conversation
from app.schemas.agent import AgentCreateRequest, AgentResponse, AgentUpdateRequest
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/agents", tags=["agents"])


async def _get_org_agent(db: AsyncSession, org_id: str, agent_id: str) -> Agent:
    stmt = (
        select(Agent)
        .options(selectinload(Agent.configuration))
        .where(Agent.id == agent_id, Agent.organization_id == org_id)
    )
    agent = (await db.execute(stmt)).scalar_one_or_none()
    if agent is None:
        raise NotFoundError("Agent")
    return agent


@router.get("/", response_model=list[AgentResponse])
async def list_agents(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[AgentResponse]:
    """List all voice agents scoped strictly to the caller's organization."""
    stmt = (
        select(Agent)
        .options(selectinload(Agent.configuration))
        .where(Agent.organization_id == ctx.organization.id)
        .order_by(Agent.created_at.desc())
    )
    rows = (await db.execute(stmt)).scalars().all()
    return [AgentResponse.model_validate(r) for r in rows]


@router.post("/", response_model=AgentResponse, status_code=201)
async def create_agent(
    payload: AgentCreateRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> AgentResponse:
    """Create a voice agent with independent provider, prompt, and tool configuration."""
    agent = Agent(
        organization_id=ctx.organization.id,
        created_by_user_id=ctx.user_id,
        name=payload.name.strip(),
        description=payload.description,
        language=payload.language,
        is_active=payload.is_active,
    )
    db.add(agent)
    await db.flush()
    config = AgentConfiguration(agent_id=agent.id, **payload.configuration.model_dump())
    db.add(config)
    await record_audit_event(
        db,
        action="agent.create",
        resource_type="agent",
        organization_id=ctx.organization.id,
        user_id=ctx.user_id,
        resource_id=agent.id,
        details={"name": agent.name},
    )
    await db.commit()
    return AgentResponse.model_validate(await _get_org_agent(db, ctx.organization.id, agent.id))


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> AgentResponse:
    """Retrieve a single tenant-scoped voice agent."""
    return AgentResponse.model_validate(await _get_org_agent(db, ctx.organization.id, agent_id))


@router.patch("/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: str,
    payload: AgentUpdateRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> AgentResponse:
    """Update an agent and/or its configuration."""
    agent = await _get_org_agent(db, ctx.organization.id, agent_id)
    if payload.name is not None:
        agent.name = payload.name.strip()
    if payload.description is not None:
        agent.description = payload.description
    if payload.language is not None:
        agent.language = payload.language
    if payload.is_active is not None:
        agent.is_active = payload.is_active
    if payload.configuration is not None:
        data = payload.configuration.model_dump()
        if agent.configuration is None:
            db.add(AgentConfiguration(agent_id=agent.id, **data))
        else:
            for key, value in data.items():
                setattr(agent.configuration, key, value)
    await record_audit_event(
        db,
        action="agent.update",
        resource_type="agent",
        organization_id=ctx.organization.id,
        user_id=ctx.user_id,
        resource_id=agent.id,
    )
    await db.commit()
    return AgentResponse.model_validate(await _get_org_agent(db, ctx.organization.id, agent_id))


@router.post("/{agent_id}/duplicate", response_model=AgentResponse, status_code=201)
async def duplicate_agent(
    agent_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> AgentResponse:
    """Clone an existing voice agent and its full configuration."""
    source = await _get_org_agent(db, ctx.organization.id, agent_id)
    clone = Agent(
        organization_id=ctx.organization.id,
        created_by_user_id=ctx.user_id,
        name=f"{source.name} (Copy)",
        description=source.description,
        language=source.language,
        is_active=False,
    )
    db.add(clone)
    await db.flush()
    cfg_fields = {}
    if source.configuration is not None:
        cfg_fields = {
            c.name: getattr(source.configuration, c.name)
            for c in AgentConfiguration.__table__.columns
            if c.name not in {"id", "agent_id", "created_at", "updated_at"}
        }
    db.add(AgentConfiguration(agent_id=clone.id, **cfg_fields))
    await db.commit()
    return AgentResponse.model_validate(await _get_org_agent(db, ctx.organization.id, clone.id))


@router.post("/{agent_id}/toggle", response_model=AgentResponse)
async def toggle_agent(
    agent_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> AgentResponse:
    """Activate or deactivate an agent."""
    agent = await _get_org_agent(db, ctx.organization.id, agent_id)
    agent.is_active = not agent.is_active
    await db.commit()
    return AgentResponse.model_validate(agent)


@router.delete("/{agent_id}")
async def delete_agent(
    agent_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Delete a voice agent."""
    agent = await _get_org_agent(db, ctx.organization.id, agent_id)
    await db.delete(agent)
    await record_audit_event(
        db,
        action="agent.delete",
        resource_type="agent",
        organization_id=ctx.organization.id,
        user_id=ctx.user_id,
        resource_id=agent_id,
    )
    await db.commit()
    return {"message": "Agent deleted."}


@router.get("/{agent_id}/usage")
async def agent_usage(
    agent_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    """Return real DB conversation count, total duration, and average latency for an agent."""
    await _get_org_agent(db, ctx.organization.id, agent_id)
    row = (
        await db.execute(
            select(
                func.count(Conversation.id),
                func.coalesce(func.sum(Conversation.duration_seconds), 0.0),
                func.avg(Conversation.avg_total_latency_ms),
            ).where(
                Conversation.organization_id == ctx.organization.id,
                Conversation.agent_id == agent_id,
            )
        )
    ).one()
    return {
        "agent_id": agent_id,
        "total_conversations": int(row[0] or 0),
        "total_duration_seconds": round(float(row[1] or 0.0), 2),
        "avg_latency_ms": round(float(row[2]), 2) if row[2] is not None else None,
    }
