# Deploy

> Estado: **não existe deploy**. Apenas CI. CD será preparado na Fase 4 e exige aprovação explícita.

## Local
Ver README (`docker compose up --build`).

## Plano para produção (VPS) — Fase 4
1. **Build** de imagens `backend` e `frontend` na CI a partir de `main` (tag = SHA + versão SemVer).
2. **Publicação** no GitHub Container Registry (GHCR).
3. **Deploy** via workflow com `environment: production` (aprovação manual obrigatória nas regras do Environment):
   SSH para o VPS com chave guardada em GitHub Secrets → `docker compose pull` → `alembic upgrade head` → `up -d`.
4. **Health check** a `/health`; falha → rollback automático para a tag anterior.
5. **Rollback** manual: re-deploy da tag anterior. Migrações destrutivas exigem plano de rollback próprio e backup prévio.
6. **Reverse proxy** com TLS (Caddy ou Nginx + Let's Encrypt).
7. **Backups** diários do PostgreSQL fora do VPS.

## Segredos
Produção: ficheiro `.env` só no VPS (permissões 600) e/ou GitHub Environment secrets. Nunca no repositório.
