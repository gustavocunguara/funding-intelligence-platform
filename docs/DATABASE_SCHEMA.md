# Schema da Base de Dados

> Fonte de verdade: migrações em `backend/alembic/versions/`. Este documento descreve-as.

## Estado actual

| Migração | Descrição |
|---|---|
| `44581e10e617` baseline | Vazia. Ponto de partida do histórico de migrações. |
| `dea8f76bcedf` identity and organizations | `users`, `organizations`, `memberships`, `invitations` |
| `a3ba69dd3bf7` funding opportunities and tracking | `funding_opportunities`, `opportunity_trackings` |
| `4543340ab3ea` ai analyses and usage | `ai_analyses`, `ai_usage_events` |
| `48a9d492d1ab` invitation tokens | `invitations.token_hash`, `invitations.expires_at` (convites antigos ficam inutilizáveis e têm de ser renovados) |
| `d354c4b086c3` admin audit events | `admin_audit_events` |

### Tabelas

| Tabela | Tenant? | Colunas principais |
|---|---|---|
| `users` | Não (global) | `email` UNIQUE (minúsculas), `password_hash` (Argon2), `full_name`, `is_active`, `is_superuser`, `last_login_at` |
| `organizations` | É o tenant | `name`, `country` (ISO-2), `org_type`, `sectors` (JSON, vocabulário em `app/core/taxonomy.py`), `description`, `website` |
| `memberships` | Sim | `organization_id`, `user_id`, `role` (owner/admin/member); UNIQUE(organization_id, user_id) |
| `invitations` | Sim | `organization_id`, `email`, `role`, `invited_by_id`, `token_hash` (SHA-256, UNIQUE), `expires_at`; UNIQUE(organization_id, email) |
| `funding_opportunities` | **Não (catálogo global, informação pública)** | `title`, `funder`, `summary`, `description`, `url`, `funding_type`, `countries`/`sectors`/`eligible_org_types` (JSON; vazio = sem restrição), `amount_min/max`, `currency`, `deadline` (NULL = contínuo), `is_published`, `source` |
| `ai_analyses` | Sim | `organization_id`, `opportunity_id`, `result` (JSON), `model`, `created_by_id`; UNIQUE(organization_id, opportunity_id) |
| `ai_usage_events` | Sim | `organization_id`, `kind`, `model`, `input_tokens`, `output_tokens`, `user_id` — base das quotas e custos |
| `admin_audit_events` | **Não (plataforma)** | `actor_id`, `actor_email`, `action`, `target_type`, `target_id`, `summary`, `details` (JSON) — acções dos superadministradores; só inserções |
| `opportunity_trackings` | Sim | `organization_id`, `opportunity_id`, `status` (interested/preparing/submitted/won/lost/discarded), `notes`; UNIQUE(organization_id, opportunity_id) |

> Excepção documentada à regra multi-tenant: `funding_opportunities` é informação pública partilhada por todos
> os tenants e só é escrita por superusers. Tudo o que uma organização produz sobre uma oportunidade
> (pipeline, notas, análises de IA) é tenant data.

## Convenções

- Nomes de tabelas no plural, `snake_case`.
- Chave primária `id` UUID.
- `created_at` / `updated_at` `timestamptz` em todas as tabelas.
- Tabelas de negócio: `organization_id UUID NOT NULL` com FK e índice.
- Nomes de constraints gerados pela naming convention em `app/db/base.py` (necessário para migrações estáveis).
- Toda a migração tem `downgrade` funcional.

