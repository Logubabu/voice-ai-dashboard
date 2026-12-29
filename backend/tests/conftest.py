"""Shared Pytest fixtures using an isolated async SQLite database."""

import os
from collections.abc import AsyncGenerator
from pathlib import Path

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient


@pytest_asyncio.fixture()
async def client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> AsyncGenerator[AsyncClient, None]:
    db_file = tmp_path / "test_mithra.db"
    storage_dir = tmp_path / "storage"
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_file.as_posix()}")
    monkeypatch.setenv("LOCAL_STORAGE_PATH", str(storage_dir))
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-key-at-least-32-bytes-long")
    monkeypatch.setenv("ENCRYPTION_KEY", "test-encryption-key-at-least-32-bytes-long")
    monkeypatch.setenv("PAYMENT_ENABLED", "false")
    monkeypatch.setenv("OPENAI_ENABLED", "false")
    monkeypatch.setenv("GEMINI_ENABLED", "false")
    monkeypatch.setenv("GROQ_ENABLED", "false")
    monkeypatch.setenv("ELEVENLABS_ENABLED", "false")
    monkeypatch.setenv("DEEPGRAM_ENABLED", "false")
    monkeypatch.setenv("RATE_LIMIT_REQUESTS_PER_MINUTE", "500")

    from app.core.config import get_settings
    from app.database.session import dispose_db, init_db
    from app.main import create_app

    get_settings.cache_clear()
    await dispose_db()
    await init_db()
    app = create_app()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac

    await dispose_db()
    get_settings.cache_clear()
    _ = os.environ
