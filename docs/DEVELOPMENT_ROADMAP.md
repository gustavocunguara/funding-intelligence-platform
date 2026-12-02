# Roadmap de Desenvolvimento

## Fase 0 — Fundações *(em curso)*
- [x] Estrutura do repositório, backend e frontend esqueleto
- [x] Migração baseline e verificação de migrações na CI
- [x] CI: lint, formatação, tipos, testes, build, Docker build, segurança
- [x] Documentação base e templates
- [ ] Criar repositório GitHub, branch `develop`, protecções de branch, labels, secret scanning
- [ ] Primeira execução verde da CI no GitHub
- [ ] Confirmar decisões de stack (ADR-001 a ADR-003)

## Fase 1 — Identidade e tenants
- [x] Registo, login, sessões (cookie + JWT), Argon2, rate limit
- [x] Organizações, membros, papéis, convites
- [x] Isolamento multi-tenant + testes de isolamento
- [x] Frontend: login/registo, selecção de organização, painel, oportunidades, pipeline, equipa, admin

## Fase 2 — Funding intelligence
- [x] Modelo de oportunidades, CRUD admin, importação CSV
- [x] Perfil da organização e matching explicável
- [x] Pesquisa, filtros, pipeline, dashboard
- [ ] Ingestão automática de fontes externas
- [ ] Alertas por email

## Fase 3 — AI Gateway
- [x] AI gateway com Claude, chave via variável de ambiente
- [x] Quotas mensais e registo de tokens por tenant
- [x] Análise de adequação estruturada por oportunidade

## Fase 4 — CD e produção
- [ ] Build e publicação de imagens Docker (GHCR)
- [ ] Deploy no VPS com aprovação manual (GitHub Environments)
- [ ] Health checks, backups, rollback, monitorização
