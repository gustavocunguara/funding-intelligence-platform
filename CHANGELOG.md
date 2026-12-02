# Changelog

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-PT/1.1.0/); versões em [SemVer](https://semver.org/).

## [Unreleased]

### Added — Landing page
- Página pública em `/` para visitantes: o que a plataforma faz, exemplo de recomendação com as razões e o prazo,
  como funciona (3 passos), para quem é, o que encontra e convite para criar conta. Utilizadores com sessão vão
  directamente para o painel; páginas privadas continuam a levar ao login.
- Tipografia de títulos Bricolage Grotesque (instalada com o projecto via `@fontsource-variable`, sem pedidos a
  servidores externos). Adapta-se a telemóvel, modo escuro e movimento reduzido.

### Added — Superadministração
- Área `/admin` com layout próprio (menu lateral, funciona em telemóvel) que **não exige organização**: um
  superadmin criado com `create-superuser` entra directamente nela (antes ficava preso no ecrã "sem organização").
- **Visão geral:** utilizadores, registos e acessos recentes, organizações (perfil completo), oportunidades abertas,
  pipeline de todas as organizações, candidaturas submetidas/ganhas, uso de IA no mês.
- **Utilizadores:** pesquisa, organizações e papéis, último acesso; activar/desactivar (corta a sessão de imediato),
  dar/retirar superadmin, definir nova palavra-passe. Protecções: não altera a própria conta; tem de existir sempre
  um superadmin activo.
- **Organizações:** lista com membros, pipeline e uso de IA; detalhe só de leitura (perfil, equipa, convites
  pendentes, pipeline por estado).
- **Oportunidades:** o catálogo (formulário e importação CSV) passou para dentro desta área.
- **Registo de actividade:** todas as acções dos superadmins (contas, palavras-passe, catálogo) ficam registadas
  (tabela `admin_audit_events`, migração `d354c4b086c3`).
- API: `GET /api/admin/overview`, `GET/PATCH /api/admin/users`, `POST /api/admin/users/{id}/password`,
  `GET /api/admin/organizations[/{id}]`, `GET /api/admin/audit`.

### Fixed
- `docker compose` local: portas configuráveis no `.env` (`FRONTEND_PORT`, `BACKEND_PORT`, `DB_PORT`) para evitar
  `port is already allocated`; a API e a base de dados só ficam acessíveis a partir do próprio computador
  (`127.0.0.1`).

### Added — Testes locais
- Guia [docs/LOCAL_TESTING.md](docs/LOCAL_TESTING.md): testar no próprio computador com Docker Desktop, sem custos,
  e partilha opcional com testadores via Cloudflare Quick Tunnel.
- `backend/data/demo_opportunities.csv` (8 oportunidades fictícias `[DEMO]`) e `python -m app.cli import-csv`.

### Fixed
- `docker compose up` local não criava as tabelas: o backend passa a correr `alembic upgrade head` ao arrancar.

### Security
- **Convites por link secreto.** Antes, qualquer pessoa que criasse conta com um email convidado entrava na
  organização (os emails não são verificados). Agora o convite gera um link pessoal (token guardado só como
  SHA-256, válido 14 dias, uso único) e aceitar exige o link e o email convidado. Utilizadores existentes
  aceitam em `/login?invite=…` (`POST /api/auth/accept-invitation`). Migração `48a9d492d1ab`: convites
  pendentes antigos ficam inutilizáveis e têm de ser renovados ("Novo link").
- Pedidos que alteram dados vindos de outra origem (`Origin` diferente do host e dos `FIP_CORS_ORIGINS`) são
  rejeitados com 403.
- Rate limit de login também por IP (contra tentativas em muitas contas) e limite de registos por IP.
- Login com email inexistente demora o mesmo que com email real (não revela contas).
- Website da organização tem de começar por `http(s)://`.

### Added
- `python -m app.cli reset-password` e `deploy/reset-password.sh` (repor palavras-passe sem email).
- Importação CSV ignora oportunidades já existentes (mesmo título e financiador) em vez de as duplicar.

### Changed
- Gateway de IA: 2 tentativas × 80 s, para terminar antes do timeout de 180 s do proxy.

### Changed — Dependências
- Frontend: ESLint 10 (`@eslint/js` 10), `eslint-plugin-react-hooks` 7, `eslint-plugin-react-refresh` 0.5,
  `globals` 17, `@testing-library/jest-dom` 8, `jsdom` 31, TypeScript 6.0 (o TypeScript 7 fica bloqueado
  no Dependabot até o `typescript-eslint` o suportar).
- GitHub Actions: `actions/checkout` v7, `actions/setup-node` v7, `actions/setup-python` v7,
  `github/codeql-action` v4. Substitui os PRs do Dependabot #1, #2, #4–#10.
- Dependabot agrupa actualizações minor/patch num só PR por ecossistema.
- `useApi` e `AuthProvider` deixaram de chamar `setState` de forma síncrona dentro de efeitos (novas regras do
  React Compiler); o estado "a carregar" passou a ser derivado.

### Fixed
- nginx: os cabeçalhos de segurança passam a ser enviados em todas as rotas (antes perdiam-se nos blocos
  `location` com `add_header` próprio).
- Perfil da organização: o website pode ser removido.

### Added — Deploy
- `deploy/docker-compose.prod.yml` com PostgreSQL (sem portas públicas), backend (migrações no arranque),
  frontend e Caddy com HTTPS automático.
- `deploy/deploy.sh` (backup, pull, health check, rollback automático), `backup.sh` (14 dias),
  `create-superuser.sh`, `.env.production.example`.
- Workflow **Release**: imagens no GHCR por cada push para `main`; deploy por SSH só com
  `DEPLOY_ENABLED=true` e aprovação manual no environment `production`.

### Added — Aplicação web
- Interface em português: entrar / criar conta (com ou sem convite), painel, lista de oportunidades com
  pesquisa e filtros, detalhe com "porque aparece aqui", pipeline (quadro por estado), análise por IA,
  perfil e equipa da organização (papéis, convites), selector de organização, administração do catálogo
  (formulário, importação CSV, estatísticas).
- Frontend e API na mesma origem (`/api` via proxy do Vite em dev e nginx em produção); a sessão nunca é
  acessível a JavaScript.
- nginx com fallback de SPA, cabeçalhos de segurança e cache de assets.

### Changed
- `VITE_API_URL` deixou de ser usado (API sempre em `/api`).

### Added — AI Gateway
- Análise de adequação organização ↔ oportunidade com Claude (`claude-opus-5-5`, saída estruturada:
  nível de adequação, resumo, pontos fortes, lacunas, próximos passos, dúvidas a confirmar).
- `POST/GET /api/opportunities/{id}/analysis`, `GET /api/ai/usage`.
- Quota mensal de análises por organização (`FIP_AI_MONTHLY_REQUEST_LIMIT`) e registo de tokens por chamada.
- Fallback do lado do servidor quando o modelo recusa; erros do fornecedor não consomem quota.
- Sem `FIP_ANTHROPIC_API_KEY` a funcionalidade fica desactivada (503) e o resto da plataforma funciona.
- Migração `ai analyses and usage`.

### Added — Funding intelligence
- Catálogo global de oportunidades de financiamento (curado por administradores da plataforma):
  CRUD em `/api/admin/opportunities` e importação CSV em `/api/admin/opportunities-import`.
- Matching transparente organização ↔ oportunidade (país, tipo de organização, sectores, prazo), com
  pontuação 0–100, razões e avisos (`app/services/matching.py`).
- `GET /api/opportunities` (pesquisa, filtros, ordenação por pontuação ou prazo), `GET /api/opportunities/{id}`.
- Pipeline de candidaturas por organização (`PUT/DELETE /api/opportunities/{id}/tracking`, `GET /api/pipeline`).
- `GET /api/dashboard` com elegíveis, prazos próximos, melhores matches e contagens do pipeline.
- `GET /api/admin/stats`. Modelo de CSV em `backend/data/opportunities_template.csv`.
- Migração `funding opportunities and tracking`.

### Added — Identidade e organizações
- Registo, login e logout com sessão em cookie httpOnly (JWT HS256, SameSite=Lax); passwords com Argon2.
- Limite de tentativas de login (em memória, por IP+email).
- Organizações multi-tenant com papéis `owner` / `admin` / `member`, perfil (país, tipo, sectores, descrição).
- Convites por email: o convidado entra na organização ao registar-se ou ao fazer login.
- Contexto de tenant via cabeçalho `X-Organization-Id` com verificação de pertença (404 para não-membros).
- `GET /api/taxonomy` com sectores, tipos de organização e tipos de financiamento.
- Comando `python -m app.cli create-superuser`.
- Migração `identity and organizations` (users, organizations, memberships, invitations).
- Testes de autenticação, permissões e isolamento entre tenants; CI do backend com PostgreSQL.

### Fixed
- Imports não usados na migração baseline (falhava `ruff check` na CI).
- Novas migrações Alembic passam automaticamente por `ruff check --fix` e `ruff format` (post-write hooks).

### Changed
- Workflows Backend CI e Frontend CI podem ser executados manualmente (`workflow_dispatch`).

### Added
- Estrutura inicial do repositório (Fase 0 — Fundações).
- Backend FastAPI com endpoint `/health`, configuração por variáveis de ambiente e migração Alembic baseline (vazia).
- Frontend React + Vite + TypeScript com página placeholder.
- Workflows GitHub Actions: Backend CI, Frontend CI (lint, formatação, tipos, testes, build, Docker build,
  verificação de migrações) e Security (gitleaks, CodeQL, auditoria de dependências).
- Templates de PR e Issues, Dependabot, CODEOWNERS, definição de labels.
- Documentação: README, CLAUDE.md, arquitectura, schema, roadmap, ADRs, deploy, setup do GitHub, SECURITY.md.
