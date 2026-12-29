"""TTS providers: Piper (default OSS), optional ElevenLabs and OpenAI."""

import asyncio
import shutil
from pathlib import Path

import httpx

from app.core.config import get_settings
from app.core.constants import TTSProviderName
from app.core.provider_config import ProviderConfigurationError
from app.providers.base import ProviderHealth, TTSProvider


class PiperTTSProvider(TTSProvider):
    """Local open-source Piper neural TTS adapter."""

    name = TTSProviderName.PIPER
    is_paid = False

    def __init__(self, binary_path: str, model_path: str) -> None:
        self.binary_path = binary_path
        self.model_path = model_path

    async def synthesize(
        self, text: str, *, voice_id: str = "default", speed: float = 1.0
    ) -> bytes:
        exe = shutil.which(self.binary_path)
        if not exe:
            raise ProviderConfigurationError(
                f"Piper binary '{self.binary_path}' not found on PATH."
            )
        model = voice_id if (voice_id != "default" and Path(voice_id).exists()) else self.model_path
        if not model or not Path(model).exists():
            raise ProviderConfigurationError(
                "PIPER_MODEL_PATH must point to a valid Piper .onnx voice model."
            )
        length_scale = max(0.5, min(2.0, 1.0 / max(speed, 0.5)))
        proc = await asyncio.create_subprocess_exec(
            exe,
            "--model",
            model,
            "--length_scale",
            f"{length_scale:.2f}",
            "--output_file",
            "-",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(
            proc.communicate(text.encode("utf-8")), timeout=20.0
        )
        if proc.returncode != 0:
            raise RuntimeError(f"Piper TTS failed: {stderr.decode('utf-8', errors='ignore')[:200]}")
        return stdout

    async def health_check(self) -> ProviderHealth:
        exe = shutil.which(self.binary_path)
        model_ok = bool(self.model_path and Path(self.model_path).exists())
        healthy = bool(exe and model_ok)
        if not exe:
            msg = f"Piper binary '{self.binary_path}' not installed."
        elif not model_ok:
            msg = "Piper binary found, PIPER_MODEL_PATH not configured."
        else:
            msg = "Piper TTS ready."
        return ProviderHealth(
            name=self.name,
            category="tts",
            enabled=True,
            healthy=healthy,
            is_paid=False,
            message=msg,
        )


class OptionalExternalTTSProvider(TTSProvider):
    """Optional paid TTS provider adapter (disabled by default)."""

    is_paid = True

    def __init__(self, name: str, enabled: bool, api_key: str) -> None:
        self.name = name
        self.enabled = enabled
        self.api_key = api_key

    async def synthesize(
        self, text: str, *, voice_id: str = "default", speed: float = 1.0
    ) -> bytes:
        if not self.enabled:
            raise ProviderConfigurationError(f"TTS provider '{self.name}' is disabled.")
        if not self.api_key:
            raise ProviderConfigurationError(f"TTS provider '{self.name}' requires an API key.")
        if self.name == TTSProviderName.ELEVENLABS:
            target_voice = voice_id if voice_id != "default" else "21m00Tcm4TlvDq8ikWAM"
            url = f"https://api.elevenlabs.io/v1/text-to-speech/{target_voice}"
            headers = {"xi-api-key": self.api_key, "Content-Type": "application/json"}
            payload = {
                "text": text,
                "model_id": "eleven_turbo_v2_5",
                "voice_settings": {"speed": speed},
            }
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                return resp.content
        if self.name == TTSProviderName.OPENAI:
            target_voice = voice_id if voice_id != "default" else "alloy"
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
            openai_payload: dict[str, object] = {
                "model": "tts-1",
                "input": text,
                "voice": target_voice,
                "speed": speed,
            }
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    "https://api.openai.com/v1/audio/speech", headers=headers, json=openai_payload
                )
                resp.raise_for_status()
                return resp.content
        raise ProviderConfigurationError(f"Unsupported TTS provider: {self.name}")

    async def health_check(self) -> ProviderHealth:
        return ProviderHealth(
            name=self.name,
            category="tts",
            enabled=self.enabled,
            healthy=bool(self.enabled and self.api_key),
            is_paid=True,
            message=(
                "Configured and ready."
                if (self.enabled and self.api_key)
                else ("Disabled by configuration." if not self.enabled else "API key missing.")
            ),
        )


def build_tts_provider(name: str | None = None) -> TTSProvider:
    """Resolve a TTS provider strictly enforcing disabled flags."""
    cfg = get_settings().providers
    target = (name or cfg.tts_provider).lower()
    if target == TTSProviderName.PIPER:
        return PiperTTSProvider(cfg.piper_binary_path, cfg.piper_model_path)
    if target == TTSProviderName.ELEVENLABS:
        return OptionalExternalTTSProvider(
            TTSProviderName.ELEVENLABS, cfg.elevenlabs_enabled, cfg.elevenlabs_api_key
        )
    if target == TTSProviderName.OPENAI:
        return OptionalExternalTTSProvider(
            TTSProviderName.OPENAI, cfg.openai_enabled, cfg.openai_api_key
        )
    raise ProviderConfigurationError(f"Unsupported TTS provider: {target}")
