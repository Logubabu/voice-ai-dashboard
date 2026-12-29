"""Main centralized application configuration."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.provider_config import ProviderSettings
from app.core.security_config import SecuritySettings


class Settings(BaseSettings):
    """Unified settings loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Mithra Voice AI"
    company_name: str = "UNIQ MIND TECH"
    app_version: str = "2.0.0"
    environment: str = "development"
    debug: bool = False
    log_level: str = "INFO"
    api_v1_prefix: str = "/api/v1"
    cors_origins: str = "http://localhost:5173,http://localhost:3000,http://localhost"

    # Database & optional infra
    database_url: str = "sqlite+aiosqlite:///./storage/mithra_dev.db"
    qdrant_enabled: bool = False
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str = ""
    redis_enabled: bool = False
    redis_url: str = "redis://localhost:6379/0"

    # Storage
    storage_backend: str = "local"
    local_storage_path: str = "./storage"
    max_upload_size_mb: int = 25
    recording_retention_days: int = 30

    # Nested centralized configs
    security: SecuritySettings = Field(default_factory=SecuritySettings)
    providers: ProviderSettings = Field(default_factory=ProviderSettings)

    @property
    def cors_origin_list(self) -> list[str]:
        """Return parsed CORS allowlist."""
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        """Return upload limit in bytes."""
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached singleton Settings instance."""
    return Settings()
