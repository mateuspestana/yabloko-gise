# Author: Matheus C. Pestana

import streamlit as st

from app.lib.db import get_connection
from app.lib.search_ui import autocomplete_input
from app.lib.ui import render_footer

st.title("Busca")
st.write("Busca livre por DSID, e-mail, serial, IMEI, GUID ou IP.")

_default = st.session_state.get("global_search_term") or ""
q = autocomplete_input(
    "Termo de busca",
    placeholder="DSID, e-mail, serial, IMEI, GUID ou IP",
    key_prefix="busca_termo",
    sources=[
        ("gcrm_account", "dsid"),
        ("gcrm_account", "email_address"),
        ("gcrm_account", "serial_number"),
        ("gcrm_account", "imei_number"),
        ("gcrm_device", "serial_number"),
        ("gcrm_device", "dsid"),
        ("registrations_account", "serial_number"),
        ("ams_subscriber_account", "person_id"),
        ("ams_subscriber_account", "email_addr_txt"),
        ("ams_transactions_account", "global_unique_id"),
        ("ams_transactions_account", "ip_addr_txt"),
        ("idms_signons_account", "login_machine_ip_addr_txt"),
        ("ams_subscriber_device", "guid_name"),
    ],
    default_value=_default if _default else None,
)
if not q or len(q.strip()) < 2:
    st.caption("Digite ao menos 2 caracteres para buscar.")
    render_footer()
    st.stop()

term = f"%{q.strip()}%"
try:
    conn = get_connection()
    cur = conn.cursor()
    results_found = False

    # Tabelas e colunas onde buscar (coluna, tabela, rótulo)
    searches = [
        ("dsid", "gcrm_account", "GCRM Account"),
        ("email_address", "gcrm_account", "GCRM Account"),
        ("person_id", "ams_subscriber_account", "AMS Subscriber"),
        ("email_addr_txt", "ams_subscriber_account", "AMS Subscriber"),
        ("person_id", "ams_transactions_account", "AMS Transactions"),
        ("person_id", "idms_signons_account", "iDMS Signons"),
        ("serial_number", "gcrm_account", "GCRM Account"),
        ("serial_number", "registrations_account", "Registrations"),
        ("global_unique_id", "ams_transactions_account", "AMS Transactions"),
        ("imei_number", "gcrm_account", "GCRM Account"),
        ("ip_addr_txt", "ams_transactions_account", "AMS Transactions"),
        ("login_machine_ip_addr_txt", "idms_signons_account", "iDMS Signons"),
        ("serial_number", "gcrm_device", "GCRM Device"),
        ("dsid", "gcrm_device", "GCRM Device"),
        ("guid_name", "ams_subscriber_device", "AMS Subscriber Device"),
    ]
    seen = set()
    for col, table, label in searches:
        try:
            cur.execute(
                f'SELECT * FROM {table} WHERE "{col}" LIKE ? LIMIT 5',
                (term,),
            )
            rows = cur.fetchall()
            if rows:
                results_found = True
                st.subheader(label)
                cols = [c[0] for c in cur.description]
                st.dataframe([dict(zip(cols, r)) for r in rows], width="stretch", hide_index=True)
        except Exception as e:
            if table not in seen:
                st.caption(f"Tabela {table}: {e}")
                seen.add(table)

    if not results_found:
        st.info("Nenhum resultado encontrado para esse termo.")

    conn.close()
except Exception as e:
    st.error(str(e))

render_footer()
