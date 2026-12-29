"""Security headers, request correlation ID, and lightweight sliding-window rate limiter."""

import time
import uuid
from collections import defaultdict, deque

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import JSONResponse

from app.core.config import get_settings

_WINDOW_SECONDS = 60.0
_hits: dict[str, deque[float]] = defaultdict(deque)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach request ID and baseline HTTP security headers."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "microphone=(self), camera=()"
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """In-memory per-client rate limiter (Redis-ready for multi-node scaling)."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        path = request.url.path
        if path in {"/health", "/metrics"} or path.startswith("/docs"):
            return await call_next(request)
        limit = get_settings().security.rate_limit_requests_per_minute
        client_key = request.headers.get("X-API-Key", "")[:16] or (
            request.client.host if request.client else "unknown"
        )
        now = time.monotonic()
        bucket = _hits[client_key]
        while bucket and now - bucket[0] > _WINDOW_SECONDS:
            bucket.popleft()
        if len(bucket) >= limit:
            return JSONResponse(
                status_code=429,
                content={
                    "error": {
                        "code": "RATE_LIMITED",
                        "message": "Too many requests. Please slow down.",
                    }
                },
            )
        bucket.append(now)
        return await call_next(request)
