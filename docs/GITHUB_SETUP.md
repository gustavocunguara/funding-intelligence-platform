# Configuração do Repositório GitHub

Passos únicos para criar e proteger o repositório. Requer [GitHub CLI](https://cli.github.com/) autenticado (`gh auth login`).

## 1. Criar o repositório (privado) e fazer o primeiro push

A partir da pasta do projecto (com o histórico git inicial já criado):

```bash
gh repo create funding-intelligence-platform --private --source=. --remote=origin
git push -u origin main
git push -u origin develop
```

## 2. Branch por omissão para PRs
Definir `develop` como branch por omissão facilita os PRs de features (opcional; `main` continua a ser a estável):

```bash
gh repo edit --default-branch develop
```

## 3. Labels

```bash
./scripts/setup-github-labels.sh
```

## 4. Protecção de branches (Settings → Rules → Rulesets, ou Branches)
Para `main` e `develop`:
- Exigir Pull Request antes do merge, com **1 aprovação** e revisão de Code Owners.
- Exigir que os status checks passem: `Backend CI / Lint, format, types, tests`,
  `Backend CI / Migrations (PostgreSQL)`, `Frontend CI / Lint, format, types, tests, build`,
  `Security / Secret scan (gitleaks)`.
- Exigir branch actualizada antes do merge.
- Bloquear force push e eliminação.
- (main) Exigir histórico linear.

> Nota: os checks de backend/frontend só correm quando há alterações nessas pastas (filtros `paths`).
> Se os tornar obrigatórios, PRs só de docs ficam bloqueados — nesse caso marque como obrigatório apenas o `Security`
> ou remova os filtros `paths`.

## 5. Segurança (Settings → Code security)
- Activar **Dependabot alerts** e **Dependabot security updates**.
- Activar **Secret scanning** e **Push protection**.
- Activar **Private vulnerability reporting**.
- CodeQL já corre via `.github/workflows/security.yml`.

## 6. Secrets e Environments
- Settings → Secrets and variables → Actions: só quando necessários (Fase 3/4), ex.: `ANTHROPIC_API_KEY`,
  `VPS_SSH_KEY`, `VPS_HOST`.
- Settings → Environments → `production` com *Required reviewers* (Fase 4).

## 7. Executar a CI manualmente
Actions → *Backend CI* / *Frontend CI* → *Run workflow* (útil após alterações fora das pastas filtradas).

## 8. Validar
Abrir um PR de teste a partir de `feature/...` para `develop` e confirmar que todos os workflows ficam verdes.
