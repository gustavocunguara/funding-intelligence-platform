#!/usr/bin/env bash
# Cria (ou promove) o administrador da plataforma. Uso: ./create-superuser.sh email@dominio
set -euo pipefail
cd "$(dirname "$0")"
APP_TAG="$(cat .current_tag)" docker compose -f docker-compose.prod.yml --env-file .env \
  exec backend python -m app.cli create-superuser --email "${1:?email}"
