#!/usr/bin/env bash
# Deploy de uma versão (tag de imagem = SHA do commit) com health check e rollback automático.
# Uso (no VPS, em /opt/fip):  ./deploy.sh <tag>
set -euo pipefail
cd "$(dirname "$0")"

TAG="${1:?uso: deploy.sh <tag>}"
COMPOSE=(docker compose -f docker-compose.prod.yml --env-file .env)
CURRENT_FILE=.current_tag
PREVIOUS="$(cat "$CURRENT_FILE" 2>/dev/null || true)"

up() {
  APP_TAG="$1" "${COMPOSE[@]}" pull backend frontend
  APP_TAG="$1" "${COMPOSE[@]}" up -d --remove-orphans
}

healthy() {
  local domain
  domain="$(grep -E '^DOMAIN=' .env | cut -d= -f2-)"
  for _ in $(seq 1 30); do
    if curl -fsS --max-time 5 "https://${domain}/api/health" | grep -q '"ok"'; then
      return 0
    fi
    sleep 5
  done
  return 1
}

echo "==> Backup antes do deploy"
./backup.sh || echo "AVISO: backup falhou (primeiro deploy?)"

echo "==> A instalar versão ${TAG}"
up "$TAG"

if healthy; then
  echo "$TAG" > "$CURRENT_FILE"
  echo "==> OK: versão ${TAG} activa"
  docker image prune -f >/dev/null
  exit 0
fi

echo "ERRO: health check falhou para ${TAG}"
if [[ -n "$PREVIOUS" ]]; then
  echo "==> Rollback para ${PREVIOUS}"
  echo "    Nota: migrações de BD não são revertidas automaticamente; ver docs/DEPLOYMENT.md"
  up "$PREVIOUS"
  healthy && echo "==> Rollback concluído" || echo "ERRO: rollback também falhou"
fi
exit 1
