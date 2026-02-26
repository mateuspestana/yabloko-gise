# Author: Matheus C. Pestana

import streamlit as st

from app.lib.db import get_connection
from app.lib.ui import render_footer, render_device_cards, render_cards
from app.lib.glossary import render_glossary
from app.lib.search_ui import autocomplete_input

st.title("Mapa de dispositivos")
st.write("Dispositivos vinculados a um DSID (GCRM, Registrations, uso em transações e logins).")
render_glossary(["DSID", "GCRM", "Registrations", "GUID", "global_unique_id", "login_machine_guid_nr"])

_default = st.session_state.get("global_search_term") or ""
dsid = autocomplete_input(
    "DSID",
    placeholder="Ex.: 123456789",
    key_prefix="mapa_disp_dsid",
    sources=[
        ("gcrm_account", "dsid"),
        ("registrations_account", "ds_id"),
        ("idms_signons_account", "person_id"),
        ("ams_transactions_account", "person_id"),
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

    st.subheader("GCRM Account (dispositivos da conta)")
    cur.execute(
        "SELECT serial_number, marketing_part_number, imei_number, purchase_date, product_description, customer_name FROM gcrm_account WHERE dsid = ?",
        (pid,),
    )
    rows = cur.fetchall()
    if rows:
        cols = [c[0] for c in cur.description]
        devices = [dict(zip(cols, r)) for r in rows]
        render_device_cards(devices, cols=3, max_items=30)
        with st.expander("Ver tabela completa (GCRM Account)"):
            st.dataframe(devices, width="stretch", hide_index=True)
    else:
        st.caption("Nenhum dispositivo no GCRM para este DSID.")

    st.subheader("Registrations (por ds_id)")
    cur.execute(
        "SELECT serial_number, product_description, purchase_date, first_name, last_name, email_address, date_reg_received FROM registrations_account WHERE ds_id = ?",
        (pid,),
    )
    rows = cur.fetchall()
    if rows:
        cols = [c[0] for c in cur.description]
        regs = [dict(zip(cols, r)) for r in rows]
        render_device_cards(regs, cols=3, max_items=30)
        with st.expander("Ver tabela completa (Registrations)"):
            st.dataframe(regs, width="stretch", hide_index=True)

        # Por dispositivo: outros DSIDs associados ao mesmo serial (Registrations)
        serials = list({r["serial_number"] for r in regs if r.get("serial_number")})
        outros_por_serial = []
        for serial in serials:
            cur.execute(
                """SELECT ds_id, first_name, last_name, email_address, date_reg_received
                   FROM registrations_account WHERE serial_number = ? ORDER BY date_reg_received""",
                (serial,),
            )
            all_regs = cur.fetchall()
            dsids_nesse_serial = [str(r[0]) for r in all_regs if r[0]]
            if len(set(dsids_nesse_serial)) < 2:
                continue
            for r in all_regs:
                ds_id, first, last, email, date_reg = r
                outros_por_serial.append({
                    "Serial": serial,
                    "DSID": ds_id,
                    "Nome": f"{first or ''} {last or ''}".strip() or "(—)",
                    "E-mail": email or "(—)",
                    "Data registro": date_reg,
                })
        if outros_por_serial:
            st.caption("Dispositivos (Registrations) com mais de um DSID associado ao mesmo número de série.")
            st.dataframe(outros_por_serial, width="stretch", hide_index=True)

    st.subheader("GUIDs em transações (AMS)")
    cur.execute(
        """SELECT DISTINCT global_unique_id, create_ts, content_name
           FROM ams_transactions_account
           WHERE person_id = ? AND global_unique_id IS NOT NULL AND TRIM(COALESCE(global_unique_id, '')) != ''
           LIMIT 100""",
        (pid,),
    )
    rows = cur.fetchall()
    guid_rows = [
        {"GUID": r[0], "Última transação": r[1], "Conteúdo": r[2]}
        for r in (rows or [])
        if r[0] is not None and str(r[0]).strip()
    ]
    if guid_rows:
        render_cards(
            guid_rows,
            cols=4,
            max_items=24,
            header_key="Conteúdo",
            subheader_key="GUID",
        )
        with st.expander("Ver tabela completa (GUIDs em transações)"):
            st.dataframe(guid_rows, width="stretch", hide_index=True)
    elif rows:
        st.caption("Nenhum GUID válido em transações para este DSID (valores em branco ignorados).")

    st.subheader("GUIDs em logins (iDMS)")
    cur.execute(
        """SELECT DISTINCT login_machine_guid_nr, signon_ts, app_name
           FROM idms_signons_account
           WHERE person_id = ? AND login_machine_guid_nr IS NOT NULL AND TRIM(COALESCE(login_machine_guid_nr, '')) != ''
           LIMIT 100""",
        (pid,),
    )
    rows = cur.fetchall()
    login_rows = [
        {"GUID login": r[0], "Data": r[1], "App": r[2]}
        for r in (rows or [])
        if r[0] is not None and str(r[0]).strip()
    ]
    if login_rows:
        render_cards(
            login_rows,
            cols=4,
            max_items=24,
            header_key="App",
            subheader_key="GUID login",
        )
        with st.expander("Ver tabela completa (GUIDs em logins)"):
            st.dataframe(login_rows, width="stretch", hide_index=True)
    elif rows:
        st.caption("Nenhum GUID de login válido para este DSID (valores em branco ignorados).")

    conn.close()
except Exception as e:
    st.error(str(e))

render_footer()
