"""Real-time Voice AI session lifecycle, WebSocket streaming, barge-in, and WebRTC signaling."""

import base64
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import AuthContext, get_auth_context
from app.core.constants import ACCESS_COOKIE_NAME, ConversationStatus
from app.core.errors import NotFoundError
from app.core.security import decode_token
from app.database.session import get_db, get_session_factory
from app.models.agent import Agent, AgentConfiguration
from app.models.conversation import Conversation, ConversationMessage
from app.schemas.platform import ConversationCreateRequest, ConversationResponse
from app.voice.pipeline import VoicePipelineRunner, voice_sessions

router = APIRouter(prefix="/voice", tags=["voice"])


@router.post("/sessions", response_model=ConversationResponse, status_code=201)
async def create_voice_session(
    payload: ConversationCreateRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> ConversationResponse:
    """Create a real conversation session bound to a tenant-scoped agent."""
    agent = (
        await db.execute(
            select(Agent)
            .options(selectinload(Agent.configuration))
            .where(Agent.id == payload.agent_id, Agent.organization_id == ctx.organization.id)
        )
    ).scalar_one_or_none()
    if agent is None:
        raise NotFoundError("Agent")

    cfg = agent.configuration
    convo = Conversation(
        organization_id=ctx.organization.id,
        user_id=ctx.user_id,
        agent_id=agent.id,
        status=ConversationStatus.ACTIVE,
        channel=payload.channel,
        recording_consent=payload.recording_consent,
        llm_provider=cfg.llm_provider if cfg else None,
        stt_provider=cfg.stt_provider if cfg else None,
        tts_provider=cfg.tts_provider if cfg else None,
    )
    db.add(convo)
    await db.flush()
    if cfg and cfg.welcome_message:
        db.add(
            ConversationMessage(
                conversation_id=convo.id,
                role="assistant",
                content=cfg.welcome_message,
            )
        )
    await db.commit()
    return ConversationResponse.model_validate(convo)


@router.post("/sessions/{session_id}/end", response_model=ConversationResponse)
async def end_voice_session(
    session_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> ConversationResponse:
    """Terminate a voice session cleanly and persist real elapsed duration."""
    convo = (
        await db.execute(
            select(Conversation).where(
                Conversation.id == session_id,
                Conversation.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if convo is None:
        raise NotFoundError("Conversation session")

    voice_sessions.interrupt(session_id)
    voice_sessions.remove(session_id)
    now = datetime.now(UTC)
    started = (
        convo.started_at.replace(tzinfo=UTC)
        if convo.started_at.tzinfo is None
        else convo.started_at
    )
    convo.ended_at = now
    convo.duration_seconds = round(max(0.0, (now - started).total_seconds()), 2)
    if convo.status == ConversationStatus.ACTIVE:
        convo.status = ConversationStatus.COMPLETED
    await db.commit()
    return ConversationResponse.model_validate(convo)


@router.post("/sessions/{session_id}/interrupt")
async def interrupt_voice_session(
    session_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    """Signal immediate barge-in interruption for an active session."""
    convo = (
        await db.execute(
            select(Conversation.id).where(
                Conversation.id == session_id,
                Conversation.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if convo is None:
        raise NotFoundError("Conversation session")
    return {"interrupted": voice_sessions.interrupt(session_id)}


@router.websocket("/ws/{session_id}")
async def voice_websocket(websocket: WebSocket, session_id: str) -> None:
    """Authenticated bidirectional WebSocket endpoint for real-time text/audio turns & barge-in."""
    token = websocket.query_params.get("token") or websocket.cookies.get(ACCESS_COOKIE_NAME)
    if not token:
        await websocket.close(code=4401, reason="Authentication required.")
        return
    try:
        payload = decode_token(token, expected_type="access")
        org_id = str(payload.get("org_id", ""))
    except Exception:
        await websocket.close(code=4401, reason="Invalid token.")
        return

    await websocket.accept()
    cancel_event = voice_sessions.register(session_id)

    async with get_session_factory()() as db:
        convo = (
            await db.execute(
                select(Conversation).where(
                    Conversation.id == session_id, Conversation.organization_id == org_id
                )
            )
        ).scalar_one_or_none()
        if convo is None or not convo.agent_id:
            await websocket.send_json({"type": "error", "message": "Session not found."})
            await websocket.close(code=4404)
            voice_sessions.remove(session_id)
            return

        agent = (
            await db.execute(
                select(Agent)
                .options(selectinload(Agent.configuration))
                .where(Agent.id == convo.agent_id, Agent.organization_id == org_id)
            )
        ).scalar_one_or_none()
        if agent is None:
            await websocket.send_json({"type": "error", "message": "Agent not found."})
            await websocket.close(code=4404)
            voice_sessions.remove(session_id)
            return

        config = agent.configuration or AgentConfiguration(agent_id=agent.id)
        runner = VoicePipelineRunner(db, agent, config, convo)
        await websocket.send_json(
            {
                "type": "connected",
                "session_id": session_id,
                "agent_name": agent.name,
                "welcome_message": config.welcome_message,
                "providers": {
                    "llm": config.llm_provider,
                    "stt": config.stt_provider,
                    "tts": config.tts_provider,
                },
            }
        )

        async def emit(event: dict[str, object]) -> None:
            await websocket.send_json(event)

        try:
            while True:
                data = await websocket.receive_json()
                msg_type = str(data.get("type", ""))
                if msg_type == "interrupt":
                    voice_sessions.interrupt(session_id)
                    await emit({"type": "interrupted", "message": "Active response interrupted."})
                elif msg_type == "ping":
                    await emit({"type": "pong"})
                elif msg_type == "user_text":
                    cancel_event = voice_sessions.reset_interrupt(session_id)
                    await runner.process_turn(
                        user_text=str(data.get("text", "")),
                        emit=emit,
                        cancel_event=cancel_event,
                    )
                elif msg_type == "user_audio":
                    raw_b64 = str(data.get("data_base64", ""))
                    if raw_b64:
                        cancel_event = voice_sessions.reset_interrupt(session_id)
                        await runner.process_turn(
                            audio_bytes=base64.b64decode(raw_b64),
                            emit=emit,
                            cancel_event=cancel_event,
                        )
                elif msg_type == "end":
                    break
        except WebSocketDisconnect:
            pass
        finally:
            voice_sessions.interrupt(session_id)
            voice_sessions.remove(session_id)
            now = datetime.now(UTC)
            started = (
                convo.started_at.replace(tzinfo=UTC)
                if convo.started_at.tzinfo is None
                else convo.started_at
            )
            convo.ended_at = now
            convo.duration_seconds = round(max(0.0, (now - started).total_seconds()), 2)
            if convo.status == ConversationStatus.ACTIVE:
                convo.status = ConversationStatus.COMPLETED
            await db.commit()
