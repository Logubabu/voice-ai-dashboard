"""ORM model registry ensuring Alembic and Base.metadata discover every table."""

from app.models.agent import Agent, AgentConfiguration, Tool, ToolExecutionLog
from app.models.conversation import Conversation, ConversationMessage
from app.models.identity import (
    Organization,
    OrganizationMember,
    Permission,
    Role,
    User,
    UserInvitation,
    UserSession,
)
from app.models.knowledge import Document, DocumentChunk, KnowledgeBase
from app.models.platform import (
    ApiKey,
    AuditLog,
    Integration,
    Payment,
    ProviderConfiguration,
    Subscription,
    UsageRecord,
)

__all__ = [
    "Agent",
    "AgentConfiguration",
    "ApiKey",
    "AuditLog",
    "Conversation",
    "ConversationMessage",
    "Document",
    "DocumentChunk",
    "Integration",
    "KnowledgeBase",
    "Organization",
    "OrganizationMember",
    "Payment",
    "Permission",
    "ProviderConfiguration",
    "Role",
    "Subscription",
    "Tool",
    "ToolExecutionLog",
    "UsageRecord",
    "User",
    "UserInvitation",
    "UserSession",
]
