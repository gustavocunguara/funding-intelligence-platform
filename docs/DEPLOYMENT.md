# Deploy

Arquitectura de produção num único VPS:

```
Internet ──443──> Caddy (HTTPS automático) ──> frontend (nginx: SPA + /api) ──> backend (FastAPI) ──> PostgreSQL
```

Ficheiros em `deploy/`: `docker-compose.prod.yml`, `Caddyfile`, `deploy.sh` (deploy + health check + rollback),
`backup.sh`, `create-superuser.sh`, `reset-password.sh`, `.env.production.example`.
Pipeline: workflow **Release** (`.github/workflows/release.yml`) — em cada push para `main` constrói e publica
as imagens no GHCR (`fip-backend`, `fip-frontend`, tag = SHA) e, se activado, faz deploy **após aprovação manual**.

## 1. Preparar o VPS (uma vez)

Requisitos: Ubuntu 22.04+/Debian 12, 2 vCPU, 2–4 GB RAM, 40 GB disco; domínio com registo DNS `A` para o IP do VPS.

```bash
curl -fsSL https://get.docker.com | sh
```

```bash
sudo mkdir -p /opt/fip && sudo chown "$USER" /opt/fip
```

```bash
sudo ufw allow OpenSSH && sudo ufw allow 80,443/tcp && sudo ufw enable
```

Criar `/opt/fip/.env` a partir de `deploy/.env.production.example` com valores reais e `chmod 600 /opt/fip/.env`.

Se o repositório/pacotes forem privados, autenticar o Docker no GHCR com um token só de leitura (`read:packages`):

```bash
echo "$GHCR_READ_TOKEN" | docker login ghcr.io -u gustavocunguara --password-stdin
```

## 2. Configurar o GitHub (uma vez)

1. *Settings → Environments → New environment* `production` → **Required reviewers**: o responsável.
2. Secrets do environment `production`:
   - `VPS_HOST`, `VPS_USER`
   - `VPS_SSH_KEY` — chave privada de um utilizador de deploy (só para este fim)
   - `VPS_KNOWN_HOSTS` — saída de `ssh-keyscan <VPS_HOST>`
3. Variáveis do repositório: `DEPLOY_ENABLED=true`, `DOMAIN=<o domínio>`.

## 3. Deploy

- Automático: merge para `main` → Release constrói as imagens → o job *Deploy* espera aprovação → aprovar.
- Manual (no VPS): `cd /opt/fip && ./deploy.sh <sha-do-commit>`.

O `deploy.sh`: faz backup, puxa as imagens, arranca (o backend corre `alembic upgrade head` antes de iniciar),
verifica `https://DOMAIN/api/health` durante até 150 s e, se falhar, volta à versão anterior.

Primeiro administrador da plataforma (após o primeiro deploy):

```bash
cd /opt/fip && ./create-superuser.sh admin@dominio.org
```

Utilizador esqueceu-se da palavra-passe (ainda não há recuperação por email):

```bash
cd /opt/fip && ./reset-password.sh pessoa@dominio.org
```

## 4. Rollback

- Automático se o health check falhar.
- Manual: `./deploy.sh <sha-anterior>` (ver `/opt/fip/.current_tag` e o histórico de Releases).
- **Migrações:** o rollback de código não reverte o schema. Todas as migrações têm `downgrade`, mas reverter
  dados exige decisão humana: restaurar o backup feito antes do deploy ou correr
  `docker compose ... exec backend alembic downgrade <revisão>`.

## 5. Backups

Agendar no VPS (`crontab -e`):

```
0 3 * * * /opt/fip/backup.sh >> /opt/fip/backups/backup.log 2>&1
```

Mantém 14 dias em `/opt/fip/backups/`. **Copiar também para fora do VPS** (ex.: rclone para S3/Backblaze/Drive).
Restaurar:

```bash
gunzip -c backups/fip-AAAAMMDD-HHMMSS.sql.gz | docker compose -f docker-compose.prod.yml --env-file .env exec -T db psql -U fip fip
```

## 6. Segredos

Só em `/opt/fip/.env` (chmod 600) e nos secrets do GitHub Environment. Nunca no repositório.
Em produção o backend recusa arrancar sem `FIP_SECRET_KEY` forte e desactiva `/api/docs`.

## 7. Monitorização mínima

- `docker compose -f docker-compose.prod.yml --env-file .env ps` / `logs -f backend`.
- Monitor externo gratuito (ex.: UptimeRobot) a `https://DOMAIN/api/health`.

## Limitações conhecidas (aceitáveis para piloto)

- Um único processo de backend (rate limit de login em memória). Para escalar: Redis + vários workers.
- Sem envio de emails: convites por link copiado pelo administrador; palavras-passe repostas pelo operador
  (`reset-password.sh`).
