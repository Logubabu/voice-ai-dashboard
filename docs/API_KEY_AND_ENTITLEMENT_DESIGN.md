# API Key, Feature Permission & Entitlement Design

**Company:** UNIQ MIND TECH  
**Product:** MITHRA AI  

---

## 1. Key Generation & Storage

- **Format:** `mth_live_<random_32_bytes_urlsafe>` (prefix `mth_live_` + first 8 chars stored as `key_prefix` for O(1) indexed lookup).
- **Hashing:** `SHA-256(full_key)` stored in `api_keys.key_hash`. Full secret is shown **once** at creation/regeneration and never stored in plaintext.
- **Assignments:** Each API key can be bound to:
  - `organization_id` (required, tenant isolation)
  - `user_id` (optional assigned user)
  - `agent_id` (optional assigned voice agent)
  - `subscription_id` / `entitlement_assignment_id`
  - `scopes` / `feature_permissions` (explicit feature list)
  - `rate_limit_per_minute`, `usage_limit`, `expires_at`, `status` (`active`, `pending`, `suspended`, `revoked`, `expired`, `exhausted`).

---

## 2. Request Validation Pipeline (`X-API-Key`)

Every protected endpoint accepting API keys (and Voice AI WebSocket/WebRTC session init) executes:
1. Extract `X-API-Key` header (URL query params rejected for secret keys).
2. Lookup by `key_prefix`, verify constant-time `SHA-256` hash match.
3. Check key `status == active`, `revoked_at is None`, `expires_at > now`.
4. Verify assigned `organization.is_active` and `user.is_active` (if user-bound).
5. Check active `Subscription` / `EntitlementAssignment` status (`active` / `trial`, not `expired` / `suspended` / `revoked` / `exhausted`).
6. Enforce **Feature Permission** for the requested operation (e.g., `telecalling.incoming`, `telecalling.outgoing`, `voice_to_text`, `embedding`, `llm.text`, `llm.response`, `text_to_voice`, `voice_bridge`, `crm`, `uptime.website`, `uptime.api`).
7. Enforce **Category Usage Limits** (monthly/period allowance) and **Concurrent Session Limits**.
8. Enforce **Rate Limit** (`rate_limit_per_minute`).
9. Record access in `api_keys.last_used_at`, `api_key_access_logs`, and emit usage event to the centralized metering service.

---

## 3. Active Session Expiry & Revocation Policy

For long-running WebRTC/WebSocket voice sessions:
- Session initiation requires valid API key + active entitlement + available concurrent session slot.
- During an active session, a lightweight entitlement check runs on turn boundaries / periodic heartbeats (every 30s).
- If the API key is **revoked**, **suspended**, or the subscription **expires** or **exhausts** its allowance mid-session, the backend emits a `session.terminated` event (`reason: entitlement_revoked_or_expired`), closes the pipeline cleanly, and flushes final usage.
