# Schema da Base de Dados

> Fonte de verdade: migrações em `backend/alembic/versions/`. Este documento descreve-as.

## Estado actual

| Migração | Descrição |
|---|---|
| `44581e10e617` baseline | Vazia. Ponto de partida do histórico de migrações. |
| `dea8f76bcedf` identity and organizations | `users`, `organizations`, `memberships`, `invitations` |

### Tabelas

| Tabela | Tenant? | Colunas principais |
|---|---|---|
| `users` | Não (global) | `email` UNIQUE (minúsculas), `password_hash` (Argon2), `full_name`, `is_active`, `is_superuser`, `last_login_at` |
| `organizations` | É o tenant | `name`, `country` (ISO-2), `org_type`, `sectors` (JSON, vocabulário em `app/core/taxonomy.py`), `description`, `website` |
| `memberships` | Sim | `organization_id`, `user_id`, `role` (owner/admin/member); UNIQUE(organization_id, user_id) |
| `invitations` | Sim | `organization_id`, `email`, `role`, `invited_by_id`; UNIQUE(organization_id, email) |

## Convenções

- Nomes de tabelas no plural, `snake_case`.
- Chave primária `id` UUID.
- `created_at` / `updated_at` `timestamptz` em todas as tabelas.
- Tabelas de negócio: `organization_id UUID NOT NULL` com FK e índice.
- Nomes de constraints gerados pela naming convention em `app/db/base.py` (necessário para migrações estáveis).
- Toda a migração tem `downgrade` funcional.

