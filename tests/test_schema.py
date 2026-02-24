# Author: Matheus C. Pestana

import sqlite3

import pytest

from ingest.schema import ensure_schema, get_db_path


def test_get_db_path_returns_path():
    path = get_db_path()
    assert path.endswith(".db") or "yabloko" in path


def test_ensure_schema_creates_tables(tmp_db):
    conn = sqlite3.connect(tmp_db)
    ensure_schema(conn)
    cur = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    )
    tables = [r[0] for r in cur.fetchall()]
    assert "ingestion_log" in tables
    assert "gcrm_account" in tables
    assert "ams_transactions_account" in tables
    assert "gcrm_device" in tables
    assert "device_key" in tables
    conn.close()


def test_ensure_schema_idempotent(tmp_db):
    conn = sqlite3.connect(tmp_db)
    ensure_schema(conn)
    ensure_schema(conn)
    cur = conn.execute("SELECT COUNT(*) FROM ingestion_log")
    assert cur.fetchone()[0] == 0
    conn.close()
