"""Conversation and ConversationMessage models."""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import ConversationStatus
from app.database.base import Base, IdMixin, TimestampMixin, utc_now


class Conversation(Base, IdMixin, TimestampMixin):
    """Persisted voice or playground conversation session."""

    __tablename__ = "conversations"

    organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True
    )
    agent_id: Mapped[str | None] = mapped_column(
        ForeignKey("agents.id", ondelete="SET NULL"), index=True, nullable=True
    )
    status: Mapped[str] = mapped_column(
        String(30), default=ConversationStatus.ACTIVE, index=True, nullable=False
    )
    channel: Mapped[str] = mapped_column(String(30), default="playground", nullable=False)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, index=True, nullable=False
    )
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Provider & real telemetry (null when not measured — never fabricated)
    llm_provider: Mapped[str | None] = mapped_column(String(50), nullable=True)
    stt_provider: Mapped[str | None] = mapped_column(String(50), nullable=True)
    tts_provider: Mapped[str | None] = mapped_column(String(50), nullable=True)
    avg_stt_latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    avg_llm_ttft_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    avg_tts_ttfb_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    avg_total_latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    tokens_used: Mapped[int | None] = mapped_column(Integer, nullable=True)

    recording_consent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    recording_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    messages: Mapped[list["ConversationMessage"]] = relationship(
        back_populates="conversation", cascade="all, delete-orphan"
    )


class ConversationMessage(Base, IdMixin, TimestampMixin):
    """Individual utterance or tool event within a conversation."""

    __tablename__ = "conversation_messages"

    conversation_id: Mapped[str] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_interrupted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    stt_latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    llm_ttft_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    tts_ttfb_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    citations: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    tool_calls: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)

    conversation: Mapped[Conversation] = relationship(back_populates="messages")
