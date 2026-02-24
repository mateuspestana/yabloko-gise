#!/usr/bin/env bash
# Author: Matheus C. Pestana
# Executa o app Streamlit (cliente) usando o venv do projeto.

set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [[ ! -d ".venv" ]]; then
  echo "Erro: .venv não encontrado. Crie com: uv venv" >&2
  exit 1
fi

exec .venv/bin/streamlit run app/streamlit_app.py "$@"
