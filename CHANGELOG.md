# Changelog

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-PT/1.1.0/); versões em [SemVer](https://semver.org/).

## [Unreleased]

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
