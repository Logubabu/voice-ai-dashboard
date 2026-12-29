"""Health, public branding/feature config, provider readiness, and Prometheus metrics."""

from fastapi import APIRouter, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from app.core.config import get_settings
from app.database.session import check_db_health
from app.providers.registry import collect_provider_health
from app.voice.pipeline import is_pipecat_installed, voice_sessions

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check() -> dict[str, object]:
    """Real liveness & DB readiness probe (never fakes healthy status)."""
    settings = get_settings()
    db_ok = await check_db_health()
    return {
        "status": "ok" if db_ok else "degraded",
        "service": settings.app_name,
        "company": settings.company_name,
        "version": settings.app_version,
        "database": "connected" if db_ok else "disconnected",
        "pipecat_installed": is_pipecat_installed(),
        "active_voice_sessions": voice_sessions.active_count,
    }


@router.get("/config/public")
async def public_config() -> dict[str, object]:
    """Safe public metadata for frontend bootstrapping (zero secrets)."""
    settings = get_settings()
    cfg = settings.providers
    return {
        "app_name": settings.app_name,
        "company_name": settings.company_name,
        "version": settings.app_version,
        "payment_enabled": cfg.payment_enabled,
        "payment_provider": cfg.payment_provider if cfg.payment_enabled else None,
        "defaults": {
            "llm_provider": cfg.llm_provider,
            "stt_provider": cfg.stt_provider,
            "tts_provider": cfg.tts_provider,
            "search_provider": cfg.search_provider,
            "embedding_provider": cfg.embedding_provider,
        },
        "enabled_optional_providers": {
            "openai": cfg.openai_enabled,
            "gemini": cfg.gemini_enabled,
            "groq": cfg.groq_enabled,
            "elevenlabs": cfg.elevenlabs_enabled,
            "deepgram": cfg.deepgram_enabled,
            "openai_compatible": cfg.openai_compatible_enabled,
        },
    }


@router.get("/health/providers")
async def providers_health() -> dict[str, object]:
    """Live health checks for all local and optional providers."""
    return {"providers": await collect_provider_health()}


@router.get("/metrics")
async def prometheus_metrics() -> Response:
    """Prometheus scrape endpoint."""
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
