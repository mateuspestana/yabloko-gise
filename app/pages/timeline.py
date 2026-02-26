# Author: Matheus C. Pestana

import streamlit as st

from app.lib.db import get_connection
from app.lib.search_ui import autocomplete_input
from app.lib.ui import render_footer
from app.lib.glossary import render_glossary

st.title("Timeline")
st.write("Linha do tempo de eventos por DSID (logins, compras, downloads, atividades).")
render_glossary(["DSID", "AMS Transactions", "AMS Updates", "iDMS", "My AppleID / iForgot", "Game Center"])

_default = st.session_state.get("global_search_term") or ""
dsid = autocomplete_input(
    "DSID (person_id)",
    placeholder="Ex.: 123456789",
    key_prefix="timeline_dsid",
    sources=[
        ("ams_transactions_account", "person_id"),
        ("ams_updates_account", "person_id"),
        ("idms_signons_account", "person_id"),
        ("my_appleid_account", "person_id"),
        ("game_center_account", "person_id"),
        ("registrations_account", "ds_id"),
    ],
    default_value=_default if _default else None,
)
if not dsid or not dsid.strip():
    st.caption("Informe um DSID.")
    render_footer()
    st.stop()

pid = dsid.strip()
try:
    conn = get_connection()
    cur = conn.cursor()
    events = []

    # AMS Transactions - create_ts
    cur.execute(
        "SELECT create_ts, 'Compra' AS tipo, content_name, source_file FROM ams_transactions_account WHERE person_id = ?",
        (pid,),
    )
    for r in cur.fetchall():
        events.append({"ts": r[0], "tipo": r[1], "detalhe": r[2], "fonte": r[3]})

    # AMS Updates - create_ts
    cur.execute(
        "SELECT create_ts, 'Download/Atualização' AS tipo, content_name, source_file FROM ams_updates_account WHERE person_id = ?",
        (pid,),
    )
    for r in cur.fetchall():
        events.append({"ts": r[0], "tipo": r[1], "detalhe": r[2], "fonte": r[3]})

    # iDMS Signons - signon_ts
    cur.execute(
        "SELECT signon_ts, 'Login' AS tipo, app_name, source_file FROM idms_signons_account WHERE person_id = ?",
        (pid,),
    )
    for r in cur.fetchall():
        events.append({"ts": r[0], "tipo": r[1], "detalhe": r[2], "fonte": r[3]})

    # My AppleID - activity_ts
    cur.execute(
        "SELECT activity_ts, 'Atividade Apple ID' AS tipo, app_name, source_file FROM my_appleid_account WHERE person_id = ?",
        (pid,),
    )
    for r in cur.fetchall():
        events.append({"ts": r[0], "tipo": r[1], "detalhe": r[2], "fonte": r[3]})

    # Game Center - create_ts
    cur.execute(
        "SELECT create_ts, 'Game Center' AS tipo, content_name, source_file FROM game_center_account WHERE person_id = ?",
        (pid,),
    )
    for r in cur.fetchall():
        events.append({"ts": r[0], "tipo": r[1], "detalhe": r[2], "fonte": r[3]})

    # Registrations - date_reg_received
    cur.execute(
        "SELECT date_reg_received, 'Registro dispositivo' AS tipo, product_description, source_file FROM registrations_account WHERE ds_id = ?",
        (pid,),
    )
    for r in cur.fetchall():
        events.append({"ts": r[0], "tipo": r[1], "detalhe": r[2], "fonte": r[3]})

    # Ordenar por ts (tratando None no final)
    events.sort(key=lambda x: (x["ts"] is None, str(x["ts"]) or ""))

    if not events:
        st.info("Nenhum evento encontrado para este DSID.")
    else:
        st.dataframe(events, width="stretch", hide_index=True)

    conn.close()
except Exception as e:
    st.error(str(e))

render_footer()
