"""Pydantic schemas for knowledge bases, documents, conversations, API keys, and billing."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class KnowledgeBaseCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    description: str = ""
    visibility: str = "organization"
    agent_id: str | None = None


class KnowledgeBaseUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = None
    visibility: str | None = None
    agent_id: str | None = None


class KnowledgeBaseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    agent_id: str | None = None
    name: str
    description: str
    visibility: str
    document_count: int = 0
    created_at: datetime


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    knowledge_base_id: str
    filename: str
    file_type: str
    file_size_bytes: int
    status: str
    chunk_count: int
    error_message: str | None = None
    created_at: datetime


class SearchKnowledgeRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=20)


class SearchCitation(BaseModel):
    chunk_id: str
    document_id: str
    filename: str
    score: float
    content: str


class ConversationCreateRequest(BaseModel):
    agent_id: str
    channel: str = "playground"
    recording_consent: bool = False


class ConversationMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    role: str
    content: str
    is_interrupted: bool
    stt_latency_ms: float | None = None
    llm_ttft_ms: float | None = None
    tts_ttfb_ms: float | None = None
    total_latency_ms: float | None = None
    citations: list[dict[str, Any]]
    tool_calls: list[dict[str, Any]]
    created_at: datetime


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    agent_id: str | None = None
    user_id: str | None = None
    status: str
    channel: str
    started_at: datetime
    ended_at: datetime | None = None
    duration_seconds: float | None = None
    llm_provider: str | None = None
    stt_provider: str | None = None
    tts_provider: str | None = None
    avg_stt_latency_ms: float | None = None
    avg_llm_ttft_ms: float | None = None
    avg_tts_ttfb_ms: float | None = None
    avg_total_latency_ms: float | None = None
    tokens_used: int | None = None
    recording_consent: bool
    error_message: str | None = None


class ConversationDetailResponse(ConversationResponse):
    messages: list[ConversationMessageResponse] = Field(default_factory=list)


class ApiKeyCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    scopes: list[str] = Field(default_factory=lambda: ["agents:read", "conversations:read"])
    rate_limit_per_minute: int = Field(default=60, ge=1, le=600)
    expires_in_days: int | None = Field(default=None, ge=1, le=365)


class ApiKeyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    key_prefix: str
    scopes: list[str]
    rate_limit_per_minute: int
    usage_count: int
    last_used_at: datetime | None = None
    expires_at: datetime | None = None
    revoked_at: datetime | None = None
    created_at: datetime


class ApiKeyCreatedResponse(ApiKeyResponse):
    api_key: str


class IntegrationCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    connector_type: str = Field(min_length=2, max_length=60)
    is_enabled: bool = True
    config: dict[str, Any] = Field(default_factory=dict)
    credentials: dict[str, Any] | None = None


class IntegrationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    connector_type: str
    is_enabled: bool
    config: dict[str, Any]
    has_credentials: bool = False
    created_at: datetime


class CheckoutRequest(BaseModel):
    plan_code: str
    idempotency_key: str = Field(min_length=8, max_length=120)


class PaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    provider: str
    external_payment_id: str
    external_order_id: str | None = None
    amount_minor: int
    currency: str
    status: str
    description: str
    invoice_url: str | None = None
    created_at: datetime


class SubscriptionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    plan_code: str
    status: str
    payment_provider: str | None = None
    monthly_minute_limit: int
    max_agents: int
    current_period_end: datetime | None = None
    cancel_at_period_end: bool
