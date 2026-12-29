"""Reusable DRY utility helpers for slugs, pagination, validation, and SSRF protection."""

import ipaddress
import re
import socket
from urllib.parse import urlparse

from app.core.config import get_settings
from app.core.constants import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE


def slugify(value: str) -> str:
    """Convert arbitrary text into a URL-safe lowercase slug."""
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    return cleaned or "org"


def normalize_pagination(page: int = 1, page_size: int = DEFAULT_PAGE_SIZE) -> tuple[int, int, int]:
    """Return clamped (page, page_size, offset)."""
    safe_page = max(1, page)
    safe_size = max(1, min(page_size, MAX_PAGE_SIZE))
    return safe_page, safe_size, (safe_page - 1) * safe_size


def paginate_envelope(
    items: list[object], total: int, page: int, page_size: int
) -> dict[str, object]:
    """Build standard paginated response dictionary."""
    total_pages = (total + page_size - 1) // page_size if page_size else 1
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


def _is_disallowed_ip(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return True
    return bool(
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_outbound_url(url: str, *, allow_domains: list[str] | None = None) -> str:
    """Validate an outbound HTTP(S) URL against scheme, allowlist, and SSRF risks."""
    settings = get_settings()
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Only http and https URLs are permitted.")
    hostname = (parsed.hostname or "").lower()
    if not hostname:
        raise ValueError("URL must include a valid hostname.")

    effective_allow = (
        allow_domains if allow_domains is not None else settings.security.allowed_tool_domains
    )
    if effective_allow and not any(
        hostname == allowed or hostname.endswith(f".{allowed}") for allowed in effective_allow
    ):
        raise ValueError(f"Domain '{hostname}' is not in the configured allowlist.")

    if not settings.security.allow_private_network_tools:
        if hostname in {"localhost", "metadata.google.internal"}:
            raise ValueError("Access to internal hostnames is forbidden.")
        try:
            infos = socket.getaddrinfo(
                hostname, parsed.port or (443 if parsed.scheme == "https" else 80)
            )
        except socket.gaierror as exc:
            raise ValueError(f"Could not resolve hostname '{hostname}'.") from exc
        for info in infos:
            if _is_disallowed_ip(str(info[4][0])):
                raise ValueError(f"Target IP for '{hostname}' is blocked by SSRF policy.")
    return url
