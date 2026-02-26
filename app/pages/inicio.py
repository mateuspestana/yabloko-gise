# Author: Matheus C. Pestana

import streamlit as st

from app.lib.db import get_connection, get_db_path
from app.lib.ui import render_footer

st.title("Yabloko 🍎")
st.write("Dashboard do sistema de análise investigativa de metadados Apple.")

try:
    conn = get_connection()
    cur = conn.cursor()

    # Quantidade de arquivos processados (um arquivo pode ter várias contas/tabelas)
    try:
        cur.execute("SELECT COUNT(*) FROM ingestion_log")
        n_arquivos = cur.fetchone()[0]
    except Exception:
        n_arquivos = 0
    st.metric("Arquivos processados", n_arquivos)

    # Totais por tabela (apenas tabelas de dados, não ingestion_log)
    tables = [
        "gcrm_account", "registrations_account", "ams_subscriber_account",
        "ams_transactions_account", "ams_updates_account", "itunes_match_account",
        "idms_signons_account", "my_appleid_account", "game_center_account", "account_key",
        "gcrm_device", "registrations_device", "ams_subscriber_device", "device_key",
    ]
    total_geral = 0
    cols = st.columns(4)
    for i, table in enumerate(tables):
        try:
            cur.execute(f"SELECT COUNT(*) FROM {table}")
            n = cur.fetchone()[0]
            total_geral += n
        except Exception:
            n = 0
        with cols[i % 4]:
            st.metric(table.replace("_", " ").title(), n)

    st.metric("Total de registros", total_geral)

    # Últimas ingestões
    st.subheader("Últimas ingestões")
    cur.execute(
        "SELECT file_path, model_type, ingested_at FROM ingestion_log ORDER BY ingested_at DESC LIMIT 10"
    )
    rows = cur.fetchall()
    if rows:
        for r in rows:
            st.caption(f"**{r[0]}** — {r[1]} — {r[2]}")
    else:
        st.caption("Nenhuma ingestão registrada. Use a página **Ingestão** para processar arquivos.")

    conn.close()
except Exception as e:
    st.warning(f"Banco não inicializado ou indisponível: {e}")
    st.caption(f"Path: `{get_db_path()}`. Execute uma ingestão para criar o banco.")

render_footer()
