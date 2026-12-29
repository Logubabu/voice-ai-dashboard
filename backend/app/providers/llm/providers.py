"""LLM providers: Ollama (default OSS), OpenAI, Gemini, Groq, OpenAI-compatible."""

import json
import time
from collections.abc import AsyncIterator
from typing import Any

import httpx

from app.core.config import get_settings
from app.core.constants import LLMProviderName
from app.core.provider_config import ProviderConfigurationError
from app.providers.base import LLMProvider, LLMResult, ProviderHealth


class OllamaLLMProvider(LLMProvider):
    """Local open-source Ollama chat provider."""

    name = LLMProviderName.OLLAMA
    is_paid = False

    def __init__(self, base_url: str, default_model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.default_model = default_model

    async def generate(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.3,
        max_tokens: int = 512,
    ) -> LLMResult:
        target_model = model or self.default_model
        start = time.perf_counter()
        payload = {
            "model": target_model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(f"{self.base_url}/api/chat", json=payload)
            resp.raise_for_status()
            data = resp.json()
        elapsed_ms = (time.perf_counter() - start) * 1000
        text = str(data.get("message", {}).get("content", ""))
        tokens = data.get("eval_count")
        return LLMResult(
            text=text,
            provider=self.name,
            model=target_model,
            tokens_used=int(tokens) if isinstance(tokens, int) else None,
            first_token_ms=round(elapsed_ms, 2),
        )

    async def stream(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.3,
        max_tokens: int = 512,
    ) -> AsyncIterator[str]:
        target_model = model or self.default_model
        payload = {
            "model": target_model,
            "messages": messages,
            "stream": True,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        async with (
            httpx.AsyncClient(timeout=90.0) as client,
            client.stream("POST", f"{self.base_url}/api/chat", json=payload) as resp,
        ):
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line:
                    continue
                chunk = json.loads(line)
                content = str(chunk.get("message", {}).get("content", ""))
                if content:
                    yield content

    async def health_check(self) -> ProviderHealth:
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                resp.raise_for_status()
                models = [str(m.get("name", "")) for m in resp.json().get("models", [])]
            return ProviderHealth(
                name=self.name,
                category="llm",
                enabled=True,
                healthy=True,
                is_paid=False,
                message="Ollama reachable.",
                details={"models": models, "default_model": self.default_model},
            )
        except Exception as exc:
            return ProviderHealth(
                name=self.name,
                category="llm",
                enabled=True,
                healthy=False,
                is_paid=False,
                message=f"Ollama unreachable at {self.base_url}: {type(exc).__name__}",
            )


class OpenAICompatibleLLMProvider(LLMProvider):
    """Adapter for OpenAI, Groq, or any OpenAI-compatible endpoint (strictly opt-in)."""

    def __init__(
        self,
        *,
        name: str,
        base_url: str,
        api_key: str,
        default_model: str,
        enabled: bool,
        is_paid: bool = True,
    ) -> None:
        self.name = name
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.default_model = default_model
        self.enabled = enabled
        self.is_paid = is_paid

    def _ensure_ready(self) -> dict[str, str]:
        if not self.enabled:
            raise ProviderConfigurationError(f"LLM provider '{self.name}' is disabled.")
        if self.is_paid and not self.api_key:
            raise ProviderConfigurationError(
                f"LLM provider '{self.name}' requires an API key when enabled."
            )
        headers: dict[str, str] = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    async def generate(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.3,
        max_tokens: int = 512,
    ) -> LLMResult:
        headers = self._ensure_ready()
        target_model = model or self.default_model
        start = time.perf_counter()
        payload: dict[str, Any] = {
            "model": target_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{self.base_url}/chat/completions", headers=headers, json=payload
            )
            resp.raise_for_status()
            data = resp.json()
        elapsed_ms = (time.perf_counter() - start) * 1000
        choice = data.get("choices", [{}])[0]
        text = str(choice.get("message", {}).get("content", ""))
        usage = data.get("usage", {})
        tokens = usage.get("total_tokens")
        return LLMResult(
            text=text,
            provider=self.name,
            model=target_model,
            tokens_used=int(tokens) if isinstance(tokens, int) else None,
            first_token_ms=round(elapsed_ms, 2),
        )

    async def stream(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.3,
        max_tokens: int = 512,
    ) -> AsyncIterator[str]:
        headers = self._ensure_ready()
        target_model = model or self.default_model
        payload: dict[str, Any] = {
            "model": target_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True,
        }
        async with (
            httpx.AsyncClient(timeout=90.0) as client,
            client.stream(
                "POST", f"{self.base_url}/chat/completions", headers=headers, json=payload
            ) as resp,
        ):
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line.startswith("data: "):
                    continue
                raw = line[6:].strip()
                if raw == "[DONE]":
                    break
                chunk = json.loads(raw)
                delta = str(chunk.get("choices", [{}])[0].get("delta", {}).get("content", ""))
                if delta:
                    yield delta

    async def health_check(self) -> ProviderHealth:
        if not self.enabled:
            return ProviderHealth(
                name=self.name,
                category="llm",
                enabled=False,
                healthy=False,
                is_paid=self.is_paid,
                message="Disabled by configuration.",
            )
        if self.is_paid and not self.api_key:
            return ProviderHealth(
                name=self.name,
                category="llm",
                enabled=True,
                healthy=False,
                is_paid=self.is_paid,
                message="Enabled but API key is missing.",
            )
        return ProviderHealth(
            name=self.name,
            category="llm",
            enabled=True,
            healthy=True,
            is_paid=self.is_paid,
            message="Configured and ready.",
            details={"model": self.default_model},
        )


class GeminiLLMProvider(LLMProvider):
    """Optional Google Gemini REST adapter (strictly disabled by default)."""

    name = LLMProviderName.GEMINI
    is_paid = True

    def __init__(self, api_key: str, default_model: str, enabled: bool) -> None:
        self.api_key = api_key
        self.default_model = default_model
        self.enabled = enabled

    def _ensure_ready(self) -> None:
        if not self.enabled:
            raise ProviderConfigurationError("LLM provider 'gemini' is disabled.")
        if not self.api_key:
            raise ProviderConfigurationError("GEMINI_ENABLED=true requires GEMINI_API_KEY.")

    async def generate(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.3,
        max_tokens: int = 512,
    ) -> LLMResult:
        self._ensure_ready()
        target_model = model or self.default_model
        start = time.perf_counter()
        contents = [
            {
                "role": "model" if m.get("role") == "assistant" else "user",
                "parts": [{"text": m.get("content", "")}],
            }
            for m in messages
            if m.get("role") != "system"
        ]
        system_parts = [m.get("content", "") for m in messages if m.get("role") == "system"]
        body: dict[str, Any] = {
            "contents": contents,
            "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
        }
        if system_parts:
            body["systemInstruction"] = {"parts": [{"text": "\n".join(system_parts)}]}
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{target_model}:generateContent"
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, params={"key": self.api_key}, json=body)
            resp.raise_for_status()
            data = resp.json()
        elapsed_ms = (time.perf_counter() - start) * 1000
        parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
        text = "".join(str(p.get("text", "")) for p in parts)
        tokens = data.get("usageMetadata", {}).get("totalTokenCount")
        return LLMResult(
            text=text,
            provider=self.name,
            model=target_model,
            tokens_used=int(tokens) if isinstance(tokens, int) else None,
            first_token_ms=round(elapsed_ms, 2),
        )

    async def stream(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.3,
        max_tokens: int = 512,
    ) -> AsyncIterator[str]:
        result = await self.generate(
            messages, model=model, temperature=temperature, max_tokens=max_tokens
        )
        if result.text:
            yield result.text

    async def health_check(self) -> ProviderHealth:
        if not self.enabled:
            return ProviderHealth(
                name=self.name,
                category="llm",
                enabled=False,
                healthy=False,
                is_paid=True,
                message="Disabled by configuration.",
            )
        return ProviderHealth(
            name=self.name,
            category="llm",
            enabled=True,
            healthy=bool(self.api_key),
            is_paid=True,
            message="Configured and ready." if self.api_key else "API key missing.",
            details={"model": self.default_model},
        )


def build_llm_provider(name: str | None = None) -> LLMProvider:
    """Resolve an LLM provider by name strictly honoring disabled flags."""
    cfg = get_settings().providers
    target = (name or cfg.llm_provider).lower()
    if target == LLMProviderName.OLLAMA:
        return OllamaLLMProvider(cfg.ollama_base_url, cfg.ollama_model)
    if target == LLMProviderName.OPENAI:
        return OpenAICompatibleLLMProvider(
            name=LLMProviderName.OPENAI,
            base_url=cfg.openai_base_url,
            api_key=cfg.openai_api_key,
            default_model=cfg.openai_model,
            enabled=cfg.openai_enabled,
        )
    if target == LLMProviderName.GROQ:
        return OpenAICompatibleLLMProvider(
            name=LLMProviderName.GROQ,
            base_url="https://api.groq.com/openai/v1",
            api_key=cfg.groq_api_key,
            default_model=cfg.groq_model,
            enabled=cfg.groq_enabled,
        )
    if target == LLMProviderName.GEMINI:
        return GeminiLLMProvider(cfg.gemini_api_key, cfg.gemini_model, cfg.gemini_enabled)
    if target == LLMProviderName.OPENAI_COMPATIBLE:
        return OpenAICompatibleLLMProvider(
            name=LLMProviderName.OPENAI_COMPATIBLE,
            base_url=cfg.openai_compatible_base_url,
            api_key=cfg.openai_compatible_api_key,
            default_model=cfg.openai_compatible_model,
            enabled=cfg.openai_compatible_enabled,
            is_paid=False,
        )
    raise ProviderConfigurationError(f"Unsupported LLM provider: {target}")
