# Author: Matheus C. Pestana
# Conexão SQLite e helpers de leitura para o app Streamlit.

import os
import sqlite3
from pathlib import Path

# Resolve path do banco: env ou default relativo ao projeto
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_DB = _PROJECT_ROOT / "data" / "yabloko.db"


def get_db_path() -> str:
    return os.environ.get("YABLOKO_DB_PATH", str(_DEFAULT_DB))


def get_connection() -> sqlite3.Connection:
    path = get_db_path()
    dirname = os.path.dirname(path)
    if dirname and not os.path.isdir(dirname):
        os.makedirs(dirname, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn
