# Author: Matheus C. Pestana

import os
from pathlib import Path

import streamlit as st

from app.lib.db import get_db_path
from app.lib.ui import render_footer

_PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Tenta carregar .env para respeitar a mesma configuração do worker
try:
    from dotenv import load_dotenv

    load_dotenv(_PROJECT_ROOT / ".env")
except Exception:
    pass


def _resolve_watch_folder() -> Path:
    env_watch = os.environ.get("YABLOKO_WATCH_FOLDER")
    env_file_exists = (_PROJECT_ROOT / ".env").exists()

    if env_watch:
        watch = Path(env_watch)
        if not watch.is_absolute():
            watch = _PROJECT_ROOT / watch
        if not watch.exists():
            watch.mkdir(parents=True, exist_ok=True)
            st.info(f"Pasta de watch (YABLOKO_WATCH_FOLDER) criada: `{watch}`")
        return watch

    # Fallback: APPLE/ na raiz
    watch = _PROJECT_ROOT / "APPLE"
    if not watch.exists():
        watch.mkdir(parents=True, exist_ok=True)
        st.info(f"Pasta padrão criada: `{watch}`")
    if env_file_exists:
        st.warning(
            "Arquivo `.env` encontrado, mas `YABLOKO_WATCH_FOLDER` não está configurado. "
            f"Usando pasta padrão `{watch}`."
        )
    else:
        st.warning(
            "Arquivo `.env` não encontrado ou não carregado. "
            f"Usando pasta padrão `{watch}`."
        )
    return watch


def _run_ingestion(watch_folder: Path):
    from ingest.loader import run_ingestion

    return run_ingestion(watch_folder=watch_folder)


st.title("Ingestão")
st.write("Envie arquivos .xlsx Apple CONFIDENTIAL ou processe a pasta configurada (incluindo subpastas).")

watch_folder = _resolve_watch_folder()

uploaded = st.file_uploader("Enviar arquivo .xlsx", type=["xlsx"], label_visibility="collapsed")
if uploaded:
    dest = watch_folder / uploaded.name
    try:
        dest.write_bytes(uploaded.getvalue())
        st.success(f"Arquivo salvo em `{dest}`. Clique em **Processar** para ingerir.")
    except Exception as e:
        st.error(f"Erro ao salvar: {e}")

if st.button("Processar arquivos pendentes", type="primary"):
    with st.spinner("Processando..."):
        try:
            results = _run_ingestion(watch_folder)
            if not results:
                st.info("Nenhum arquivo novo para processar (todos já foram ingeridos).")
            else:
                for file_path, totals in results:
                    if "_error" in totals:
                        st.error(f"**{file_path}**: {totals['_error']}")
                    else:
                        total = sum(totals.values())
                        st.success(f"**{file_path}**: {total} linhas em {list(totals.keys())}")
        except Exception as e:
            st.exception(e)

st.caption(f"Pasta monitorada: `{watch_folder}` | Banco: `{get_db_path()}`")
render_footer()
