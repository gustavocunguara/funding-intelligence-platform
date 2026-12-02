# Funding Intelligence Platform

Plataforma multi-tenant de inteligência de financiamento: organizações registam-se, gerem a sua equipa e
recebem oportunidades de financiamento (grants, concursos, linhas de crédito) analisadas com apoio de IA.

> **Estado:** MVP funcional — contas e organizações multi-tenant, catálogo de oportunidades, matching explicável,
> pipeline de candidaturas, análise por IA (opcional) e aplicação web.

## Stack

| Camada | Tecnologia |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2, Alembic, Pydantic Settings |
| Base de dados | PostgreSQL 16 |
| Frontend | React 19, TypeScript, Vite, Vitest |
| Qualidade | Ruff, mypy (strict), pytest, ESLint, Prettier, Bandit, pip-audit, npm audit, gitleaks, CodeQL |
| Infra | Docker, Docker Compose, GitHub Actions; deploy futuro num VPS |

As escolhas estão justificadas em [`docs/DECISIONS.md`](docs/DECISIONS.md).

## Estrutura

```
backend/            API FastAPI (app/), migrações (alembic/), testes (tests/)
frontend/           SPA React + Vite
docs/               Arquitectura, schema, roadmap, decisões, deploy, setup do GitHub
.github/            Workflows CI, templates de PR/Issues, Dependabot, CODEOWNERS, labels
docker-compose.yml  Ambiente local (db + backend + frontend)
.env.example        Variáveis de ambiente com valores fictícios
```

## Arranque local

> **Só quer experimentar a plataforma?** Siga o guia passo a passo [docs/LOCAL_TESTING.md](docs/LOCAL_TESTING.md)
> (Docker Desktop, dados de demonstração, sem custos).

Pré-requisitos: Python 3.12+, Node 22+, PostgreSQL 16 (ou Docker).

```bash
cp .env.example .env   # editar valores locais
```

**Com Docker:**

```bash
docker compose up --build
```

**Sem Docker — backend:**

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload        # http://localhost:8000/api/docs
python -m app.cli create-superuser --email admin@exemplo.org   # administrador da plataforma
python -m app.cli reset-password --email pessoa@exemplo.org     # repor palavra-passe
python -m app.cli import-csv data/demo_opportunities.csv        # dados de demonstração
```

**Sem Docker — frontend:**

```bash
cd frontend
npm ci
npm run dev                          # http://localhost:5173 (encaminha /api para :8000)
```

## Verificações (as mesmas da CI)

Backend (`backend/`):

```bash
# testes precisam de PostgreSQL: base fip_test (ou FIP_TEST_DATABASE_URL)
ruff format --check . && ruff check . && mypy app && pytest && bandit -q -r app
```

Frontend (`frontend/`):

```bash
npm run format:check && npm run lint && npm run typecheck && npm test && npm run build
```

## Fluxo de trabalho

- `main` — estável; só recebe merges de `develop` (ou `hotfix/*`) via PR aprovado.
- `develop` — integração.
- `feature/*`, `fix/*`, `hotfix/*` — trabalho, sempre via Pull Request para `develop`.
- Commits em [Conventional Commits](https://www.conventionalcommits.org/).

Detalhes em [`CLAUDE.md`](CLAUDE.md) e [`docs/GITHUB_SETUP.md`](docs/GITHUB_SETUP.md).

## Documentação

- [Arquitectura](docs/ARCHITECTURE.md)
- [Schema da base de dados](docs/DATABASE_SCHEMA.md)
- [Roadmap](docs/DEVELOPMENT_ROADMAP.md)
- [Decisões (ADR)](docs/DECISIONS.md)
- [Testar localmente (sem custos)](docs/LOCAL_TESTING.md)
- [Deploy](docs/DEPLOYMENT.md)
- [Configuração do repositório GitHub](docs/GITHUB_SETUP.md)
- [Segurança](SECURITY.md) · [Changelog](CHANGELOG.md)
