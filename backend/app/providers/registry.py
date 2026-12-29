"""Centralized provider registry and health check aggregator."""

import asyncio

from app.core.constants import (
    LLMProviderName,
    SearchProviderName,
    STTProviderName,
    TTSProviderName,
)
from app.providers.base import ProviderHealth
from app.providers.embeddings.providers import build_embedding_provider
from app.providers.llm.providers import build_llm_provider
from app.providers.search.providers import build_search_provider
from app.providers.stt.providers import build_stt_provider
from app.providers.tts.providers import build_tts_provider


async def collect_provider_health() -> list[dict[str, object]]:
    """Run non-blocking health checks across all configured providers."""
    checks = [
        build_llm_provider(LLMProviderName.OLLAMA).health_check(),
        build_llm_provider(LLMProviderName.OPENAI).health_check(),
        build_llm_provider(LLMProviderName.GEMINI).health_check(),
        build_llm_provider(LLMProviderName.GROQ).health_check(),
        build_stt_provider(STTProviderName.FASTER_WHISPER).health_check(),
        build_stt_provider(STTProviderName.WHISPER_CPP).health_check(),
        build_stt_provider(STTProviderName.DEEPGRAM).health_check(),
        build_tts_provider(TTSProviderName.PIPER).health_check(),
        build_tts_provider(TTSProviderName.ELEVENLABS).health_check(),
        build_search_provider(SearchProviderName.SEARXNG).health_check(),
        build_embedding_provider().health_check(),
    ]
    results: list[ProviderHealth] = await asyncio.gather(*checks)
    return [
        {
            "name": r.name,
            "category": r.category,
            "enabled": r.enabled,
            "healthy": r.healthy,
            "is_paid": r.is_paid,
            "message": r.message,
            "details": r.details,
        }
        for r in results
    ]
