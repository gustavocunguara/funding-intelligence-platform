# Schema da Base de Dados

> Fonte de verdade: migrações em `backend/alembic/versions/`. Este documento descreve-as.

## Estado actual

| Migração | Descrição |
|---|---|
| `44581e10e617` baseline | Vazia. Ponto de partida do histórico de migrações. |

Não existem tabelas de negócio (só `alembic_version`).

## Convenções

- Nomes de tabelas no plural, `snake_case`.
- Chave primária `id` UUID.
- `created_at` / `updated_at` `timestamptz` em todas as tabelas.
- Tabelas de negócio: `organization_id UUID NOT NULL` com FK e índice.
- Nomes de constraints gerados pela naming convention em `app/db/base.py` (necessário para migrações estáveis).
- Toda a migração tem `downgrade` funcional.

## Esboço planeado (Fase 1 — sujeito a revisão)

```
organizations (id, name, slug UNIQUE, created_at, updated_at)
users         (id, email UNIQUE, password_hash, is_active, created_at, updated_at)
memberships   (id, organization_id FK, user_id FK, role, created_at)  UNIQUE(organization_id, user_id)
```
