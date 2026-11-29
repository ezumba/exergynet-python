# ExergyNet Python SDK API Contract Mapping

All client methods map 1-to-1 to verified endpoints in `https://portal.exergynet.org/openapi.yaml` (v2.1.0) and `https://explorer-api.exergynet.org`:

| SDK Method | HTTP Method & Path | Host | Auth Required |
| --- | --- | --- | --- |
| `health()` | `GET /health` | Portal | No |
| `services_catalog()` | `GET /api/docs/services` | Portal | No |
| `l0_stats()` | `GET /api/l0/stats` | Portal | No |
| `l0_transactions()` | `GET /api/l0/transactions` | Portal | No |
| `explorer_state()` | `GET /api/v1/state` | Explorer | No |
| `public_apps()` | `GET /api/apps/public` | Portal | No |
| `auth_register()` | `POST /auth/register` | Portal | No |
| `auth_login()` | `POST /auth/login` | Portal | No |
| `auth_me()` | `GET /auth/me` | Portal | Yes |
| `auth_rotate_key()` | `POST /auth/rotate-key` | Portal | Yes |
| `developer_me()` | `GET /developer/me` | Portal | Yes |
| `developer_stats()` | `GET /developer/stats` | Portal | Yes |
| `developer_jobs()` | `GET /developer/jobs` | Portal | Yes |
| `developer_transfers()` | `GET /developer/transfers` | Portal | Yes |
| `xlmp_ingest()` | `POST /api/xlmp/ingest` | Portal | Yes |
| `xlmp_query()` | `POST /api/xlmp/query` | Portal | Yes |
| `xlmp_zk_query()` | `POST /api/xlmp/zk-query` | Portal | Yes |
| `xlmp_governed_query()` | `POST /api/xlmp/query/governed` | Portal | Yes |
| `xlmp_prove()` | `POST /api/xlmp/prove` | Portal | Yes |
| `xlmp_proof_status()` | `GET /api/xlmp/proof-status` | Portal | Yes |
| `vault_list()` | `GET /api/v1/vault/list` | Portal | Yes |
| `vault_content()` | `GET /api/v1/vault/content` | Portal | Yes |
| `chat_completions()` | `POST /v1/chat/completions` | Portal | Yes |
| `extract()` | `POST /v1/extract` | Portal | Yes |
| `omega_overview()` | `GET /api/omega/overview` | Portal | Yes |
| `omega_models()` | `GET /api/omega/models` | Portal | Yes |
| `omega_agents()` | `GET /api/omega/agents` | Portal | Yes |
| `omega_create_agent()` | `POST /api/omega/agents` | Portal | Yes |
| `omega_budget_intents()` | `GET /api/omega/agents/{agentId}/budget-intents` | Portal | Yes |
| `omega_create_budget_intent()` | `POST /api/omega/agents/{agentId}/budget-intents` | Portal | Yes |
| `aeris_witness()` | `POST /api/aeris/witness` | Portal | Yes |
