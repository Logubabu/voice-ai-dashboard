"""Voice Agent, AgentConfiguration, Tool, and ToolExecutionLog models."""

from typing import Any

from sqlalchemy import JSON, Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import (
    LLMProviderName,
    STTProviderName,
    ToolType,
    TTSProviderName,
)
from app.database.base import Base, IdMixin, TimestampMixin


class Agent(Base, IdMixin, TimestampMixin):
    """Tenant-scoped Voice AI Agent."""

    __tablename__ = "agents"

    organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    created_by_user_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    language: Mapped[str] = mapped_column(String(20), default="en-US", nullable=False)

    configuration: Mapped["AgentConfiguration"] = relationship(
        back_populates="agent", uselist=False, cascade="all, delete-orphan"
    )


class AgentConfiguration(Base, IdMixin, TimestampMixin):
    """Independent runtime configuration for each voice agent."""

    __tablename__ = "agent_configurations"

    agent_id: Mapped[str] = mapped_column(
        ForeignKey("agents.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )
    system_prompt: Mapped[str] = mapped_column(
        Text, default="You are a helpful voice assistant.", nullable=False
    )
    welcome_message: Mapped[str] = mapped_column(
        Text, default="Hello! How can I help you today?", nullable=False
    )
    conversation_rules: Mapped[str] = mapped_column(Text, default="", nullable=False)

    # Provider settings (OSS defaults)
    llm_provider: Mapped[str] = mapped_column(
        String(50), default=LLMProviderName.OLLAMA, nullable=False
    )
    llm_model: Mapped[str] = mapped_column(String(120), default="llama3.2:3b", nullable=False)
    stt_provider: Mapped[str] = mapped_column(
        String(50), default=STTProviderName.FASTER_WHISPER, nullable=False
    )
    tts_provider: Mapped[str] = mapped_column(
        String(50), default=TTSProviderName.PIPER, nullable=False
    )
    voice_id: Mapped[str] = mapped_column(String(120), default="default", nullable=False)
    speech_speed: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)

    # Generation & voice controls
    temperature: Mapped[float] = mapped_column(Float, default=0.3, nullable=False)
    max_tokens: Mapped[int] = mapped_column(Integer, default=512, nullable=False)
    max_response_duration_seconds: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    interruption_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    silence_timeout_seconds: Mapped[float] = mapped_column(Float, default=1.2, nullable=False)
    enable_web_search: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    enable_recording: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    knowledge_base_ids: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    enabled_tool_ids: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    pronunciation_rules: Mapped[list[dict[str, str]]] = mapped_column(
        JSON, default=list, nullable=False
    )
    response_settings: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    agent: Mapped[Agent] = relationship(back_populates="configuration")


class Tool(Base, IdMixin, TimestampMixin):
    """Configurable agent tool with strict permissions and validation schema."""

    __tablename__ = "tools"

    organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    tool_type: Mapped[str] = mapped_column(String(40), default=ToolType.REST_API, nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    requires_permission: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    timeout_seconds: Mapped[float] = mapped_column(Float, default=10.0, nullable=False)
    input_schema: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    config: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    encrypted_secret: Mapped[str | None] = mapped_column(Text, nullable=True)


class ToolExecutionLog(Base, IdMixin, TimestampMixin):
    """Immutable audit log of every tool execution attempt."""

    __tablename__ = "tool_execution_logs"

    organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    agent_id: Mapped[str | None] = mapped_column(
        ForeignKey("agents.id", ondelete="SET NULL"), index=True, nullable=True
    )
    conversation_id: Mapped[str | None] = mapped_column(String(36), index=True, nullable=True)
    tool_id: Mapped[str | None] = mapped_column(
        ForeignKey("tools.id", ondelete="SET NULL"), nullable=True
    )
    tool_name: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    duration_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    input_payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    output_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
