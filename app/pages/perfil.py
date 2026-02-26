# Author: Matheus C. Pestana

import streamlit as st
import plotly.graph_objects as go

from app.lib.db import get_connection
from app.lib.glossary import render_glossary
from app.lib.graph_relations import (
    build_guid_graph,
    build_ip_graph,
    build_component_subgraph,
    build_layout_for_subgraph,
    get_guid_component_for_dsid,
    get_ip_component_for_dsid,
)
from app.lib.identity import get_identity_labels
from app.lib.search_ui import autocomplete_input
from app.lib.ui import render_footer, render_device_cards

st.title("Perfil do investigado")
st.write("Perfil unificado por DSID ou e-mail (GCRM + Registrations + AMS Subscriber).")
render_glossary(["DSID", "GCRM", "Registrations", "AMS Subscriber", "Person ID"])

_default = st.session_state.get("global_search_term") or ""
ident = autocomplete_input(
    "DSID ou e-mail",
    placeholder="Ex.: 123456789 ou email@exemplo.com",
    key_prefix="perfil_ident",
    sources=[
        ("gcrm_account", "dsid"),
        ("gcrm_account", "email_address"),
        ("registrations_account", "ds_id"),
        ("registrations_account", "email_address"),
        ("ams_subscriber_account", "person_id"),
        ("ams_subscriber_account", "email_addr_txt"),
    ],
    default_value=_default if _default else None,
)
if not ident or not ident.strip():
    st.caption("Informe um DSID ou e-mail.")
    render_footer()
    st.stop()

term = ident.strip()
like = f"%{term}%"
try:
    conn = get_connection()
    cur = conn.cursor()

    # GCRM Account
    cur.execute(
        "SELECT * FROM gcrm_account WHERE dsid = ? OR email_address LIKE ? LIMIT 50",
        (term, like),
    )
    rows = cur.fetchall()
    if rows:
        st.subheader("GCRM (dispositivos)")
        cols = [c[0] for c in cur.description]
        devices = [dict(zip(cols, r)) for r in rows]
        render_device_cards(devices, cols=3, max_items=30)
        with st.expander("Ver tabela completa (GCRM)"):
            st.dataframe(devices, width="stretch", hide_index=True)

    # Registrations
    cur.execute(
        "SELECT * FROM registrations_account WHERE ds_id = ? OR email_address LIKE ? LIMIT 50",
        (term, like),
    )
    rows = cur.fetchall()
    if rows:
        st.subheader("Registrations")
        cols = [c[0] for c in cur.description]
        regs = [dict(zip(cols, r)) for r in rows]
        render_device_cards(regs, cols=3, max_items=30)
        with st.expander("Ver tabela completa (Registrations)"):
            st.dataframe(regs, width="stretch", hide_index=True)

    # AMS Subscriber
    cur.execute(
        "SELECT * FROM ams_subscriber_account WHERE person_id = ? OR email_addr_txt LIKE ? LIMIT 50",
        (term, like),
    )
    rows = cur.fetchall()
    if rows:
        st.subheader("AMS Subscriber")
        cols = [c[0] for c in cur.description]
        st.dataframe([dict(zip(cols, r)) for r in rows], width="stretch", hide_index=True)

    # Se não achou por conta, tenta dispositivo (Cadastro)
    cur.execute(
        "SELECT * FROM gcrm_device WHERE dsid = ? OR email_address LIKE ? OR serial_number = ? LIMIT 50",
        (term, like, term),
    )
    rows = cur.fetchall()
    if rows:
        st.subheader("GCRM Device (Cadastro)")
        cols = [c[0] for c in cur.description]
        devs = [dict(zip(cols, r)) for r in rows]
        render_device_cards(devs, cols=3, max_items=30)
        with st.expander("Ver tabela completa (GCRM Device)"):
            st.dataframe(devs, width="stretch", hide_index=True)

    # Relações em rede por GUIDs e IPs (apenas quando o identificador é DSID puro)
    if term.isdigit():
        st.subheader("Relações do DSID por dispositivos/IPs")
        try:
            G_guid = build_guid_graph(conn)
            G_ip = build_ip_graph(conn)

            comp_guid = get_guid_component_for_dsid(G_guid, term)
            comp_ip = get_ip_component_for_dsid(G_ip, term)

            related_dsids = sorted((comp_guid | comp_ip) - {term})
            if related_dsids:
                labels = get_identity_labels(conn, related_dsids + [term])
                rows_rel = []
                for dsid in related_dsids:
                    origem = []
                    if dsid in comp_guid:
                        origem.append("GUID")
                    if dsid in comp_ip:
                        origem.append("IP")
                    info = labels.get(dsid, {})
                    rows_rel.append(
                        {
                            "DSID relacionado": dsid,
                            "Origem": ", ".join(origem),
                            "Nome": info.get("nome") or "",
                            "E-mail": info.get("email") or "",
                        }
                    )
                st.dataframe(rows_rel, width="stretch", hide_index=True)

                st.markdown(
                    "Os nós representam **DSIDs** (contas). Uma aresta entre dois nós indica que "
                    "essas contas compartilham pelo menos um mesmo dispositivo (GUID) ou IP, "
                    "a depender da rede exibida. O número de conexões de um nó (grau) mostra "
                    "quantas outras contas ele está ligando nessa rede."
                )

                # Visualização em grafo (GUIDs e IPs) com Plotly
                sub_guid = build_component_subgraph(G_guid, term, max_hops=2)
                if sub_guid and sub_guid.number_of_edges() > 0:
                    st.caption("Rede por dispositivos (GUIDs compartilhados)")
                    pos_guid = build_layout_for_subgraph(sub_guid, term)
                    x_nodes = [pos_guid[n][0] for n in sub_guid.nodes()]
                    y_nodes = [pos_guid[n][1] for n in sub_guid.nodes()]
                    text_nodes = list(sub_guid.nodes())
                    colors = ["red" if n == term else "#1f77b4" for n in sub_guid.nodes()]
                    sizes = [18 if n == term else 12 for n in sub_guid.nodes()]

                    edge_x = []
                    edge_y = []
                    for u, v in sub_guid.edges():
                        x0, y0 = pos_guid[u]
                        x1, y1 = pos_guid[v]
                        edge_x += [x0, x1, None]
                        edge_y += [y0, y1, None]

                    edge_trace = go.Scatter(
                        x=edge_x,
                        y=edge_y,
                        mode="lines",
                        line=dict(width=1, color="#888"),
                        hoverinfo="none",
                    )
                    node_trace = go.Scatter(
                        x=x_nodes,
                        y=y_nodes,
                        mode="markers+text",
                        text=text_nodes,
                        textposition="top center",
                        marker=dict(size=sizes, color=colors),
                        hoverinfo="text",
                    )
                    fig_guid = go.Figure(data=[edge_trace, node_trace])
                    fig_guid.update_layout(
                        showlegend=False,
                        margin=dict(l=0, r=0, t=10, b=0),
                        xaxis=dict(visible=False),
                        yaxis=dict(visible=False),
                    )
                    st.plotly_chart(fig_guid, use_container_width=True)

                sub_ip = build_component_subgraph(G_ip, term, max_hops=2)
                if sub_ip and sub_ip.number_of_edges() > 0:
                    st.caption("Rede por IPs compartilhados")
                    pos_ip = build_layout_for_subgraph(sub_ip, term)
                    x_nodes = [pos_ip[n][0] for n in sub_ip.nodes()]
                    y_nodes = [pos_ip[n][1] for n in sub_ip.nodes()]
                    text_nodes = list(sub_ip.nodes())
                    colors = ["red" if n == term else "#2ca02c" for n in sub_ip.nodes()]
                    sizes = [18 if n == term else 12 for n in sub_ip.nodes()]

                    edge_x = []
                    edge_y = []
                    for u, v in sub_ip.edges():
                        x0, y0 = pos_ip[u]
                        x1, y1 = pos_ip[v]
                        edge_x += [x0, x1, None]
                        edge_y += [y0, y1, None]

                    edge_trace = go.Scatter(
                        x=edge_x,
                        y=edge_y,
                        mode="lines",
                        line=dict(width=1, color="#888"),
                        hoverinfo="none",
                    )
                    node_trace = go.Scatter(
                        x=x_nodes,
                        y=y_nodes,
                        mode="markers+text",
                        text=text_nodes,
                        textposition="top center",
                        marker=dict(size=sizes, color=colors),
                        hoverinfo="text",
                    )
                    fig_ip = go.Figure(data=[edge_trace, node_trace])
                    fig_ip.update_layout(
                        showlegend=False,
                        margin=dict(l=0, r=0, t=10, b=0),
                        xaxis=dict(visible=False),
                        yaxis=dict(visible=False),
                    )
                    st.plotly_chart(fig_ip, use_container_width=True)
            else:
                st.caption("Nenhuma relação de rede encontrada para este DSID.")
        except Exception as e:
            st.caption(f"Não foi possível calcular as relações em rede: {e}")

    conn.close()
except Exception as e:
    st.error(str(e))

render_footer()
