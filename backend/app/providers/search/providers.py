"""Search providers: SearXNG (default OSS) and disabled fallback."""

import httpx

from app.core.config import get_settings
from app.core.constants import SearchProviderName
from app.providers.base import ProviderHealth, SearchProvider


class SearXNGSearchProvider(SearchProvider):
    """Self-hosted SearXNG metasearch adapter."""

    name = SearchProviderName.SEARXNG
    is_paid = False

    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")

    async def search(self, query: str, *, max_results: int = 5) -> list[dict[str, str]]:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                f"{self.base_url}/search",
                params={"q": query, "format": "json"},
            )
            resp.raise_for_status()
            results = resp.json().get("results", [])
        return [
            {
                "title": str(item.get("title", "")),
                "url": str(item.get("url", "")),
                "snippet": str(item.get("content", "")),
            }
            for item in results[:max_results]
        ]

    async def health_check(self) -> ProviderHealth:
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                resp = await client.get(f"{self.base_url}/healthz")
                ok = resp.status_code < 500
            return ProviderHealth(
                name=self.name,
                category="search",
                enabled=True,
                healthy=ok,
                is_paid=False,
                message="SearXNG reachable." if ok else "SearXNG error.",
            )
        except Exception as exc:
            return ProviderHealth(
                name=self.name,
                category="search",
                enabled=True,
                healthy=False,
                is_paid=False,
                message=f"SearXNG unreachable: {type(exc).__name__}",
            )


class DisabledSearchProvider(SearchProvider):
    """Safe no-op search provider when web search is disabled."""

    name = SearchProviderName.DISABLED
    is_paid = False

    async def search(self, query: str, *, max_results: int = 5) -> list[dict[str, str]]:
        _ = (query, max_results)
        return []

    async def health_check(self) -> ProviderHealth:
        return ProviderHealth(
            name=self.name,
            category="search",
            enabled=False,
            healthy=True,
            is_paid=False,
            message="Search disabled by configuration.",
        )


def build_search_provider(name: str | None = None) -> SearchProvider:
    """Resolve the configured search provider."""
    cfg = get_settings().providers
    target = (name or cfg.search_provider).lower()
    if target == SearchProviderName.SEARXNG:
        return SearXNGSearchProvider(cfg.searxng_base_url)
    return DisabledSearchProvider()
