"""FastAPI application factory for Mithra Voice AI — UNIQ MIND TECH."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import (
    agents,
    analytics,
    api_keys,
    auth,
    billing,
    conversations,
    health,
    integrations,
    knowledge_bases,
    organizations,
    tools,
    users,
    voice,
)
from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.database.session import dispose_db, init_db
from app.middleware.security import RateLimitMiddleware, SecurityHeadersMiddleware


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    """Validate provider configuration, initialize DB schema in dev/sqlite, clean up on exit."""
    settings = get_settings()
    configure_logging(settings.log_level)
    settings.providers.validate_startup()
    if settings.database_url.startswith("sqlite"):
        await init_db()
    yield
    await dispose_db()


def create_app() -> FastAPI:
    """Create and configure the Mithra Voice AI FastAPI application."""
    settings = get_settings()
    app = FastAPI(
        title=f"{settings.app_name} API",
        description=f"Open-source-first Voice AI SaaS Platform by {settings.company_name}",
        version=settings.app_version,
        docs_url=f"{settings.api_v1_prefix}/docs",
        redoc_url=f"{settings.api_v1_prefix}/redoc",
        openapi_url=f"{settings.api_v1_prefix}/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RateLimitMiddleware)
    register_exception_handlers(app)

    # Root health & Prometheus metrics
    app.include_router(health.router)

    # Versioned REST & WebSocket API
    v1 = APIRouter(prefix=settings.api_v1_prefix)
    v1.include_router(health.router)
    v1.include_router(auth.router)
    v1.include_router(users.router)
    v1.include_router(organizations.router)
    v1.include_router(agents.router)
    v1.include_router(tools.router)
    v1.include_router(knowledge_bases.router)
    v1.include_router(voice.router)
    v1.include_router(conversations.router)
    v1.include_router(analytics.router)
    v1.include_router(api_keys.router)
    v1.include_router(integrations.router)
    v1.include_router(billing.router)
    app.include_router(v1)

    return app


app = create_app()
