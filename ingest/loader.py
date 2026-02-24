# Author: Matheus C. Pestana
# Carrega arquivos .xlsx Apple CONFIDENTIAL para o SQLite.

import re
import sqlite3
from functools import lru_cache
from pathlib import Path

import pandas as pd
from geoip import geolite2

from ingest.models import get_model_type, get_table_for_sheet, is_data_file
from ingest.schema import ensure_schema, get_db_path


# Hints para detectar a linha de cabeçalho real em cada aba
HEADER_HINTS: dict[str, list[str]] = {
    # Modelos por conta
    "GCRM_Account": ["serial number", "marketing part number"],
    "Registrations_Account": ["serial number", "ethernet address", "date reg received"],
    "AMS Subscriber_Account": ["person_id", "signup_ts", "email_addr_txt"],
    "AMS Transactions_Account": ["purch_line_item_id", "global_unique_id", "store_front_name"],
    "AMS Updates_Account": ["purch_line_item_id", "global_unique_id", "store_front_name"],
    "iTunes Match_Account": ["global_unique_id", "store_front_name", "create_ts"],
    "iDMS Signons_Account": ["signon_ts", "person_id", "login_machine_ip_addr_txt"],
    "My AppleID and iForgot_Account": ["activity_ts", "ac_name", "client_ip_nr"],
    "Game Center_Account": ["unique_device_id", "create_ts", "ip_address_txt"],
    "Account Key": ["person id", "dsid"],
    # Modelo Cadastro (por dispositivo)
    "GCRM_Device": ["serial number", "imei number", "mac address"],
    "Registrations_Device": ["serial number", "ethernet address", "date reg received"],
    "AMS Subscriber_Device": ["guid_name", "person_id", "email_addr_txt"],
    "Device Key": ["serial_nr", "imei", "guid"],
}

# Colunas que contém IP nos diversos modelos
IP_COLUMNS = {
    "ip_addr_txt",
    "login_machine_ip_addr_txt",
    "client_ip_nr",
    "ip_address_txt",
    "billing_profile_create_ip",
}


def _normalize_column_name(name: str) -> str:
    """Converte cabeçalho do Excel para snake_case (ex.: 'serial number' -> 'serial_number')."""
    if not name or not isinstance(name, str):
        return ""
    s = name.strip().lower()
    s = re.sub(r"[\s\-/]+", "_", s)
    s = re.sub(r"_+", "_", s).strip("_")
    return s


def _detect_header_row(xl: pd.ExcelFile, sheet_name: str) -> int:
    """
    Detecta a linha de cabeçalho real na aba.

    Os arquivos Apple trazem várias linhas de texto (Apple Confidential, descrições, etc.)
    antes da linha que contém de fato os nomes das colunas. Esta função tenta achar
    essa linha olhando apenas as ~40 primeiras linhas.
    """
    try:
        df_head = pd.read_excel(xl, sheet_name=sheet_name, header=None, nrows=40)
    except Exception:
        return 0

    hints = [h.lower() for h in HEADER_HINTS.get(sheet_name, [])]

    # 1) Tentar bater todos os hints conhecidos
    if hints:
        for idx, row in df_head.iterrows():
            row_vals = [
                str(v).strip().lower()
                for v in row
                if isinstance(v, str) and v and str(v).strip()
            ]
            if row_vals and all(h in row_vals for h in hints):
                return idx

    # 2) Fallback: primeira linha com vários textos "normais" (não apenas cabeçalhos genéricos)
    IGNORE = {
        "apple confidential",
        "gcrm data",
        "installed product details related to dsid",
        "dsid: see accounts key",
        "period: ",
        "timezone: gmt",
        "device registration",
        "apple media services data",
        "itunes match data",
        "idms data",
        "my apple id and iforgot",
        "game center logs related to dsid",
        "account key",
        " ",
    }
    for idx, row in df_head.iterrows():
        row_vals = [
            str(v).strip().lower()
            for v in row
            if isinstance(v, str) and v and str(v).strip()
        ]
        if not row_vals:
            continue
        if all(v in IGNORE for v in row_vals):
            continue
        if len(row_vals) >= 3:
            return idx

    return 0


def _get_table_columns(conn: sqlite3.Connection, table: str) -> set[str]:
    """Retorna o conjunto de colunas da tabela (exceto id)."""
    cur = conn.execute(f"PRAGMA table_info({table})")
    return {row[1] for row in cur.fetchall() if row[1] != "id"}


@lru_cache(maxsize=4096)
def _geo_lookup_ip(ip: str) -> tuple[str | None, str | None, str | None, float | None, float | None]:
    """Faz lookup de um IP (v4/v6) usando GeoLite2 e devolve (country, continent, timezone, lat, lon)."""
    if not ip:
        return (None, None, None, None, None)
    try:
        match = geolite2.lookup(ip)
    except Exception:
        match = None
    if match is None:
        return (None, None, None, None, None)
    country, continent, tz, loc = match.country, match.continent, match.timezone, match.location
    lat, lon = (None, None)
    if isinstance(loc, (tuple, list)) and len(loc) == 2:
        lat, lon = float(loc[0]), float(loc[1])
    return (country, continent, tz, lat, lon)


def _upsert_ip_geo(conn: sqlite3.Connection, ip: str) -> None:
    """Garante que o IP exista em ip_geo com os dados de geolocalização."""
    if not ip:
        return
    country, continent, tz, lat, lon = _geo_lookup_ip(ip)
    # Se não houver dados (match None), ainda assim registramos o IP com campos nulos
    conn.execute(
        """
        INSERT OR REPLACE INTO ip_geo (ip, country, continent, timezone, lat, lon)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (ip, country, continent, tz, lat, lon),
    )


def _insert_dataframe(
    conn: sqlite3.Connection,
    table: str,
    df: pd.DataFrame,
    source_file: str,
    source_model: str,
) -> int:
    """Insere o DataFrame na tabela; só usa colunas que existem na tabela. Retorna número de linhas."""
    if df.empty:
        return 0
    allowed = _get_table_columns(conn, table)
    # Normalizar colunas do DataFrame para snake_case
    df = df.rename(columns=lambda c: _normalize_column_name(str(c)))
    # Garantir source_file e source_model
    df["source_file"] = source_file
    df["source_model"] = source_model
    # Escolher apenas colunas que existem na tabela
    cols = [c for c in df.columns if c in allowed]
    if not cols:
        return 0
    df = df[cols].copy()

    # Converter NaN para None e normalizar tipos (Timestamp -> string ISO)
    df = df.where(pd.notnull(df), None)

    def _coerce(v: object) -> object:
        # Pandas / numpy timestamps
        if hasattr(pd, "Timestamp") and isinstance(v, pd.Timestamp):
            if pd.isna(v):
                return None
            # Armazenar em ISO 8601 (UTC/local conforme origem)
            return v.isoformat()
        return v

    df = df.applymap(_coerce)

    # Antes de inserir, extrair IPs das colunas relevantes e alimentar ip_geo
    ip_cols = [c for c in df.columns if c in IP_COLUMNS]
    if ip_cols:
        # Usar set para evitar upserts redundantes demais
        ips: set[str] = set()
        for col in ip_cols:
            for v in df[col]:
                if isinstance(v, str) and v.strip():
                    ips.add(v.strip())
        for ip in ips:
            _upsert_ip_geo(conn, ip)

    conn.executemany(
        f"INSERT INTO {table} ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
        df.to_numpy().tolist(),
    )
    return len(df)


def load_file(
    conn: sqlite3.Connection,
    file_path: str | Path,
    *,
    source_label: str | None = None,
) -> dict[str, int]:
    """
    Processa um arquivo .xlsx e insere nas tabelas correspondentes.
    Retorna dict tabela -> quantidade de linhas inseridas.
    """
    path = Path(file_path)
    if not path.suffix.lower() == ".xlsx":
        raise ValueError(f"Arquivo não é .xlsx: {path}")
    if not path.exists():
        raise FileNotFoundError(str(path))

    filename = path.name
    if not is_data_file(filename):
        raise ValueError(f"Arquivo não é um modelo de dados Apple CONFIDENTIAL: {filename}")

    ensure_schema(conn)
    model_type = get_model_type(filename)
    source_file = source_label or path.name
    totals: dict[str, int] = {}

    xl = pd.ExcelFile(path, engine="openpyxl")
    for sheet_name in xl.sheet_names:
        table = get_table_for_sheet(sheet_name)
        if not table:
            continue
        try:
            header_row = _detect_header_row(xl, sheet_name)
            df = pd.read_excel(xl, sheet_name=sheet_name, header=header_row)
        except Exception:
            continue
        if df.empty or len(df.columns) == 0:
            continue
        # Remover linhas totalmente vazias
        df = df.dropna(how="all").reset_index(drop=True)
        if df.empty:
            continue
        n = _insert_dataframe(conn, table, df, source_file, model_type)
        totals[table] = totals.get(table, 0) + n

    # Registrar na ingestion_log
    conn.execute(
        "INSERT INTO ingestion_log (file_path, model_type) VALUES (?, ?)",
        (source_file, model_type),
    )
    conn.commit()
    return totals


def get_ingested_files(conn: sqlite3.Connection) -> set[str]:
    """Retorna o conjunto de nomes de arquivos já registrados em ingestion_log."""
    cur = conn.execute("SELECT file_path FROM ingestion_log")
    return {row[0] for row in cur.fetchall()}


def load_directory(
    conn: sqlite3.Connection,
    directory: str | Path,
    *,
    skip_ingested: bool = True,
) -> list[tuple[str, dict[str, int]]]:
    """
    Processa todos os arquivos .xlsx válidos no diretório.
    Se skip_ingested=True, não reprocessa arquivos já em ingestion_log.
    Retorna lista de (file_path, {tabela: linhas}).
    """
    directory = Path(directory)
    if not directory.is_dir():
        raise NotADirectoryError(str(directory))

    ensure_schema(conn)
    ingested = get_ingested_files(conn) if skip_ingested else set()
    results: list[tuple[str, dict[str, int]]] = []
    # varrer diretório e subdiretórios (rglob)
    for path in sorted(directory.rglob("*.xlsx")):
        if not is_data_file(path.name):
            continue
        if path.name in ingested:
            continue
        try:
            totals = load_file(conn, path)
            results.append((path.name, totals))
        except Exception as e:
            results.append((path.name, {"_error": str(e)}))
    return results


def run_ingestion(
    db_path: str | None = None,
    watch_folder: str | Path | None = None,
    skip_ingested: bool = True,
) -> list[tuple[str, dict[str, int]]]:
    """
    Abre conexão com o banco, garante schema e processa a pasta configurada.
    watch_folder: usa YABLOKO_WATCH_FOLDER do .env ou pasta APPLE do projeto.
    skip_ingested: se True, não reprocessa arquivos já em ingestion_log.
    Retorna lista de (arquivo, totais por tabela).
    """
    import os
    path = db_path or get_db_path()
    if watch_folder is None:
        watch_folder = os.environ.get("YABLOKO_WATCH_FOLDER")
    if not watch_folder:
        watch_folder = Path(__file__).resolve().parents[1] / "APPLE"
    watch_folder = Path(watch_folder)
    conn = sqlite3.connect(path)
    try:
        return load_directory(conn, watch_folder, skip_ingested=skip_ingested)
    finally:
        conn.close()
