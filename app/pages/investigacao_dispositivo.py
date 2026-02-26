# Author: Matheus C. Pestana

import streamlit as st

from app.lib.db import get_connection
from app.lib.search_ui import autocomplete_input
from app.lib.ui import render_footer

st.title("Investigação por dispositivo")
st.write("Titular e histórico por número de série, IMEI ou GUID (modelo Cadastro).")

_default = st.session_state.get("global_search_term") or ""
ident = autocomplete_input(
    "Serial number, IMEI ou GUID",
    placeholder="Ex.: serial, IMEI ou GUID",
    key_prefix="invest_disp_ident",
    sources=[
        ("gcrm_device", "serial_number"),
        ("gcrm_device", "imei_number"),
        ("ams_subscriber_device", "guid_name"),
        ("device_key", "serial_nr"),
        ("device_key", "imei"),
        ("device_key", "guid"),
    ],
    default_value=_default if _default else None,
)
if not ident or not ident.strip():
    st.caption("Informe serial, IMEI ou GUID.")
    render_footer()
    st.stop()

term = ident.strip()
like = f"%{term}%"
try:
    conn = get_connection()
    cur = conn.cursor()

    st.subheader("GCRM Device (proprietário)")
    cur.execute(
        """SELECT serial_number, dsid, apple_logon_id, email_address, customer_name, contact_name,
                  phone_number, street_address, city, state, country, purchase_date, product_description
           FROM gcrm_device WHERE serial_number = ? OR imei_number = ? OR imei_number LIKE ? OR dsid LIKE ? LIMIT 50""",
        (term, term, like, like),
    )
    rows = cur.fetchall()
    if rows:
        cols = [c[0] for c in cur.description]
        st.dataframe([dict(zip(cols, r)) for r in rows], width="stretch", hide_index=True)
    else:
        cur.execute(
            "SELECT * FROM gcrm_device WHERE serial_number LIKE ? OR imei_number LIKE ? LIMIT 50",
            (like, like),
        )
        rows = cur.fetchall()
        if rows:
            cols = [c[0] for c in cur.description]
            st.dataframe([dict(zip(cols, r)) for r in rows], use_container_width=True, hide_index=True)
        else:
            st.caption("Nenhum dispositivo no GCRM Device.")

    st.subheader("Registrations Device")
    cur.execute(
        "SELECT * FROM registrations_device WHERE serial_number = ? OR serial_number LIKE ? LIMIT 50",
        (term, like),
    )
    rows = cur.fetchall()
    if rows:
        cols = [c[0] for c in cur.description]
        st.dataframe([dict(zip(cols, r)) for r in rows], width="stretch", hide_index=True)

    st.subheader("AMS Subscriber Device (por GUID)")
    cur.execute(
        "SELECT * FROM ams_subscriber_device WHERE guid_name = ? OR guid_name LIKE ? OR person_id = ? LIMIT 50",
        (term, like, term),
    )
    rows = cur.fetchall()
    if rows:
        cols = [c[0] for c in cur.description]
        st.dataframe([dict(zip(cols, r)) for r in rows], width="stretch", hide_index=True)

    st.subheader("Device Key (referência)")
    cur.execute(
        "SELECT * FROM device_key WHERE serial_nr = ? OR imei = ? OR guid = ? OR serial_nr LIKE ? OR guid LIKE ? LIMIT 50",
        (term, term, term, like, like),
    )
    rows = cur.fetchall()
    if rows:
        cols = [c[0] for c in cur.description]
        st.dataframe([dict(zip(cols, r)) for r in rows], width="stretch", hide_index=True)

    conn.close()
except Exception as e:
    st.error(str(e))

render_footer()
