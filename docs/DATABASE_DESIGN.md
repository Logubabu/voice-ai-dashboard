# Database Architecture — Mithra AI

**Company:** UNIQ MIND TECH  
**Product:** MITHRA AI  
**Engine:** PostgreSQL 16 (SQLAlchemy 2.0 Async + Alembic)

---

## 1. Schema Domains

1. **Identity & Tenancy:** `users`, `organizations`, `organization_members`, `roles`, `permissions`, `user_roles`, `user_sessions`, `user_invitations`
2. **Voice & Agents:** `agents`, `agent_configurations`, `voice_sessions`, `conversations`, `conversation_messages`, `call_records`, `call_campaigns`, `call_contacts`, `call_summaries`
3. **API Access & Entitlements:** `api_keys`, `api_key_scopes`, `api_key_access_logs`, `feature_permissions`, `entitlement_assignments`, `subscription_plans`, `subscriptions`, `subscription_features`
4. **Usage Metering:** `usage_events`, `usage_aggregates`, `usage_limits`, `usage_periods`
5. **Knowledge Base & RAG:** `knowledge_bases`, `documents`, `document_chunks`
6. **Integrations, CRM & Appointments:** `integrations`, `provider_configurations`, `crm_contacts`, `appointments`
7. **Uptime Intelligence:** `monitored_services`, `monitoring_checks`, `monitoring_results`, `incidents`, `incident_updates`, `status_pages`, `notification_channels`, `notification_deliveries`
8. **Administration & Billing:** `audit_logs`, `payments`, `system_settings`

## 2. Tenant Isolation & Migrations

- All tenant-owned tables include `organization_id` indexed foreign keys with `ON DELETE CASCADE`.
- Alembic manages forward-only and reversible migrations (`alembic upgrade head` / `alembic downgrade -1`).
