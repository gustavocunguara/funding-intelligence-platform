#!/usr/bin/env bash
# Cria/actualiza as labels definidas em .github/labels.json no repositório actual.
# Requer: gh autenticado e python3.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -c 'import json;[print(l["name"]+"\t"+l["color"]+"\t"+l["description"]) for l in json.load(open(".github/labels.json"))]' |
while IFS=$'\t' read -r name color desc; do
  gh label create "$name" --color "$color" --description "$desc" --force
done
