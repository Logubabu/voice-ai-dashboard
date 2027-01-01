# Four-Category Usage Metering Design

**Company:** UNIQ MIND TECH  
**Product:** MITHRA AI  

---

## 1. Independent Usage Categories

| # | Category Code | Primary Units | Tracked Metrics | Independent Entitlement Controls |
|---|---|---|---|---|
| 1 | `telecalling` | `billable_minutes`, `calls` | Incoming, outgoing, connected, failed calls; call duration; billable duration; concurrent calls; attempts; completion; provider; session ID | `telecalling`, `telecalling.incoming`, `telecalling.outgoing`, `max_call_minutes`, `max_concurrent_calls`, allowed destinations |
| 2 | `voice_to_text` | `audio_minutes`, `requests` | Audio duration, request count, processing duration, success/fail counts, language, provider, model | `voice_to_text`, allowed languages, monthly audio-minute allowance, request limit |
| 3 | `embedding` & `llm` (tracked **separately**) | `input_tokens`, `output_tokens`, `vectors`, `requests` | **Embedding:** requests, input text size, tokens, vectors created, model, provider, status.<br>**LLM:** requests, input tokens, output tokens, total tokens, model, provider, processing duration, status. | `embedding`, `llm.text`, `llm.response`, `rag.retrieval`, separate token/request limits |
| 4 | `text_to_voice` | `characters`, `audio_seconds`, `requests` | Request count, character count, generated audio duration, voice model, provider, language, processing time, status | `text_to_voice`, allowed voices, allowed languages, character allowance, audio allowance |

---

## 2. Centralized Metering Architecture

- **Immutable Event Log (`usage_events`):** Every metered operation calls `UsageMeteringService.record_event(...)` with an `idempotency_key` (unique constraint per `(organization_id, idempotency_key)` to prevent double-counting on retries).
- **Aggregated Rollups (`usage_aggregates`):** Updated atomically per `(organization_id, user_id, api_key_id, category, period_key)` for fast dashboard queries and real-time quota enforcement.
- **Rounding & Periods:**
  - Telecalling: `ceil(duration_seconds / 60)` or configurable billing increment (default 1-second precision summed, rounded per-call to 0.1 min for billable minutes).
  - Periods: UTC calendar month (`YYYY-MM`) or custom subscription period (`period_start`..`period_end`).
