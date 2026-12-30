"""Comprehensive backend integration & security test suite for Mithra Voice AI."""

import hashlib
import hmac
import json
from collections.abc import AsyncIterator
from unittest.mock import patch

import pytest
from app.core.config import get_settings
from app.core.provider_config import ProviderConfigurationError, ProviderSettings
from app.core.security import decrypt_secret, encrypt_secret, hash_password, verify_password
from app.providers.base import ProviderHealth
from app.providers.embeddings.providers import deterministic_local_embedding
from app.providers.llm.providers import LLMProvider, LLMResult
from app.utils.common import validate_outbound_url
from app.voice.metrics import LatencyRecorder
from app.voice.pronunciation import apply_pronunciation_rules
from httpx import AsyncClient


class _FakeStreamLLM(LLMProvider):
    name = "ollama"
    is_paid = False

    async def generate(self, messages, *, model=None, temperature=0.3, max_tokens=512) -> LLMResult:
        return LLMResult(text="Hello from Mithra.", provider="ollama", model="test", tokens_used=5)

    async def stream(
        self, messages, *, model=None, temperature=0.3, max_tokens=512
    ) -> AsyncIterator[str]:
        yield "Hello "
        yield "from Mithra."

    async def health_check(self) -> ProviderHealth:
        return ProviderHealth("ollama", "llm", True, True, False, "ok")


async def _register(client: AsyncClient, email: str, org_name: str) -> dict[str, object]:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Test User",
            "password": "StrongPassword!123",
            "organization_name": org_name,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_health_and_public_config(client: AsyncClient) -> None:
    health = await client.get("/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"
    assert body["company"] == "UNIQ MIND TECH"
    assert body["service"] == "Mithra Voice AI"
    assert "x-content-type-options" in health.headers

    pub = await client.get("/api/v1/config/public")
    assert pub.status_code == 200
    cfg = pub.json()
    assert cfg["payment_enabled"] is False
    assert cfg["defaults"]["llm_provider"] == "ollama"
    assert cfg["defaults"]["stt_provider"] == "faster_whisper"
    assert cfg["defaults"]["tts_provider"] == "piper"
    assert all(v is False for v in cfg["enabled_optional_providers"].values())


@pytest.mark.asyncio
async def test_auth_argon2_refresh_rotation_and_logout(client: AsyncClient) -> None:
    hashed = hash_password("Secret!999")
    assert hashed.startswith("$argon2id$")
    assert verify_password("Secret!999", hashed) is True
    assert verify_password("wrong", hashed) is False

    reg = await _register(client, "alice@example.com", "Alpha Org")
    access = str(reg["access_token"])
    refresh = str(reg["refresh_token"])

    bad = await client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "wrong-password"},
    )
    assert bad.status_code == 401

    rotated = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert rotated.status_code == 200
    new_refresh = str(rotated.json()["refresh_token"])
    assert new_refresh != refresh

    # Reusing old refresh token must fail
    reused = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert reused.status_code == 401

    me = await client.get("/api/v1/auth/me", headers=_auth_header(access))
    assert me.status_code == 200
    assert me.json()["organization"]["name"] == "Alpha Org"

    sessions = await client.get("/api/v1/auth/sessions", headers=_auth_header(access))
    assert sessions.status_code == 200
    assert len(sessions.json()) >= 1


@pytest.mark.asyncio
async def test_multi_tenant_isolation(client: AsyncClient) -> None:
    org_a = await _register(client, "a@example.com", "Org Alpha")
    org_b = await _register(client, "b@example.com", "Org Beta")
    headers_a = _auth_header(str(org_a["access_token"]))
    headers_b = _auth_header(str(org_b["access_token"]))

    created = await client.post(
        "/api/v1/agents/",
        headers=headers_a,
        json={"name": "Alpha Support Bot", "description": "Private agent"},
    )
    assert created.status_code == 201
    agent_id = created.json()["id"]

    # Org B cannot read, update, or delete Org A's agent
    assert (await client.get(f"/api/v1/agents/{agent_id}", headers=headers_b)).status_code == 404
    assert (
        await client.patch(f"/api/v1/agents/{agent_id}", headers=headers_b, json={"name": "Hack"})
    ).status_code == 404
    assert (await client.delete(f"/api/v1/agents/{agent_id}", headers=headers_b)).status_code == 404

    # Org B sees zero agents in listing
    list_b = await client.get("/api/v1/agents/", headers=headers_b)
    assert list_b.status_code == 200
    assert list_b.json() == []

    # Duplicate and toggle work for Org A
    dup = await client.post(f"/api/v1/agents/{agent_id}/duplicate", headers=headers_a)
    assert dup.status_code == 201
    assert "(Copy)" in dup.json()["name"]
    toggled = await client.post(f"/api/v1/agents/{agent_id}/toggle", headers=headers_a)
    assert toggled.json()["is_active"] is False


@pytest.mark.asyncio
async def test_payment_disabled_and_enabled_modes(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    reg = await _register(client, "pay@example.com", "Pay Org")
    headers = _auth_header(str(reg["access_token"]))

    # Scenario A: PAYMENT_ENABLED=false
    assert (await client.get("/api/v1/billing/plans")).status_code == 404
    assert (await client.get("/api/v1/billing/subscription", headers=headers)).status_code == 404

    # Scenario B: PAYMENT_ENABLED=true with Razorpay
    monkeypatch.setenv("PAYMENT_ENABLED", "true")
    monkeypatch.setenv("PAYMENT_PROVIDER", "razorpay")
    monkeypatch.setenv("RAZORPAY_KEY_ID", "rzp_test_key")
    monkeypatch.setenv("RAZORPAY_KEY_SECRET", "rzp_test_secret")
    monkeypatch.setenv("RAZORPAY_WEBHOOK_SECRET", "whsec_test_123")
    get_settings.cache_clear()

    plans = await client.get("/api/v1/billing/plans")
    assert plans.status_code == 200
    assert len(plans.json()["plans"]) >= 3

    checkout = await client.post(
        "/api/v1/billing/checkout",
        headers=headers,
        json={"plan_code": "pro", "idempotency_key": "idem-key-0001"},
    )
    assert checkout.status_code == 200
    order_id = checkout.json()["order_id"]

    # Idempotent replay returns same order
    replay = await client.post(
        "/api/v1/billing/checkout",
        headers=headers,
        json={"plan_code": "pro", "idempotency_key": "idem-key-0001"},
    )
    assert replay.json()["order_id"] == order_id
    assert replay.json()["idempotent"] is True

    payload = json.dumps(
        {"payload": {"payment": {"entity": {"order_id": order_id, "id": "pay_verified_1"}}}}
    ).encode("utf-8")

    bad_wh = await client.post(
        "/api/v1/billing/webhooks/razorpay",
        content=payload,
        headers={"X-Razorpay-Signature": "invalid"},
    )
    assert bad_wh.status_code == 401

    sig = hmac.new(b"whsec_test_123", payload, hashlib.sha256).hexdigest()
    good_wh = await client.post(
        "/api/v1/billing/webhooks/razorpay",
        content=payload,
        headers={"X-Razorpay-Signature": sig},
    )
    assert good_wh.status_code == 200

    payments = await client.get("/api/v1/billing/payments", headers=headers)
    assert payments.json()[0]["status"] == "succeeded"


def test_provider_validation_and_missing_keys() -> None:
    # Missing API key when paid provider enabled must raise
    with pytest.raises(ProviderConfigurationError):
        ProviderSettings(openai_enabled=True, openai_api_key="").validate_startup()

    # Selecting disabled paid provider must raise
    with pytest.raises(ProviderConfigurationError):
        ProviderSettings(llm_provider="openai", openai_enabled=False).validate_startup()

    # Default OSS mode succeeds cleanly with zero keys
    default_cfg = ProviderSettings(
        llm_provider="ollama",
        stt_provider="faster_whisper",
        tts_provider="piper",
        openai_enabled=False,
        payment_enabled=False,
    )
    assert default_cfg.validate_startup() == []

    # Deterministic local embeddings (no random vectors)
    v1 = deterministic_local_embedding("Mithra Voice AI by UNIQ MIND TECH")
    v2 = deterministic_local_embedding("Mithra Voice AI by UNIQ MIND TECH")
    assert v1 == v2
    assert len(v1) == 128

    # Latency recorder never fabricates values
    rec = LatencyRecorder()
    rec.start_turn()
    lat = rec.finish_turn()
    assert lat.stt_ms is None
    assert lat.llm_ttft_ms is None
    assert lat.tts_ttfb_ms is None
    assert lat.total_ms is not None and lat.total_ms >= 0

    # Pronunciation rules
    assert (
        apply_pronunciation_rules("Ask Mithra today", [{"source": "Mithra", "target": "Mith-ra"}])
        == "Ask Mith-ra today"
    )


@pytest.mark.asyncio
async def test_rag_upload_dedupe_search_and_validation(client: AsyncClient) -> None:
    reg = await _register(client, "rag@example.com", "RAG Org")
    headers = _auth_header(str(reg["access_token"]))

    kb_resp = await client.post(
        "/api/v1/knowledge-bases/", headers=headers, json={"name": "Product Docs"}
    )
    assert kb_resp.status_code == 201
    kb_id = kb_resp.json()["id"]

    # Reject unsupported extension
    bad_ext = await client.post(
        f"/api/v1/knowledge-bases/{kb_id}/documents",
        headers=headers,
        files={"file": ("malware.exe", b"binary", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    doc_content = b"Mithra Voice AI uses PostgreSQL, FastAPI, Pipecat, and React TypeScript."
    up = await client.post(
        f"/api/v1/knowledge-bases/{kb_id}/documents",
        headers=headers,
        files={"file": ("architecture.txt", doc_content, "text/plain")},
    )
    assert up.status_code == 201
    assert up.json()["status"] in {"pending", "ready"}

    # Duplicate detection via SHA-256
    dup = await client.post(
        f"/api/v1/knowledge-bases/{kb_id}/documents",
        headers=headers,
        files={"file": ("architecture_copy.txt", doc_content, "text/plain")},
    )
    assert dup.status_code == 409

    hits = await client.post(
        f"/api/v1/knowledge-bases/{kb_id}/search",
        headers=headers,
        json={"query": "FastAPI Pipecat PostgreSQL", "top_k": 3},
    )
    assert hits.status_code == 200
    assert len(hits.json()) >= 1
    assert hits.json()[0]["filename"] == "architecture.txt"


@pytest.mark.asyncio
async def test_api_key_auth_tools_ssrf_vault_and_analytics(client: AsyncClient) -> None:
    reg = await _register(client, "ops@example.com", "Ops Org")
    headers = _auth_header(str(reg["access_token"]))

    # API key creation + prefix-indexed auth + revocation
    ak = await client.post("/api/v1/api-keys/", headers=headers, json={"name": "CI Key"})
    assert ak.status_code == 201
    raw_key = ak.json()["api_key"]
    key_id = ak.json()["id"]
    assert raw_key.startswith("mth_")

    via_key = await client.get("/api/v1/agents/", headers={"X-API-Key": raw_key})
    assert via_key.status_code == 200

    await client.delete(f"/api/v1/api-keys/{key_id}", headers=headers)
    revoked_resp = await client.get("/api/v1/agents/", headers={"X-API-Key": raw_key})
    assert revoked_resp.status_code == 401

    # SSRF guard blocks localhost & internal URLs
    with pytest.raises(ValueError):
        validate_outbound_url("http://127.0.0.1:8000/secret")
    with pytest.raises(ValueError):
        validate_outbound_url("http://metadata.google.internal/computeMetadata/v1/")

    # Fernet secret encryption roundtrip
    cipher = encrypt_secret("top-secret-token")
    assert cipher != "top-secret-token"
    assert decrypt_secret(cipher) == "top-secret-token"

    # Integration vault never exposes stored secrets
    integ = await client.post(
        "/api/v1/integrations/",
        headers=headers,
        json={
            "name": "Internal Webhook",
            "connector_type": "webhook",
            "credentials": {"token": "never-expose"},
        },
    )
    assert integ.status_code == 201
    assert integ.json()["has_credentials"] is True
    assert "never-expose" not in integ.text

    # Restricted SQL tool blocks DROP/DELETE
    tool = await client.post(
        "/api/v1/tools/",
        headers=headers,
        json={
            "name": "safe_query",
            "tool_type": "restricted_db_query",
            "config": {"query_template": "DROP TABLE users"},
        },
    )
    assert tool.status_code == 201
    res = await client.post(f"/api/v1/tools/{tool.json()['id']}/test", headers=headers, json={})
    assert res.status_code == 200
    assert res.json()["status"] == "error"

    # Real analytics endpoints return zeros cleanly (no fake stats)
    ov = await client.get("/api/v1/analytics/overview", headers=headers)
    assert ov.status_code == 200
    assert ov.json()["total_conversations"] == 0
    assert ov.json()["avg_response_latency_ms"] is None


@pytest.mark.asyncio
async def test_voice_session_and_streaming_pipeline(client: AsyncClient) -> None:
    reg = await _register(client, "voice@example.com", "Voice Org")
    headers = _auth_header(str(reg["access_token"]))
    agent = await client.post("/api/v1/agents/", headers=headers, json={"name": "Voice Bot"})
    agent_id = agent.json()["id"]

    sess = await client.post(
        "/api/v1/voice/sessions",
        headers=headers,
        json={"agent_id": agent_id, "channel": "playground"},
    )
    assert sess.status_code == 201
    session_id = sess.json()["id"]

    with patch("app.voice.pipeline.build_llm_provider", return_value=_FakeStreamLLM()):
        from app.api.v1.voice import voice_sessions
        from app.database.session import get_session_factory
        from app.models.agent import Agent, AgentConfiguration
        from app.models.conversation import Conversation
        from app.voice.pipeline import VoicePipelineRunner
        from sqlalchemy import select
        from sqlalchemy.orm import selectinload

        emitted: list[dict[str, object]] = []

        async def _emit(ev: dict[str, object]) -> None:
            emitted.append(ev)

        async with get_session_factory()() as db:
            a = (
                await db.execute(
                    select(Agent)
                    .options(selectinload(Agent.configuration))
                    .where(Agent.id == agent_id)
                )
            ).scalar_one()
            c = (
                await db.execute(select(Conversation).where(Conversation.id == session_id))
            ).scalar_one()
            cfg = a.configuration or AgentConfiguration(agent_id=a.id)
            runner = VoicePipelineRunner(db, a, cfg, c)
            cancel = voice_sessions.register(session_id)
            out = await runner.process_turn(user_text="Hi there", emit=_emit, cancel_event=cancel)
            assert out["status"] == "completed"
            assert "Mithra" in str(out["text"])
            assert out["latency"]["stt_ms"] is None  # text turn: STT did not run
            assert out["latency"]["llm_ttft_ms"] is not None

    ended = await client.post(f"/api/v1/voice/sessions/{session_id}/end", headers=headers)
    assert ended.status_code == 200
    assert ended.json()["status"] == "completed"

    exported = await client.get(
        f"/api/v1/conversations/{session_id}/export?format=json", headers=headers
    )
    assert exported.status_code == 200
    assert len(exported.json()["messages"]) >= 2


@pytest.mark.asyncio
async def test_admin_users_list_create_role_status_and_isolation(client: AsyncClient) -> None:
    org_a = await _register(client, "admin_a@example.com", "Org A")
    org_b = await _register(client, "admin_b@example.com", "Org B")
    headers_a = _auth_header(str(org_a["access_token"]))
    headers_b = _auth_header(str(org_b["access_token"]))

    # Create a standard user inside Org A
    created = await client.post(
        "/api/v1/users/",
        headers=headers_a,
        json={
            "email": "member_a@example.com",
            "full_name": "Member A",
            "password": "StrongPassword!123",
            "role": "user",
        },
    )
    assert created.status_code == 201
    member_id = created.json()["id"]
    assert created.json()["organization_name"] == "Org A"
    assert created.json()["role"] == "user"

    # Org A admin sees both Org A users with full details
    list_a = await client.get("/api/v1/users/", headers=headers_a)
    assert list_a.status_code == 200
    emails_a = {u["email"] for u in list_a.json()}
    assert {"admin_a@example.com", "member_a@example.com"} <= emails_a
    assert "admin_b@example.com" not in emails_a

    # Org B admin cannot modify Org A's user
    assert (
        await client.patch(
            f"/api/v1/users/{member_id}/status",
            headers=headers_b,
            json={"is_active": False},
        )
    ).status_code == 404

    # Update role & deactivate Member A
    role_up = await client.patch(
        f"/api/v1/users/{member_id}/role", headers=headers_a, json={"role": "client"}
    )
    assert role_up.status_code == 200
    assert role_up.json()["role"] == "client"

    deact = await client.patch(
        f"/api/v1/users/{member_id}/status", headers=headers_a, json={"is_active": False}
    )
    assert deact.status_code == 200
    assert deact.json()["is_active"] is False

    # Standard user cannot access admin users list
    login_member = await client.post(
        "/api/v1/auth/login",
        json={"email": "member_a@example.com", "password": "StrongPassword!123"},
    )
    assert login_member.status_code == 401  # deactivated
