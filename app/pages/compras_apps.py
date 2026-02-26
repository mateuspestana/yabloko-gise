# Author: Matheus C. Pestana

import streamlit as st

from app.lib.db import get_connection
from app.lib.search_ui import autocomplete_input
from app.lib.ui import render_footer, render_cards
from app.lib.glossary import render_glossary

st.title("Compras e apps")
st.write("Histórico de compras (AMS Transactions) e downloads/atualizações (AMS Updates, iTunes Match) por DSID.")
render_glossary(["DSID", "AMS Transactions", "AMS Updates", "iTunes Match", "ADAM ID", "content_group", "global_unique_id", "ip_addr_txt"])

_default = st.session_state.get("global_search_term") or ""
dsid = autocomplete_input(
    "DSID",
    placeholder="Ex.: 123456789",
    key_prefix="compras_dsid",
    sources=[
        ("ams_transactions_account", "person_id"),
        ("ams_updates_account", "person_id"),
        ("itunes_match_account", "person_id"),
    ],
    default_value=_default if _default else None,
)
if not dsid or not dsid.strip():
    st.caption("Informe um DSID.")
    render_footer()
    st.stop()

pid = dsid.strip()
modo = st.radio("Visualização", ["Tabela", "Cards"], horizontal=True)
try:
    conn = get_connection()
    cur = conn.cursor()

    st.subheader("Compras (AMS Transactions)")
    cur.execute(
        """SELECT create_ts, content_name, content_group, adam_id, actl_price_amt, store_front_name, ip_addr_txt, global_unique_id
           FROM ams_transactions_account WHERE person_id = ? ORDER BY create_ts DESC LIMIT 200""",
        (pid,),
    )
    rows = cur.fetchall()
    if rows:
        compras = [
            {
                "Data": r[0],
                "Conteúdo": r[1],
                "Categoria": r[2],
                "Adam ID": r[3],
                "Preço": r[4],
                "Loja": r[5],
                "IP": r[6],
                "GUID": r[7],
            }
            for r in rows
        ]
        if modo == "Tabela":
            st.dataframe(compras, width="stretch", hide_index=True)
        else:
            render_cards(compras, cols=3, max_items=30)
            with st.expander("Ver tabela completa (compras)"):
                st.dataframe(compras, width="stretch", hide_index=True)
    else:
        st.caption("Nenhuma compra encontrada.")

    st.subheader("Downloads/Atualizações (AMS Updates)")
    cur.execute(
        """SELECT create_ts, content_name, adam_id, store_front_name, ip_addr_txt, global_unique_id
           FROM ams_updates_account WHERE person_id = ? ORDER BY create_ts DESC LIMIT 200""",
        (pid,),
    )
    rows = cur.fetchall()
    if rows:
        updates = [
            {
                "Data": r[0],
                "Conteúdo": r[1],
                "Adam ID": r[2],
                "Loja": r[3],
                "IP": r[4],
                "GUID": r[5],
            }
            for r in rows
        ]
        if modo == "Tabela":
            st.dataframe(updates, width="stretch", hide_index=True)
        else:
            render_cards(updates, cols=3, max_items=30)
            with st.expander("Ver tabela completa (downloads/atualizações)"):
                st.dataframe(updates, width="stretch", hide_index=True)
    else:
        st.caption("Nenhum registro de update.")

    st.subheader("iTunes Match")
    cur.execute(
        """SELECT create_ts, content_name, ip_addr_txt, global_unique_id FROM itunes_match_account WHERE person_id = ? ORDER BY create_ts DESC LIMIT 100""",
        (pid,),
    )
    rows = cur.fetchall()
    if rows:
        itunes = [
            {
                "Data": r[0],
                "Conteúdo": r[1],
                "IP": r[2],
                "GUID": r[3],
            }
            for r in rows
        ]
        if modo == "Tabela":
            st.dataframe(itunes, width="stretch", hide_index=True)
        else:
            render_cards(itunes, cols=3, max_items=30)
            with st.expander("Ver tabela completa (iTunes Match)"):
                st.dataframe(itunes, width="stretch", hide_index=True)
    else:
        st.caption("Nenhum dado iTunes Match.")

    conn.close()
except Exception as e:
    st.error(str(e))

render_footer()
