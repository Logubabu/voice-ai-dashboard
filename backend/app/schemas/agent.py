"""Pydantic schemas for agents, configurations, tools, and execution logs."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class AgentConfigInput(BaseModel):
    system_prompt: str = "You are a helpful voice assistant."
    welcome_message: str = "Hello! How can I help you today?"
    conversation_rules: str = ""
    llm_provider: str = "ollama"
    llm_model: str = "llama3.2:3b"
    stt_provider: str = "faster_whisper"
    tts_provider: str = "piper"
    voice_id: str = "default"
    speech_speed: float = Field(default=1.0, ge=0.5, le=2.0)
    temperature: float = Field(default=0.3, ge=0.0, le=2.0)
    max_tokens: int = Field(default=512, ge=32, le=8192)
    max_response_duration_seconds: int = Field(default=60, ge=5, le=600)
    interruption_enabled: bool = True
    silence_timeout_seconds: float = Field(default=1.2, ge=0.3, le=10.0)
    enable_web_search: bool = False
    enable_recording: bool = False
    knowledge_base_ids: list[str] = Field(default_factory=list)
    enabled_tool_ids: list[str] = Field(default_factory=list)
    pronunciation_rules: list[dict[str, str]] = Field(default_factory=list)
    response_settings: dict[str, Any] = Field(default_factory=dict)


class AgentConfigResponse(AgentConfigInput):
    model_config = ConfigDict(from_attributes=True)

    id: str
    agent_id: str


class AgentCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    description: str = ""
    language: str = "en-US"
    is_active: bool = True
    configuration: AgentConfigInput = Field(default_factory=AgentConfigInput)


class AgentUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = None
    language: str | None = None
    is_active: bool | None = None
    configuration: AgentConfigInput | None = None


class AgentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    name: str
    description: str
    language: str
    is_active: bool
    configuration: AgentConfigResponse | None = None
    created_at: datetime
    updated_at: datetime


class ToolCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100, pattern=r"^[a-zA-Z0-9_\-]+$")
    description: str = ""
    tool_type: str = "rest_api"
    is_enabled: bool = True
    requires_permission: bool = True
    timeout_seconds: float = Field(default=10.0, ge=1.0, le=30.0)
    input_schema: dict[str, Any] = Field(default_factory=dict)
    config: dict[str, Any] = Field(default_factory=dict)
    secret: str | None = None


class ToolUpdateRequest(BaseModel):
    name: str | None = Field(
        default=None, min_length=2, max_length=100, pattern=r"^[a-zA-Z0-9_\-]+$"
    )
    description: str | None = None
    tool_type: str | None = None
    is_enabled: bool | None = None
    requires_permission: bool | None = None
    timeout_seconds: float | None = Field(default=None, ge=1.0, le=30.0)
    input_schema: dict[str, Any] | None = None
    config: dict[str, Any] | None = None
    secret: str | None = None


class ToolResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    name: str
    description: str
    tool_type: str
    is_enabled: bool
    requires_permission: bool
    timeout_seconds: float
    input_schema: dict[str, Any]
    config: dict[str, Any]
    created_at: datetime


class ToolTestRequest(BaseModel):
    arguments: dict[str, Any] = Field(default_factory=dict)
    agent_id: str | None = None


class ToolExecutionLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    agent_id: str | None = None
    conversation_id: str | None = None
    tool_name: str
    status: str
    duration_ms: float | None = None
    output_summary: str | None = None
    error_message: str | None = None
    created_at: datetime
