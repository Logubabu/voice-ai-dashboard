"""Embedding providers: local sentence-transformers with deterministic lexical hash fallback."""

import hashlib
import importlib.util
import math
import re
from typing import Any

import httpx

from app.core.config import get_settings
from app.core.constants import EmbeddingProviderName
from app.core.provider_config import ProviderConfigurationError
from app.providers.base import EmbeddingProvider, ProviderHealth

_WORD_RE = re.compile(r"[a-zA-Z0-9]+")
_FALLBACK_DIM = 128


def deterministic_local_embedding(text: str, dim: int = _FALLBACK_DIM) -> list[float]:
    """Produce a deterministic L2-normalized bag-of-tokens hash vector (no random noise)."""
    vec = [0.0] * dim
    tokens = _WORD_RE.findall(text.lower())
    if not tokens:
        return vec
    for token in tokens:
        digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(digest[:4], "little") % dim
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[idx] += sign
    norm = math.sqrt(sum(v * v for v in vec))
    return [round(v / norm, 6) for v in vec] if norm > 0 else vec


class LocalEmbeddingProvider(EmbeddingProvider):
    """Uses sentence-transformers locally when installed, else deterministic hash embeddings."""

    name = EmbeddingProviderName.LOCAL
    is_paid = False

    def __init__(self, model_name: str) -> None:
        self.model_name = model_name
        self._model: object | None = None
        self._has_st = importlib.util.find_spec("sentence_transformers") is not None

    async def embed(self, texts: list[str]) -> list[list[float]]:
        if self._has_st:
            if self._model is None:
                from sentence_transformers import SentenceTransformer  # type: ignore[import-not-found]

                self._model = SentenceTransformer(self.model_name)
            st_model: Any = self._model
            encoded = st_model.encode(texts, normalize_embeddings=True)
            return [[float(x) for x in row] for row in encoded]
        return [deterministic_local_embedding(t) for t in texts]

    async def health_check(self) -> ProviderHealth:
        msg = (
            f"sentence-transformers ready ({self.model_name})."
            if self._has_st
            else (
                "Using deterministic local hash embeddings "
                "(install sentence-transformers for neural vectors)."
            )
        )
        return ProviderHealth(
            name=self.name,
            category="embedding",
            enabled=True,
            healthy=True,
            is_paid=False,
            message=msg,
        )


class OpenAIEmbeddingProvider(EmbeddingProvider):
    """Optional paid OpenAI embeddings adapter (disabled by default)."""

    name = EmbeddingProviderName.OPENAI
    is_paid = True

    def __init__(self, enabled: bool, api_key: str) -> None:
        self.enabled = enabled
        self.api_key = api_key

    async def embed(self, texts: list[str]) -> list[list[float]]:
        if not self.enabled or not self.api_key:
            raise ProviderConfigurationError(
                "OpenAI embeddings require OPENAI_ENABLED=true and key."
            )
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        payload = {"model": "text-embedding-3-small", "input": texts}
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                "https://api.openai.com/v1/embeddings", headers=headers, json=payload
            )
            resp.raise_for_status()
            return [list(item["embedding"]) for item in resp.json()["data"]]

    async def health_check(self) -> ProviderHealth:
        return ProviderHealth(
            name=self.name,
            category="embedding",
            enabled=self.enabled,
            healthy=bool(self.enabled and self.api_key),
            is_paid=True,
            message=(
                "Configured and ready."
                if (self.enabled and self.api_key)
                else "Disabled by configuration."
            ),
        )


def build_embedding_provider(name: str | None = None) -> EmbeddingProvider:
    """Resolve the configured embedding provider."""
    cfg = get_settings().providers
    target = (name or cfg.embedding_provider).lower()
    if target == EmbeddingProviderName.OPENAI:
        return OpenAIEmbeddingProvider(cfg.openai_enabled, cfg.openai_api_key)
    return LocalEmbeddingProvider(cfg.local_embedding_model)
