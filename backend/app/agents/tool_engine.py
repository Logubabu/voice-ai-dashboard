"""Modular AI Agent tool-calling engine with permissions, SSRF guard, and audit logging."""

import asyncio
import re
import time
from collections.abc import Awaitable, Callable
from typing import Any

import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.constants import ToolType
from app.core.security import decrypt_secret
from app.models.agent import Tool, ToolExecutionLog
from app.providers.search.providers import build_search_provider
from app.rag.service import search_knowledge_bases
from app.utils.common import validate_outbound_url

_FORBIDDEN_SQL_RE = re.compile(
    r"\b(insert|update|delete|drop|alter|create|truncate|grant|revoke|exec|pragma|attach)\b",
    re.IGNORECASE,
)

CustomFunc = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]
_CUSTOM_FUNCTIONS: dict[str, CustomFunc] = {}


def register_custom_function(name: str, func: CustomFunc) -> None:
    """Register a safe, allowlisted in-process custom agent tool function."""
    _CUSTOM_FUNCTIONS[name] = func


def _validate_restricted_sql(query: str) -> str:
    stripped = query.strip().rstrip(";")
    if not stripped.lower().startswith("select "):
        raise ValueError("Only read-only SELECT queries are allowed.")
    if ";" in stripped or "--" in stripped or "/*" in stripped:
        raise ValueError("Multi-statement queries and SQL comments are forbidden.")
    if _FORBIDDEN_SQL_RE.search(stripped):
        raise ValueError("Query contains forbidden SQL keywords.")
    if " limit " not in stripped.lower():
        stripped = f"{stripped} LIMIT 25"
    return stripped


class ToolEngine:
    """Executes tenant-scoped agent tools with validation, timeouts, and immutable audit logs."""

    def __init__(self, session: AsyncSession, organization_id: str) -> None:
        self.session = session
        self.organization_id = organization_id

    async def execute(
        self,
        tool: Tool,
        arguments: dict[str, Any],
        *,
        agent_id: str | None = None,
        conversation_id: str | None = None,
        allowed_tool_ids: list[str] | None = None,
        knowledge_base_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        """Validate permissions, execute a tool within timeout, and log the audit record."""
        if tool.organization_id != self.organization_id:
            raise PermissionError("Tool does not belong to this organization.")
        if not tool.is_enabled:
            raise PermissionError(f"Tool '{tool.name}' is disabled.")
        if (
            tool.requires_permission
            and allowed_tool_ids is not None
            and tool.id not in allowed_tool_ids
        ):
            raise PermissionError(f"Agent does not have permission to call '{tool.name}'.")

        timeout = min(tool.timeout_seconds, get_settings().security.tool_execution_timeout_seconds)
        start = time.perf_counter()
        status = "success"
        result: dict[str, Any] = {}
        error_msg: str | None = None

        try:
            coro = self._dispatch(tool, arguments, knowledge_base_ids or [])
            result = await asyncio.wait_for(coro, timeout=timeout)
        except TimeoutError:
            status = "timeout"
            error_msg = f"Tool execution timed out after {timeout:.1f}s."
            result = {"error": error_msg}
        except Exception as exc:
            status = "error"
            error_msg = str(exc)[:500]
            result = {"error": error_msg}

        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        summary = str(result)[:1000]
        log = ToolExecutionLog(
            organization_id=self.organization_id,
            agent_id=agent_id,
            conversation_id=conversation_id,
            tool_id=tool.id,
            tool_name=tool.name,
            status=status,
            duration_ms=elapsed_ms,
            input_payload=arguments,
            output_summary=summary,
            error_message=error_msg,
        )
        self.session.add(log)
        await self.session.commit()
        return {"status": status, "duration_ms": elapsed_ms, "result": result, "error": error_msg}

    async def _dispatch(
        self, tool: Tool, args: dict[str, Any], kb_ids: list[str]
    ) -> dict[str, Any]:
        ttype = tool.tool_type
        if ttype in {ToolType.KNOWLEDGE_SEARCH, ToolType.DOCUMENT_SEARCH}:
            query = str(args.get("query", "")).strip()
            target_kbs = tool.config.get("knowledge_base_ids") or kb_ids
            citations = await search_knowledge_bases(
                self.session,
                organization_id=self.organization_id,
                knowledge_base_ids=list(target_kbs),
                query=query,
                top_k=int(args.get("top_k", 5)),
            )
            return {"citations": citations}

        if ttype == ToolType.WEB_SEARCH:
            query = str(args.get("query", "")).strip()
            provider = build_search_provider()
            results = await provider.search(query, max_results=int(args.get("max_results", 5)))
            return {"results": results, "provider": provider.name}

        if ttype == ToolType.REST_API:
            return await self._execute_rest_api(tool, args)

        if ttype == ToolType.RESTRICTED_DB_QUERY:
            sql = str(tool.config.get("query_template") or args.get("query", ""))
            safe_sql = _validate_restricted_sql(sql)
            res = await self.session.execute(text(safe_sql))
            rows = [dict(row._mapping) for row in res.fetchmany(25)]
            return {"rows": rows, "row_count": len(rows)}

        if ttype == ToolType.CUSTOM_FUNCTION:
            fn_name = str(tool.config.get("function_name", tool.name))
            func = _CUSTOM_FUNCTIONS.get(fn_name)
            if func is None:
                raise ValueError(f"Custom function '{fn_name}' is not registered.")
            return await func(args)

        raise ValueError(f"Unsupported tool type: {ttype}")

    async def _execute_rest_api(self, tool: Tool, args: dict[str, Any]) -> dict[str, Any]:
        url = str(tool.config.get("url", "")).strip()
        method = str(tool.config.get("method", "GET")).upper()
        if method not in {"GET", "POST", "PUT", "PATCH"}:
            raise ValueError(f"Unsupported HTTP method: {method}")
        allow_domains = tool.config.get("allowed_domains")
        safe_url = validate_outbound_url(
            url, allow_domains=list(allow_domains) if isinstance(allow_domains, list) else None
        )
        headers: dict[str, str] = dict(tool.config.get("headers", {}))
        if tool.encrypted_secret:
            secret_value = decrypt_secret(tool.encrypted_secret)
            header_name = str(tool.config.get("auth_header", "Authorization"))
            headers[header_name] = secret_value
        async with httpx.AsyncClient(
            timeout=tool.timeout_seconds, follow_redirects=False
        ) as client:
            if method == "GET":
                resp = await client.request(method, safe_url, headers=headers, params=args)
            else:
                resp = await client.request(method, safe_url, headers=headers, json=args)
            content_type = resp.headers.get("content-type", "")
            body: Any = resp.json() if "json" in content_type else resp.text[:4000]
            return {"status_code": resp.status_code, "body": body}
