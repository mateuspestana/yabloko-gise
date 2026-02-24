#!/usr/bin/env bash
# Author: Matheus C. Pestana
# Executa worker e app juntos: worker em background, app em primeiro plano.
# Ao encerrar o app (Ctrl+C), o worker também é finalizado.

set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [[ ! -d ".venv" ]]; then
  echo "Erro: .venv não encontrado. Crie com: uv venv" >&2
  exit 1
fi

cleanup() {
  if [[ -n "$WORKER_PID" ]] && kill -0 "$WORKER_PID" 2>/dev/null; then
    echo "Encerrando worker (PID $WORKER_PID)..."
    kill "$WORKER_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

echo "Iniciando worker em background..."
.venv/bin/python -m worker &
WORKER_PID=$!
sleep 1
if ! kill -0 "$WORKER_PID" 2>/dev/null; then
  echo "Erro: worker não iniciou." >&2
  exit 1
fi
echo "Worker rodando (PID $WORKER_PID). Iniciando app..."
echo ""

exec .venv/bin/streamlit run app/streamlit_app.py "$@"
