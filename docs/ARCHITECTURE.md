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
| Autenticação | Implementado | Cookie httpOnly com JWT; Argon2; rate limit de login (ADR-006) |
| Organizações / multi-tenant | Implementado | `X-Organization-Id` + verificação de pertença em `app/api/deps.py` (ADR-004) |
| Funding intelligence | Implementado (MVP) | Catálogo curado + import CSV, matching por regras, pipeline por organização |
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

### Implementação actual

- `app/api/deps.py::get_tenant` resolve a organização a partir do cabeçalho `X-Organization-Id` e
  **verifica a pertença** do utilizador autenticado; devolve 404 a não-membros (não revela se o id existe).
- Tabelas de tenant usam `TenantMixin` (`organization_id` NOT NULL, FK, índice).
- Papéis: `owner` > `admin` > `member`. Só `owner` cria/remove donos; tem de existir sempre ≥1 dono.
- Testes de isolamento em `backend/tests/test_organizations.py`.

## Autenticação

- Sessão: JWT HS256 assinado com `FIP_SECRET_KEY`, em cookie `fip_session` (httpOnly, SameSite=Lax,
  `Secure` em produção). Frontend e API servidos na mesma origem (`/api`), por isso não há tokens em JS.
- CSRF: mitigado por SameSite=Lax + API só aceita JSON. Reavaliar se a API for servida noutro domínio.
- Em produção a app recusa arrancar sem `FIP_SECRET_KEY` forte; `/api/docs` fica desactivado.

## Funding intelligence

- **Catálogo global** curado por superusers (manual ou CSV). Ingestão automática de fontes externas: fase futura.
- **Matching por regras** (`app/services/matching.py`): país (30), tipo de organização (20), sectores (50),
  prazo. Restrições não cumpridas tornam a oportunidade não elegível (pontuação ≤ 20). Cada ponto tem uma razão
  legível — explicável ao utilizador.
- Listagem e matching calculados em memória sobre as oportunidades abertas: adequado até alguns milhares de
  registos; passar para SQL/cache quando o catálogo crescer.
