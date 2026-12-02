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
**Defesas adicionais:** pedidos que alteram dados com cabeçalho `Origin` de outro site são rejeitados
(`app/core/csrf.py`), além do `SameSite=Lax`; limite de login por conta+IP e por IP; limite de registos por IP;
login com email inexistente gasta o mesmo tempo que um real.

## ADR-007 — Convites por link secreto, sem envio de email — *Proposta* (revisto)
O administrador cria o convite e recebe um link pessoal (`/register?invite=<token>`), válido 14 dias, que
envia pelo canal que preferir. Só se guarda o SHA-256 do token; o link é mostrado uma única vez (pode ser
renovado). Aceitar exige o token **e** uma conta com o email convidado; o convite é de uso único.
**Porquê:** a versão inicial aceitava o convite só pelo email; como os emails não são verificados, qualquer
pessoa que criasse conta com um email convidado entrava na organização.
Envio automático de emails e verificação de email: fase futura.

## ADR-008 — Claude como fornecedor de IA, com gateway próprio — *Proposta*
SDK oficial `anthropic`, modelo `claude-opus-5-5` por omissão. Tudo passa por `ai_gateway.py` para poder trocar
de modelo/fornecedor, aplicar quotas e medir custos num só sítio. Custo estimado por análise: alguns cêntimos
de USD (depende do tamanho do edital) — controlado pela quota mensal.

## ADR-009 — Área de superadministração com leitura entre tenants e auditoria — *Proposta*
Os superadministradores (operadores da plataforma, `users.is_superuser`) têm uma área própria em `/admin` que
**não exige pertencer a uma organização**. É o único sítio onde dados de vários tenants são lidos em conjunto
(lista de utilizadores e organizações, contagens, membros), para suporte e supervisão.
**Regras:** todos os endpoints dependem de `Superuser`; a vista de organizações é só de leitura (perfil e equipa
são geridos pelos administradores da própria organização); toda a alteração (contas, palavras-passe, catálogo)
grava um evento em `admin_audit_events` na mesma transacção; um superadmin não altera a própria conta e tem de
existir sempre ≥1 superadmin activo. Desactivar uma conta corta as sessões existentes de imediato.
**Fora de âmbito:** ver o conteúdo do pipeline/notas e análises de IA de cada organização (só contagens).

