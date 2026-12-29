"""Centralized AI & payment provider configuration with strict paid-provider gating."""

from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.constants import (
    EmbeddingProviderName,
    LLMProviderName,
    PaymentProviderName,
    SearchProviderName,
    STTProviderName,
    TTSProviderName,
)


class ProviderConfigurationError(ValueError):
    """Raised when provider configuration is invalid or missing required credentials."""


class ProviderSettings(BaseSettings):
    """Open-source defaults with all paid providers disabled by default."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Active default selections (100% open-source)
    llm_provider: str = LLMProviderName.OLLAMA
    stt_provider: str = STTProviderName.FASTER_WHISPER
    tts_provider: str = TTSProviderName.PIPER
    search_provider: str = SearchProviderName.SEARXNG
    embedding_provider: str = EmbeddingProviderName.LOCAL

    # Local OSS services
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2:3b"
    faster_whisper_model: str = "base"
    whisper_cpp_url: str = ""
    piper_binary_path: str = "piper"
    piper_model_path: str = ""
    searxng_base_url: str = "http://localhost:8080"
    local_embedding_model: str = "all-MiniLM-L6-v2"

    # Optional paid providers (strictly disabled by default)
    openai_enabled: bool = False
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_base_url: str = "https://api.openai.com/v1"

    gemini_enabled: bool = False
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"

    groq_enabled: bool = False
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"

    elevenlabs_enabled: bool = False
    elevenlabs_api_key: str = ""

    deepgram_enabled: bool = False
    deepgram_api_key: str = ""

    openai_compatible_enabled: bool = False
    openai_compatible_base_url: str = ""
    openai_compatible_api_key: str = ""
    openai_compatible_model: str = ""

    # Optional payment gateway (disabled by default = free mode)
    payment_enabled: bool = False
    payment_provider: str = PaymentProviderName.RAZORPAY
    razorpay_key_id: str = ""
    razorpay_key_secret: str = ""
    razorpay_webhook_secret: str = ""
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""

    def validate_startup(self) -> list[str]:
        """Validate enabled providers and return non-fatal warnings."""
        warnings: list[str] = []
        self._validate_paid_flag("openai", self.openai_enabled, self.openai_api_key)
        self._validate_paid_flag("gemini", self.gemini_enabled, self.gemini_api_key)
        self._validate_paid_flag("groq", self.groq_enabled, self.groq_api_key)
        self._validate_paid_flag("elevenlabs", self.elevenlabs_enabled, self.elevenlabs_api_key)
        self._validate_paid_flag("deepgram", self.deepgram_enabled, self.deepgram_api_key)

        if self.openai_compatible_enabled and (
            not self.openai_compatible_base_url or not self.openai_compatible_model
        ):
            raise ProviderConfigurationError(
                "OPENAI_COMPATIBLE_ENABLED=true requires OPENAI_COMPATIBLE_BASE_URL "
                "and OPENAI_COMPATIBLE_MODEL."
            )

        self._check_selected_provider_enabled()

        if self.payment_enabled:
            self._validate_payment_config()
        return warnings

    @staticmethod
    def _validate_paid_flag(name: str, enabled: bool, api_key: str) -> None:
        if enabled and not api_key.strip():
            raise ProviderConfigurationError(
                f"{name.upper()}_ENABLED=true requires {name.upper()}_API_KEY to be set."
            )

    def _check_selected_provider_enabled(self) -> None:
        flag_map: dict[str, tuple[bool, str]] = {
            LLMProviderName.OPENAI: (self.openai_enabled, "OPENAI_ENABLED"),
            LLMProviderName.GEMINI: (self.gemini_enabled, "GEMINI_ENABLED"),
            LLMProviderName.GROQ: (self.groq_enabled, "GROQ_ENABLED"),
            LLMProviderName.OPENAI_COMPATIBLE: (
                self.openai_compatible_enabled,
                "OPENAI_COMPATIBLE_ENABLED",
            ),
            STTProviderName.DEEPGRAM: (self.deepgram_enabled, "DEEPGRAM_ENABLED"),
            TTSProviderName.ELEVENLABS: (self.elevenlabs_enabled, "ELEVENLABS_ENABLED"),
        }
        for label, value in [
            ("LLM_PROVIDER", self.llm_provider),
            ("STT_PROVIDER", self.stt_provider),
            ("TTS_PROVIDER", self.tts_provider),
            ("EMBEDDING_PROVIDER", self.embedding_provider),
        ]:
            if value in flag_map and not flag_map[value][0]:
                raise ProviderConfigurationError(
                    f"{label}={value} requires {flag_map[value][1]}=true."
                )

    def _validate_payment_config(self) -> None:
        if self.payment_provider == PaymentProviderName.RAZORPAY:
            if not self.razorpay_key_id or not self.razorpay_key_secret:
                raise ProviderConfigurationError(
                    "PAYMENT_ENABLED=true with razorpay requires "
                    "RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET."
                )
        elif self.payment_provider == PaymentProviderName.STRIPE:
            if not self.stripe_secret_key:
                raise ProviderConfigurationError(
                    "PAYMENT_ENABLED=true with stripe requires STRIPE_SECRET_KEY."
                )
        else:
            raise ProviderConfigurationError(
                f"Unsupported PAYMENT_PROVIDER: {self.payment_provider}."
            )
