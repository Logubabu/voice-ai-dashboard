"""STT providers: faster-whisper (default OSS), whisper.cpp, optional OpenAI/Deepgram."""

import importlib.util
import tempfile
from pathlib import Path

import httpx

from app.core.config import get_settings
from app.core.constants import STTProviderName
from app.core.provider_config import ProviderConfigurationError
from app.providers.base import ProviderHealth, STTProvider


class FasterWhisperSTTProvider(STTProvider):
    """Local open-source faster-whisper STT adapter."""

    name = STTProviderName.FASTER_WHISPER
    is_paid = False

    def __init__(self, model_size: str) -> None:
        self.model_size = model_size
        self._model: object | None = None

    def _load_model(self) -> object:
        if self._model is None:
            from faster_whisper import WhisperModel  # type: ignore[import-not-found]

            self._model = WhisperModel(self.model_size, device="cpu", compute_type="int8")
        return self._model

    async def transcribe(self, audio_bytes: bytes, *, language: str = "en") -> str:
        if importlib.util.find_spec("faster_whisper") is None:
            raise ProviderConfigurationError(
                "faster-whisper is not installed. Install optional voice dependencies."
            )
        model = self._load_model()
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=True) as tmp:
            tmp.write(audio_bytes)
            tmp.flush()
            segments, _info = model.transcribe(  # type: ignore[attr-defined]
                tmp.name, language=language.split("-")[0]
            )
            return " ".join(seg.text.strip() for seg in segments).strip()

    async def health_check(self) -> ProviderHealth:
        installed = importlib.util.find_spec("faster_whisper") is not None
        return ProviderHealth(
            name=self.name,
            category="stt",
            enabled=True,
            healthy=installed,
            is_paid=False,
            message=(
                f"faster-whisper ready (model={self.model_size})."
                if installed
                else "faster-whisper package not installed in lightweight core runtime."
            ),
            details={"model": self.model_size},
        )


class WhisperCppSTTProvider(STTProvider):
    """Self-hosted whisper.cpp HTTP server STT adapter."""

    name = STTProviderName.WHISPER_CPP
    is_paid = False

    def __init__(self, server_url: str) -> None:
        self.server_url = server_url.rstrip("/")

    async def transcribe(self, audio_bytes: bytes, *, language: str = "en") -> str:
        if not self.server_url:
            raise ProviderConfigurationError("WHISPER_CPP_URL is not configured.")
        files = {"file": ("audio.wav", audio_bytes, "audio/wav")}
        data = {"language": language.split("-")[0]}
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(f"{self.server_url}/inference", files=files, data=data)
            resp.raise_for_status()
            return str(resp.json().get("text", "")).strip()

    async def health_check(self) -> ProviderHealth:
        if not self.server_url:
            return ProviderHealth(
                name=self.name,
                category="stt",
                enabled=False,
                healthy=False,
                is_paid=False,
                message="WHISPER_CPP_URL not set.",
            )
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                resp = await client.get(self.server_url)
                ok = resp.status_code < 500
            return ProviderHealth(
                name=self.name,
                category="stt",
                enabled=True,
                healthy=ok,
                is_paid=False,
                message="whisper.cpp reachable." if ok else "whisper.cpp returned error.",
            )
        except Exception as exc:
            return ProviderHealth(
                name=self.name,
                category="stt",
                enabled=True,
                healthy=False,
                is_paid=False,
                message=f"whisper.cpp unreachable: {type(exc).__name__}",
            )


class OptionalExternalSTTProvider(STTProvider):
    """Optional paid STT provider adapter (strictly gated by enabled flag)."""

    is_paid = True

    def __init__(self, name: str, enabled: bool, api_key: str) -> None:
        self.name = name
        self.enabled = enabled
        self.api_key = api_key

    async def transcribe(self, audio_bytes: bytes, *, language: str = "en") -> str:
        if not self.enabled:
            raise ProviderConfigurationError(f"STT provider '{self.name}' is disabled.")
        if not self.api_key:
            raise ProviderConfigurationError(f"STT provider '{self.name}' requires an API key.")
        if self.name == STTProviderName.OPENAI:
            headers = {"Authorization": f"Bearer {self.api_key}"}
            files = {"file": ("audio.wav", audio_bytes, "audio/wav")}
            data = {"model": "whisper-1", "language": language.split("-")[0]}
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    "https://api.openai.com/v1/audio/transcriptions",
                    headers=headers,
                    files=files,
                    data=data,
                )
                resp.raise_for_status()
                return str(resp.json().get("text", "")).strip()
        if self.name == STTProviderName.DEEPGRAM:
            headers = {"Authorization": f"Token {self.api_key}", "Content-Type": "audio/wav"}
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    "https://api.deepgram.com/v1/listen",
                    headers=headers,
                    params={"model": "nova-2", "language": language.split("-")[0]},
                    content=audio_bytes,
                )
                resp.raise_for_status()
                channels = resp.json().get("results", {}).get("channels", [{}])
                return str(channels[0].get("alternatives", [{}])[0].get("transcript", "")).strip()
        raise ProviderConfigurationError(f"Unsupported STT provider: {self.name}")

    async def health_check(self) -> ProviderHealth:
        return ProviderHealth(
            name=self.name,
            category="stt",
            enabled=self.enabled,
            healthy=bool(self.enabled and self.api_key),
            is_paid=True,
            message=(
                "Configured and ready."
                if (self.enabled and self.api_key)
                else ("Disabled by configuration." if not self.enabled else "API key missing.")
            ),
            details={"binary_check": Path(".").name},
        )


def build_stt_provider(name: str | None = None) -> STTProvider:
    """Resolve an STT provider strictly enforcing disabled flags."""
    cfg = get_settings().providers
    target = (name or cfg.stt_provider).lower()
    if target == STTProviderName.FASTER_WHISPER:
        return FasterWhisperSTTProvider(cfg.faster_whisper_model)
    if target == STTProviderName.WHISPER_CPP:
        return WhisperCppSTTProvider(cfg.whisper_cpp_url)
    if target == STTProviderName.OPENAI:
        return OptionalExternalSTTProvider(
            STTProviderName.OPENAI, cfg.openai_enabled, cfg.openai_api_key
        )
    if target == STTProviderName.DEEPGRAM:
        return OptionalExternalSTTProvider(
            STTProviderName.DEEPGRAM, cfg.deepgram_enabled, cfg.deepgram_api_key
        )
    raise ProviderConfigurationError(f"Unsupported STT provider: {target}")
