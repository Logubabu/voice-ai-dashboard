"""Agent tool management, test execution, and audit log endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.tool_engine import ToolEngine
from app.api.deps import AuthContext, get_auth_context
from app.core.errors import NotFoundError
from app.core.security import encrypt_secret
from app.database.session import get_db
from app.models.agent import Tool, ToolExecutionLog
from app.schemas.agent import (
    ToolCreateRequest,
    ToolExecutionLogResponse,
    ToolResponse,
    ToolTestRequest,
    ToolUpdateRequest,
)

router = APIRouter(prefix="/tools", tags=["tools"])


@router.get("/", response_model=list[ToolResponse])
async def list_tools(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[ToolResponse]:
    rows = (
        (
            await db.execute(
                select(Tool)
                .where(Tool.organization_id == ctx.organization.id)
                .order_by(Tool.created_at.desc())
            )
        )
        .scalars()
        .all()
    )
    return [ToolResponse.model_validate(r) for r in rows]


@router.post("/", response_model=ToolResponse, status_code=201)
async def create_tool(
    payload: ToolCreateRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> ToolResponse:
    tool = Tool(
        organization_id=ctx.organization.id,
        name=payload.name,
        description=payload.description,
        tool_type=payload.tool_type,
        is_enabled=payload.is_enabled,
        requires_permission=payload.requires_permission,
        timeout_seconds=payload.timeout_seconds,
        input_schema=payload.input_schema,
        config=payload.config,
        encrypted_secret=encrypt_secret(payload.secret) if payload.secret else None,
    )
    db.add(tool)
    await db.commit()
    return ToolResponse.model_validate(tool)


@router.get("/logs", response_model=list[ToolExecutionLogResponse])
async def list_tool_logs(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[ToolExecutionLogResponse]:
    rows = (
        (
            await db.execute(
                select(ToolExecutionLog)
                .where(ToolExecutionLog.organization_id == ctx.organization.id)
                .order_by(ToolExecutionLog.created_at.desc())
                .limit(100)
            )
        )
        .scalars()
        .all()
    )
    return [ToolExecutionLogResponse.model_validate(r) for r in rows]


@router.get("/{tool_id}", response_model=ToolResponse)
async def get_tool(
    tool_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> ToolResponse:
    tool = (
        await db.execute(
            select(Tool).where(Tool.id == tool_id, Tool.organization_id == ctx.organization.id)
        )
    ).scalar_one_or_none()
    if tool is None:
        raise NotFoundError("Tool")
    return ToolResponse.model_validate(tool)


@router.patch("/{tool_id}", response_model=ToolResponse)
async def update_tool(
    tool_id: str,
    payload: ToolUpdateRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> ToolResponse:
    tool = (
        await db.execute(
            select(Tool).where(Tool.id == tool_id, Tool.organization_id == ctx.organization.id)
        )
    ).scalar_one_or_none()
    if tool is None:
        raise NotFoundError("Tool")
    for field in (
        "name",
        "description",
        "tool_type",
        "is_enabled",
        "requires_permission",
        "timeout_seconds",
        "input_schema",
        "config",
    ):
        val = getattr(payload, field)
        if val is not None:
            setattr(tool, field, val)
    if payload.secret is not None:
        tool.encrypted_secret = encrypt_secret(payload.secret) if payload.secret else None
    await db.commit()
    return ToolResponse.model_validate(tool)


@router.delete("/{tool_id}")
async def delete_tool(
    tool_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    tool = (
        await db.execute(
            select(Tool).where(Tool.id == tool_id, Tool.organization_id == ctx.organization.id)
        )
    ).scalar_one_or_none()
    if tool is None:
        raise NotFoundError("Tool")
    await db.delete(tool)
    await db.commit()
    return {"message": "Tool deleted."}


@router.post("/{tool_id}/test")
async def test_tool(
    tool_id: str,
    payload: ToolTestRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    """Execute a tool safely with timeout, SSRF guard, and audit logging."""
    tool = (
        await db.execute(
            select(Tool).where(Tool.id == tool_id, Tool.organization_id == ctx.organization.id)
        )
    ).scalar_one_or_none()
    if tool is None:
        raise NotFoundError("Tool")
    engine = ToolEngine(db, ctx.organization.id)
    return await engine.execute(tool, payload.arguments, agent_id=payload.agent_id)
