#!/usr/bin/env bash
# Define uma nova palavra-passe para um utilizador (pedida de forma interactiva).
# Uso: ./reset-password.sh email@dominio
set -euo pipefail
cd "$(dirname "$0")"
APP_TAG="$(cat .current_tag)" docker compose -f docker-compose.prod.yml --env-file .env \
  exec backend python -m app.cli reset-password --email "${1:?email}"
