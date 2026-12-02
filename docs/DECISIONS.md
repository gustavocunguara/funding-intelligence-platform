# Registo de Decisões (ADR)

Estados: *Proposta* (aguarda confirmação do responsável), *Aceite*, *Substituída*.

## ADR-001 — Backend em Python + FastAPI — *Proposta*
**Contexto:** API REST multi-tenant com forte componente de IA/dados.
**Decisão:** Python 3.12, FastAPI, SQLAlchemy 2, Alembic, Pydantic.
**Razões:** ecossistema de IA/dados em Python; tipagem com Pydantic/mypy; OpenAPI automático.
**Alternativas:** Node/NestJS (uma só linguagem no stack), Django (mais "baterias", menos flexível para async).

## ADR-002 — Frontend React + Vite + TypeScript (SPA) — *Proposta*
**Razões:** simples de servir como estático no VPS; build rápido; sem servidor Node em produção.
**Alternativa:** Next.js, se vier a ser necessário SSR/SEO para páginas públicas.

## ADR-003 — PostgreSQL 16 — *Proposta*
**Razões:** relacional, robusto, suporta Row-Level Security, JSONB e extensões (ex.: pgvector para a Fase 3).

## ADR-004 — Multi-tenancy em base de dados partilhada com `organization_id` — *Proposta*
**Razões:** custo operacional baixo num VPS; migrações únicas. Isolamento garantido na camada de serviço
+ testes obrigatórios; RLS a avaliar como defesa em profundidade.
**Alternativas:** schema por tenant, base de dados por tenant (mais isolamento, mais operação).

## ADR-005 — Estratégia de branches e CI — *Aceite*
`main` / `develop` / `feature|fix|hotfix/*`, PR obrigatório, Conventional Commits, CI por área
(backend/frontend) + workflow de segurança transversal.

## ADR-006 — Sessões em cookie httpOnly com JWT — *Proposta*
**Razões:** evita tokens acessíveis a JavaScript (XSS); simples com frontend e API na mesma origem.
**Limitações:** revogação imediata de sessões exige lista de revogação (fase futura); rate limit em memória
só funciona com um processo — migrar para Redis ao escalar.

## ADR-007 — Convites sem envio de email — *Proposta*
O convite fica pendente e é aceite automaticamente quando a pessoa se regista/entra com esse email.
Evita depender de um serviço de email no MVP. Envio de emails: fase futura.

## ADR-008 — Claude como fornecedor de IA, com gateway próprio — *Proposta*
SDK oficial `anthropic`, modelo `claude-opus-5-5` por omissão. Tudo passa por `ai_gateway.py` para poder trocar
de modelo/fornecedor, aplicar quotas e medir custos num só sítio. Custo estimado por análise: alguns cêntimos
de USD (depende do tamanho do edital) — controlado pela quota mensal.
