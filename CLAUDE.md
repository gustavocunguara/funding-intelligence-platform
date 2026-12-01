# CLAUDE.md — Regras para agentes de IA neste repositório

## Fonte de verdade
- O repositório GitHub `funding-intelligence-platform` é a fonte de verdade. Não manter versões paralelas locais.
- Antes de começar: ler `README.md`, este ficheiro, `docs/DEVELOPMENT_ROADMAP.md` e as Issues abertas.

## Fluxo obrigatório
1. Partir de `develop` actualizado; criar `feature/<nome>`, `fix/<nome>` ou `hotfix/<nome>`.
2. Implementar uma alteração coerente.
3. Correr as verificações locais (ver README) — tudo verde antes de commitar.
4. Actualizar documentação afectada e `CHANGELOG.md` (secção *Unreleased*).
5. Commits em Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`, `ci:`).
6. Abrir PR para `develop` usando o template; aguardar aprovação humana.
- **Nunca** commitar directamente em `main` ou `develop`, salvo autorização expressa.
- **Nunca** fazer force push, reescrever histórico, apagar branches, mudar permissões, publicar releases
  ou fazer deploy sem autorização explícita.

## Segurança
- Nunca commitar segredos, `.env` reais, chaves, tokens ou dumps de dados. Usar `.env.example` com valores fictícios.
- Toda a configuração entra via variáveis de ambiente (`FIP_*` no backend, `VITE_*` no frontend).
  Atenção: variáveis `VITE_*` ficam públicas no bundle — nunca lá colocar segredos.
- Alterações a autenticação, autorização ou isolamento multi-tenant exigem revisão humana; não auto-aprovar.

## Multi-tenancy (regra não negociável)
- Todas as tabelas de dados de negócio têm `organization_id` NOT NULL.
- Todo o acesso a dados de negócio passa por uma camada que filtra por tenant; nunca queries sem filtro de tenant
  em endpoints de utilizador. Cada funcionalidade nova inclui testes de isolamento entre tenants.

## Backend (`backend/`)
- Python 3.12, FastAPI, SQLAlchemy 2 (estilo tipado `Mapped[...]`), Alembic.
- Estrutura: `app/api` (routers), `app/core` (config, segurança), `app/db` (base, sessão), `app/models`,
  `app/schemas`, `app/services`.
- Qualquer alteração a modelos exige migração Alembic com `downgrade` funcional; a CI corre
  `upgrade → check → downgrade → upgrade`.
- `ruff`, `mypy --strict` e `pytest` têm de passar.

## Frontend (`frontend/`)
- React 19 + TypeScript strict + Vite; testes com Vitest + Testing Library.
- `prettier`, `eslint`, `tsc` e `vitest` têm de passar.

## Documentação a manter actualizada
`README.md`, `CLAUDE.md`, `CHANGELOG.md`, `docs/ARCHITECTURE.md`, `docs/DATABASE_SCHEMA.md`,
`docs/DEVELOPMENT_ROADMAP.md`, `docs/DECISIONS.md`, `docs/DEPLOYMENT.md`. A documentação descreve o estado real do código.
