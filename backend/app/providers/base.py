"""Abstract interfaces for all Mithra Voice AI providers."""

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class ProviderHealth:
    """Health check result for an AI, search, embedding, or payment provider."""

    name: str
    category: str
    enabled: bool
    healthy: bool
    is_paid: bool
    message: str
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class LLMResult:
    """Non-streaming LLM completion output with real timing metadata."""

    text: str
    provider: str
    model: str
    tokens_used: int | None = None
    first_token_ms: float | None = None


class LLMProvider(ABC):
    """Common interface for LLM backends."""

    name: str
    is_paid: bool = False

    @abstractmethod
    async def generate(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.3,
        max_tokens: int = 512,
    ) -> LLMResult:
        """Generate a complete response."""

    @abstractmethod
    def stream(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.3,
        max_tokens: int = 512,
    ) -> AsyncIterator[str]:
        """Yield response text chunks as they arrive."""

    @abstractmethod
    async def health_check(self) -> ProviderHealth:
        """Check connectivity and configuration health."""


class STTProvider(ABC):
    """Common interface for Speech-to-Text backends."""

    name: str
    is_paid: bool = False

    @abstractmethod
    async def transcribe(self, audio_bytes: bytes, *, language: str = "en") -> str:
        """Transcribe PCM/WAV audio bytes into text."""

    @abstractmethod
    async def health_check(self) -> ProviderHealth:
        """Check local model/binary or remote API readiness."""


class TTSProvider(ABC):
    """Common interface for Text-to-Speech backends."""

    name: str
    is_paid: bool = False

    @abstractmethod
    async def synthesize(
        self, text: str, *, voice_id: str = "default", speed: float = 1.0
    ) -> bytes:
        """Synthesize text to audio bytes (WAV/PCM)."""

    @abstractmethod
    async def health_check(self) -> ProviderHealth:
        """Check local model/binary or remote API readiness."""


class SearchProvider(ABC):
    """Common interface for web search backends."""

    name: str
    is_paid: bool = False

    @abstractmethod
    async def search(self, query: str, *, max_results: int = 5) -> list[dict[str, str]]:
        """Execute search query and return title/url/snippet items."""

    @abstractmethod
    async def health_check(self) -> ProviderHealth:
        """Check search service reachability."""


class EmbeddingProvider(ABC):
    """Common interface for vector embedding backends."""

    name: str
    is_paid: bool = False

    @abstractmethod
    async def embed(self, texts: list[str]) -> list[list[float]]:
        """Return normalized float embedding vectors for each input text."""

    @abstractmethod
    async def health_check(self) -> ProviderHealth:
        """Check embedding model availability."""
