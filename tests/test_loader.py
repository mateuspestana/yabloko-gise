# Author: Matheus C. Pestana

import sqlite3
from pathlib import Path

import pandas as pd
import pytest

from ingest.loader import (
    _normalize_column_name,
    get_ingested_files,
    load_file,
    load_directory,
)
from ingest.schema import ensure_schema, get_db_path


def test_normalize_column_name():
    assert _normalize_column_name("serial number") == "serial_number"
    assert _normalize_column_name("Person ID") == "person_id"
    assert _normalize_column_name("ds id") == "ds_id"
    assert _normalize_column_name("SERIAL_NR") == "serial_nr"
    assert _normalize_column_name("") == ""


def test_load_file_raises_for_non_xlsx(tmp_db, tmp_dir):
    (tmp_dir / "foo.txt").write_text("x")
    conn = sqlite3.connect(tmp_db)
    ensure_schema(conn)
    with pytest.raises(ValueError, match="não é .xlsx"):
        load_file(conn, tmp_dir / "foo.txt")
    conn.close()


def test_load_file_raises_for_non_data_file(tmp_db, tmp_dir):
    # Criar um xlsx mínimo que não é APPLE_CONFIDENTIAL
    path = tmp_dir / "Data_Guide.xlsx"
    pd.DataFrame({"A": [1]}).to_excel(path, index=False, engine="openpyxl")
    conn = sqlite3.connect(tmp_db)
    ensure_schema(conn)
    with pytest.raises(ValueError, match="não é um modelo de dados"):
        load_file(conn, path)
    conn.close()


def test_get_ingested_files_empty(tmp_db):
    conn = sqlite3.connect(tmp_db)
    ensure_schema(conn)
    assert get_ingested_files(conn) == set()
    conn.close()


def test_get_ingested_files_after_log(tmp_db):
    conn = sqlite3.connect(tmp_db)
    ensure_schema(conn)
    conn.execute(
        "INSERT INTO ingestion_log (file_path, model_type) VALUES (?, ?)",
        ("test.xlsx", "general"),
    )
    conn.commit()
    assert get_ingested_files(conn) == {"test.xlsx"}
    conn.close()
