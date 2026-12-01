# Arquitectura

> Estado: **Fase 0**. Implementado = esqueleto. Tudo o resto é *planeado* e está marcado como tal.

## Visão geral

```
[Browser] ──HTTPS──> [Reverse proxy (Caddy/Nginx)] ──> [Frontend estático (Nginx)]
                                       └──/api──> [Backend FastAPI] ──> [PostgreSQL]
                                                         └──> [AI Gateway] ──> [Fornecedores LLM]   (planeado)
```

## Componentes

| Componente | Estado | Descrição |
|---|---|---|
| Backend API (`backend/app`) | Implementado: `/health` | FastAPI, app factory em `app/main.py`, config em `app/core/config.py` |
| Base de dados | Implementado: baseline vazia | PostgreSQL 16, migrações Alembic com naming convention estável |
| Frontend (`frontend/`) | Implementado: placeholder | SPA React; comunica com a API via `VITE_API_URL` |
| Autenticação | Planeado (Fase 1) | Ver ADR-005 (pendente) |
| Organizações / multi-tenant | Planeado (Fase 1) | Isolamento por `organization_id` (ADR-004) |
| Funding intelligence | Planeado (Fase 2) | Ingestão e matching de oportunidades |
| AI Gateway | Planeado (Fase 3) | Camada única de acesso a LLMs: chaves, quotas por tenant, logging, custos |

## Camadas do backend (convenção)

- `app/api` — routers HTTP, validação de entrada/saída (schemas Pydantic).
- `app/services` — regras de negócio; recebem sempre o contexto de tenant.
- `app/models` — modelos SQLAlchemy.
- `app/db` — base declarativa, sessão, helpers de tenant scoping.
- `app/core` — configuração, segurança, logging.

## Multi-tenancy

Modelo *shared database, shared schema*: cada linha de negócio pertence a uma `organization`.
O tenant activo é derivado do utilizador autenticado (nunca de um parâmetro livre do cliente) e aplicado em
todas as queries. Defesa em profundidade com Row-Level Security do PostgreSQL será avaliada na Fase 1.
