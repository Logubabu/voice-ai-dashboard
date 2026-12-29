"""Structured JSON logging with secret redaction."""

import json
import logging
import sys
from datetime import UTC, datetime
from typing import Any

REDACTED_KEYS: frozenset[str] = frozenset(
    {"password", "token", "secret", "api_key", "authorization", "cookie", "key_secret"}
)


class JsonLogFormatter(logging.Formatter):
    """Formats log records as single-line JSON for container log collectors."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        request_id = getattr(record, "request_id", None)
        if request_id:
            payload["request_id"] = request_id
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def redact_dict(data: dict[str, Any]) -> dict[str, Any]:
    """Return a shallow-redacted copy of dictionaries destined for logs or audits."""
    sanitized: dict[str, Any] = {}
    for key, value in data.items():
        lowered = key.lower()
        if any(marker in lowered for marker in REDACTED_KEYS):
            sanitized[key] = "***REDACTED***"
        elif isinstance(value, dict):
            sanitized[key] = redact_dict(value)
        else:
            sanitized[key] = value
    return sanitized


def configure_logging(level: str = "INFO") -> None:
    """Configure root Python logger once with JSON output."""
    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonLogFormatter())
    root.handlers = [handler]
