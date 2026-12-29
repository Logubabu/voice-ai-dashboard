# Mithra Voice AI — API Documentation

**Company:** UNIQ MIND TECH  
**Base URL:** `/api/v1`  
**Interactive Docs:** `/docs` (Swagger UI), `/redoc` (ReDoc), `/openapi.json` (OpenAPI 3.1)

All endpoints return consistent JSON envelopes and structured errors:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable description",
    "request_id": "uuid"
  }
}
```

## Authentication
- `Authorization: Bearer <access_token>` (JWT HS256, short-lived) **or** HTTP-only cookie `mithra_access_token`.
- `X-API-Key: mth_...` for programmatic organization-scoped API access.
- WebSocket / WebRTC endpoints accept `Authorization` header, HTTP-only cookie, or short-lived `?token=` query param.

## Endpoint Groups

| Group | Prefix | Key Endpoints |
| --- | --- | --- |
| Health & Metrics | `/health`, `/api/v1/health`, `/metrics` | `GET /health`, `GET /api/v1/health/providers`, `GET /metrics` |
| Public Config | `/api/v1/config` | `GET /public` (branding metadata, feature flags, `payment_enabled`, available providers — zero secrets) |
| Auth | `/api/v1/auth` | `POST /register`, `POST /login`, `POST /refresh`, `POST /logout`, `GET /me`, `POST /forgot-password`, `POST /reset-password`, `POST /verify-email`, `GET /sessions`, `DELETE /sessions/{id}` |
| Users | `/api/v1/users` | `GET /me`, `PATCH /me`, `GET /` (admin), `PATCH /{id}/status` |
| Organizations & Team | `/api/v1/organizations` | `GET /current`, `PATCH /current`, `GET /members`, `POST /invites`, `PATCH /members/{id}`, `DELETE /members/{id}`, `GET /audit-logs` |
| Voice Agents | `/api/v1/agents` | `GET /`, `POST /`, `GET /{id}`, `PATCH /{id}`, `DELETE /{id}`, `POST /{id}/duplicate`, `POST /{id}/toggle`, `GET /{id}/usage` |
| Tools | `/api/v1/tools` | `GET /`, `POST /`, `GET /{id}`, `PATCH /{id}`, `DELETE /{id}`, `POST /{id}/test`, `GET /logs` |
| Knowledge Bases & RAG | `/api/v1/knowledge-bases` | `GET /`, `POST /`, `GET /{id}`, `PATCH /{id}`, `DELETE /{id}`, `POST /{id}/documents`, `GET /{id}/documents`, `DELETE /{id}/documents/{doc_id}`, `POST /{id}/documents/{doc_id}/reprocess`, `POST /{id}/search` |
| Voice Playground / Sessions | `/api/v1/voice` | `POST /sessions`, `POST /webrtc/offer`, `WS /ws/{session_id}`, `GET /providers/health`, `POST /sessions/{id}/end` |
| Conversations | `/api/v1/conversations` | `GET /`, `GET /{id}`, `GET /{id}/export`, `DELETE /{id}`, `POST /{id}/messages` |
| Analytics | `/api/v1/analytics` | `GET /overview`, `GET /trends`, `GET /agents`, `GET /providers`, `GET /errors` |
| API Keys | `/api/v1/api-keys` | `GET /`, `POST /`, `DELETE /{id}` (returns plaintext key only once on creation) |
| Integrations & Providers | `/api/v1/integrations` | `GET /`, `POST /`, `PATCH /{id}`, `DELETE /{id}`, `GET /providers`, `POST /providers/health` |
| Billing (Optional) | `/api/v1/billing` | Active only when `PAYMENT_ENABLED=true`: `GET /plans`, `GET /subscription`, `POST /checkout`, `GET /payments`, `POST /cancel`, `POST /webhooks/razorpay`, `POST /webhooks/stripe` |

## Payment-Disabled Behavior
When `PAYMENT_ENABLED=false`, billing routes return HTTP `404` / `FEATURE_DISABLED`, zero payment SDK calls execute, and core platform routes operate unrestricted in free mode.
