"""Application constants shared across Mithra Voice AI backend."""

from enum import StrEnum


class UserRole(StrEnum):
    """Supported SaaS roles."""

    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    CLIENT = "client"
    USER = "user"


class ConversationStatus(StrEnum):
    """Lifecycle status for a voice or chat conversation."""

    ACTIVE = "active"
    COMPLETED = "completed"
    INTERRUPTED = "interrupted"
    FAILED = "failed"


class DocumentStatus(StrEnum):
    """Lifecycle status for knowledge-base document ingestion."""

    PENDING = "pending"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


class ToolType(StrEnum):
    """Supported agent tool types."""

    KNOWLEDGE_SEARCH = "knowledge_search"
    WEB_SEARCH = "web_search"
    DOCUMENT_SEARCH = "document_search"
    REST_API = "rest_api"
    RESTRICTED_DB_QUERY = "restricted_db_query"
    CUSTOM_FUNCTION = "custom_function"


class PaymentProviderName(StrEnum):
    """Supported optional payment gateways."""

    RAZORPAY = "razorpay"
    STRIPE = "stripe"


class LLMProviderName(StrEnum):
    """Supported LLM providers."""

    OLLAMA = "ollama"
    OPENAI = "openai"
    GEMINI = "gemini"
    GROQ = "groq"
    OPENAI_COMPATIBLE = "openai_compatible"


class STTProviderName(StrEnum):
    """Supported STT providers."""

    FASTER_WHISPER = "faster_whisper"
    WHISPER_CPP = "whisper_cpp"
    OPENAI = "openai"
    DEEPGRAM = "deepgram"


class TTSProviderName(StrEnum):
    """Supported TTS providers."""

    PIPER = "piper"
    ELEVENLABS = "elevenlabs"
    OPENAI = "openai"


class SearchProviderName(StrEnum):
    """Supported web search providers."""

    SEARXNG = "searxng"
    DISABLED = "disabled"


class EmbeddingProviderName(StrEnum):
    """Supported embedding providers."""

    LOCAL = "local"
    OPENAI = "openai"


PAID_LLM_PROVIDERS: frozenset[str] = frozenset(
    {LLMProviderName.OPENAI, LLMProviderName.GEMINI, LLMProviderName.GROQ}
)
PAID_STT_PROVIDERS: frozenset[str] = frozenset({STTProviderName.OPENAI, STTProviderName.DEEPGRAM})
PAID_TTS_PROVIDERS: frozenset[str] = frozenset({TTSProviderName.ELEVENLABS, TTSProviderName.OPENAI})
PAID_EMBEDDING_PROVIDERS: frozenset[str] = frozenset({EmbeddingProviderName.OPENAI})

ALLOWED_DOCUMENT_EXTENSIONS: frozenset[str] = frozenset(
    {".pdf", ".docx", ".txt", ".csv", ".xlsx", ".json", ".md", ".html"}
)

ACCESS_COOKIE_NAME = "mithra_access_token"
REFRESH_COOKIE_NAME = "mithra_refresh_token"
API_KEY_PREFIX = "mth_"
API_KEY_DISPLAY_LEN = 12
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100
DEFAULT_FREE_MAX_AGENTS = 25
DEFAULT_FREE_MAX_MONTHLY_MINUTES = 10_000
DEFAULT_CHUNK_SIZE = 800
DEFAULT_CHUNK_OVERLAP = 120
