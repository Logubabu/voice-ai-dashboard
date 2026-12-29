"""Centralized security configuration using Pydantic Settings."""

import secrets

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class SecuritySettings(BaseSettings):
    """JWT, password, encryption, cookie, CORS, and SSRF controls."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    jwt_secret_key: str = Field(default_factory=lambda: secrets.token_urlsafe(48))
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    encryption_key: str = Field(default_factory=lambda: secrets.token_urlsafe(32))
    cookie_secure: bool = False
    cookie_samesite: str = "lax"
    rate_limit_requests_per_minute: int = 120
    tool_http_allowed_domains: str = ""
    tool_execution_timeout_seconds: float = 10.0
    allow_private_network_tools: bool = False

    @property
    def allowed_tool_domains(self) -> list[str]:
        """Return normalized domain allowlist for outbound REST API tools."""
        return [d.strip().lower() for d in self.tool_http_allowed_domains.split(",") if d.strip()]
