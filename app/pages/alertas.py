# Author: Matheus C. Pestana

import streamlit as st

from app.lib.db import get_connection
from app.lib.glossary import render_glossary
from app.lib.graph_relations import build_guid_graph, summarize_guid_component
from app.lib.identity import get_identity_labels
from app.lib.ui import render_footer

st.title("Alertas e anomalias")
st.write("Logins com falha, contas deletadas (DSID/e-mail com '-'), múltiplos DSIDs no mesmo dispositivo.")
render_glossary(["DSID", "failed_signon_ind", "GUID", "gift card"])

try:
    conn = get_connection()
    cur = conn.cursor()

    st.subheader("Logins com falha (failed_signon_ind = 1)")
    cur.execute(
        """SELECT person_id, signon_ts, app_name, login_machine_ip_addr_txt, email_addr_txt
           FROM idms_signons_account WHERE failed_signon_ind = '1' ORDER BY signon_ts DESC LIMIT 100"""
    )
    rows = cur.fetchall()
    if rows:
        st.dataframe(
            [{"DSID": r[0], "Data": r[1], "App": r[2], "IP": r[3], "E-mail": r[4]} for r in rows],
            width="stretch",
            hide_index=True,
        )
    else:
        st.caption("Nenhum login com falha registrado.")

    st.subheader("Contas com DSID ou e-mail indicando deletado/desativado (contém '-')")
    cur.execute(
        "SELECT dsid, email_address, serial_number FROM gcrm_device WHERE dsid LIKE '%-%' OR email_address LIKE '%-%' LIMIT 50"
    )
    rows = cur.fetchall()
    if rows:
        st.dataframe(
            [{"DSID": r[0], "E-mail": r[1], "Serial": r[2]} for r in rows],
            width="stretch",
            hide_index=True,
        )
    else:
        cur.execute(
            "SELECT person_id, email_addr_txt FROM ams_subscriber_device WHERE person_id LIKE '%-%' OR email_addr_txt LIKE '%-%' LIMIT 50"
        )
        rows = cur.fetchall()
        if rows:
            st.dataframe(
                [{"Person ID": r[0], "E-mail": r[1]} for r in rows],
                width="stretch",
                hide_index=True,
            )
        else:
            st.caption("Nenhum registro com indicador de conta deletada.")

    st.subheader("Múltiplos DSIDs no mesmo dispositivo (GUID)")
    cur.execute(
        """SELECT global_unique_id, COUNT(DISTINCT person_id) AS cnt, GROUP_CONCAT(DISTINCT person_id) AS dsids
           FROM ams_transactions_account
           WHERE global_unique_id IS NOT NULL AND TRIM(COALESCE(global_unique_id, '')) != ''
             AND person_id IS NOT NULL AND TRIM(COALESCE(person_id, '')) != ''
           GROUP BY global_unique_id HAVING COUNT(DISTINCT person_id) > 1 LIMIT 50"""
    )
    rows = cur.fetchall()
    if rows:
        # Quebra a lista de DSIDs por GUID e enriquece com nome/e-mail.
        guid_rows = []
        all_dsids: set[str] = set()
        for guid, cnt, dsids_str in rows:
            dsid_list = [
                d.strip() for d in (dsids_str or "").split(",") if d and d.strip()
            ]
            if not dsid_list:
                continue
            all_dsids.update(dsid_list)
            guid_rows.append(
                {
                    "guid": guid,
                    "qtd_dsids": cnt,
                    "dsids": dsid_list,
                }
            )

        id_labels = get_identity_labels(conn, all_dsids)

        long_rows = []
        for row in guid_rows:
            guid = row["guid"]
            qtd_dsids = row["qtd_dsids"]
            for dsid in row["dsids"]:
                info = id_labels.get(dsid, {})
                long_rows.append(
                    {
                        "GUID": guid,
                        "Qtd DSIDs no GUID": qtd_dsids,
                        "DSID": dsid,
                        "Nome": info.get("nome") or "",
                        "E-mail": info.get("email") or "",
                    }
                )

        if long_rows:
            st.dataframe(long_rows, width="stretch", hide_index=True)

            # Resumo simples usando o grafo de GUIDs (componentes/conectividade)
            try:
                G_guid = build_guid_graph(conn)
                # Calcula tamanho médio de componente e grau médio para os DSIDs envolvidos
                sizes = []
                degrees = []
                for dsid in all_dsids:
                    summary = summarize_guid_component(G_guid, dsid)
                    if summary["size"]:
                        sizes.append(summary["size"])
                        degrees.append(summary["degree"])
                if sizes:
                    avg_size = sum(sizes) / len(sizes)
                    avg_degree = sum(degrees) / len(degrees) if degrees else 0
                    st.caption(
                        f"Redes por dispositivos: componentes com tamanho médio ~{avg_size:.1f} contas e grau médio ~{avg_degree:.1f} por DSID."
                    )
            except Exception:
                # resumo é apenas complementar; falha aqui não deve quebrar a tela
                pass
        else:
            st.caption("Nenhum GUID com múltiplos DSIDs.")
    else:
        st.caption("Nenhum GUID com múltiplos DSIDs.")

    st.subheader("Uso de gift card (modelo Nuvem)")
    cur.execute(
        """SELECT person_id, purchase_gift_card, create_ts, content_name
           FROM ams_transactions_account WHERE source_model = 'nuvem' AND purchase_gift_card IS NOT NULL AND purchase_gift_card != '' LIMIT 50"""
    )
    rows = cur.fetchall()
    if rows:
        st.dataframe(
            [{"DSID": r[0], "Gift card": r[1], "Data": r[2], "Conteúdo": r[3]} for r in rows],
            width="stretch",
            hide_index=True,
        )
    else:
        st.caption("Nenhum uso de gift card registrado (ou modelo Nuvem não carregado).")

    conn.close()
except Exception as e:
    st.error(str(e))

render_footer()
