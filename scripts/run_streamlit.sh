#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT"
export DATABASE_URL="${DATABASE_URL:-postgresql://momoshield:momoshield_dev@localhost:15432/momoshield}"

port_in_use() {
  local p="$1"
  ss -tln 2>/dev/null | grep -q ":${p} " && return 0
  return 1
}

choose_port() {
  local requested="${STREAMLIT_PORT:-8501}"
  if ! port_in_use "$requested"; then
    echo "$requested"
    return
  fi
  if docker ps --format '{{.Names}}' 2>/dev/null | grep -q '^momoshield-streamlit'; then
    printf '[streamlit] Conteneur Docker sur http://localhost:8501 (image peut être ancienne).\n' >&2
    printf '[streamlit] Relance locale avec le code à jour sur le port 8502…\n' >&2
    printf '[streamlit] Rebuild Docker : docker compose --profile apps up -d --build streamlit\n' >&2
  else
    printf '[streamlit] Port %s occupé → bascule sur 8502.\n' "$requested" >&2
  fi
  if port_in_use 8502; then
    printf '[streamlit] Erreur : 8501 et 8502 sont occupés. Libérez un port ou STREAMLIT_PORT=8503 make streamlit\n' >&2
    exit 1
  fi
  echo 8502
}

PORT="$(choose_port)"
export STREAMLIT_PORT="$PORT"

exec "$ROOT/.venv/bin/streamlit" run "$ROOT/dashboards/app.py" \
  --server.address "${STREAMLIT_ADDRESS:-0.0.0.0}" \
  --server.port "$PORT" \
  --server.headless true