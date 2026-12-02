#!/usr/bin/env bash
# Backup comprimido da base de dados; mantém os últimos 14 dias.
# Agendar no VPS:  0 3 * * *  /opt/fip/backup.sh >> /opt/fip/backups/backup.log 2>&1
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p backups
set -a; source .env; set +a
FILE="backups/fip-$(date +%Y%m%d-%H%M%S).sql.gz"
APP_TAG="$(cat .current_tag 2>/dev/null || echo latest)" \
  docker compose -f docker-compose.prod.yml --env-file .env exec -T db \
  pg_dump -U "${POSTGRES_USER:-fip}" "${POSTGRES_DB:-fip}" | gzip > "$FILE"
find backups -name 'fip-*.sql.gz' -mtime +14 -delete
echo "Backup: $FILE"
# Recomendado: copiar backups/ para fora do VPS (ex.: rclone para armazenamento externo).
