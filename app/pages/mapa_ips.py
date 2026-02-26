# Author: Matheus C. Pestana

from collections import Counter

import pandas as pd
import plotly.graph_objects as go
import pydeck as pdk
import streamlit as st

from app.lib.db import get_connection
from app.lib.glossary import render_glossary
from app.lib.graph_relations import (
    build_ip_graph,
    build_component_subgraph,
    build_layout_for_subgraph,
    get_ip_component_for_dsid,
)
from app.lib.identity import get_identity_labels
from app.lib.search_ui import autocomplete_input
from app.lib.ui import render_footer


st.title("Mapa de IPs")
st.write("IPs associados a uma conta (DSID) ou a um dispositivo (serial), com geolocalização aproximada (GeoLite2).")
render_glossary(["DSID", "ip_addr_txt", "login_machine_ip_addr_txt", "client_ip_nr", "ip_address_txt", "billing_profile_create_ip"])

_default = st.session_state.get("global_search_term") or ""
ident = autocomplete_input(
    "DSID ou número de série",
    placeholder="DSID ou serial number",
    key_prefix="mapa_ips_ident",
    sources=[
        ("ams_transactions_account", "person_id"),
        ("idms_signons_account", "person_id"),
        ("gcrm_account", "serial_number"),
        ("gcrm_device", "serial_number"),
        ("registrations_account", "serial_number"),
    ],
    default_value=_default if _default else None,
)
if not ident or not ident.strip():
    st.caption("Informe um DSID ou serial.")
    render_footer()
    st.stop()

term = ident.strip()
try:
    conn = get_connection()
    cur = conn.cursor()
    rows_out = []

    def _add_ip_row(ip_val, ts, atividade, dsid_val):
        if ip_val is None or not str(ip_val).strip():
            return
        rows_out.append({"IP": ip_val, "Data/Hora": ts, "Atividade": atividade, "DSID": dsid_val})

    # AMS Transactions - ip_addr_txt (ignora IP em branco)
    cur.execute(
        "SELECT ip_addr_txt AS ip, create_ts AS ts, 'Compra' AS atividade, person_id FROM ams_transactions_account WHERE person_id = ? AND ip_addr_txt IS NOT NULL AND TRIM(COALESCE(ip_addr_txt, '')) != ''",
        (term,),
    )
    for r in cur.fetchall():
        _add_ip_row(r[0], r[1], r[2], r[3])

    # AMS Updates
    cur.execute(
        "SELECT ip_addr_txt, create_ts, 'Download/Atualização', person_id FROM ams_updates_account WHERE person_id = ? AND ip_addr_txt IS NOT NULL AND TRIM(COALESCE(ip_addr_txt, '')) != ''",
        (term,),
    )
    for r in cur.fetchall():
        _add_ip_row(r[0], r[1], r[2], r[3])

    # iDMS Signons
    cur.execute(
        "SELECT login_machine_ip_addr_txt, signon_ts, 'Login ' || COALESCE(app_name,'') AS ativ, person_id FROM idms_signons_account WHERE person_id = ? AND login_machine_ip_addr_txt IS NOT NULL AND TRIM(COALESCE(login_machine_ip_addr_txt, '')) != ''",
        (term,),
    )
    for r in cur.fetchall():
        _add_ip_row(r[0], r[1], r[2], r[3])

    # My AppleID - client_ip_nr
    cur.execute(
        "SELECT client_ip_nr, activity_ts, 'Atividade Apple ID', person_id FROM my_appleid_account WHERE person_id = ? AND client_ip_nr IS NOT NULL AND TRIM(COALESCE(client_ip_nr, '')) != ''",
        (term,),
    )
    for r in cur.fetchall():
        _add_ip_row(r[0], r[1], r[2], r[3])

    # Game Center - ip_address_txt
    cur.execute(
        "SELECT ip_address_txt, create_ts, 'Game Center', person_id FROM game_center_account WHERE person_id = ? AND ip_address_txt IS NOT NULL AND TRIM(COALESCE(ip_address_txt, '')) != ''",
        (term,),
    )
    for r in cur.fetchall():
        _add_ip_row(r[0], r[1], r[2], r[3])

    # AMS Subscriber - billing_profile_create_ip
    cur.execute(
        "SELECT billing_profile_create_ip, billing_profile_create_ts, 'Cadastro cobrança', person_id FROM ams_subscriber_account WHERE person_id = ? AND billing_profile_create_ip IS NOT NULL AND TRIM(COALESCE(billing_profile_create_ip, '')) != ''",
        (term,),
    )
    for r in cur.fetchall():
        _add_ip_row(r[0], r[1], r[2], r[3])

    if not rows_out:
        st.info("Nenhum IP encontrado para este identificador.")
    else:
        # Enriquecer com dados já armazenados em ip_geo (calculados na ingestão)
        ips = sorted({r["IP"] for r in rows_out if r.get("IP")})
        ip_loc: dict[str, dict] = {}
        if ips:
            placeholders = ",".join("?" * len(ips))
            cur.execute(
                f"SELECT ip, country, continent, timezone, lat, lon FROM ip_geo WHERE ip IN ({placeholders})",
                ips,
            )
            for ip, country, continent, tz, lat, lon in cur.fetchall():
                ip_loc[ip] = {
                    "País": country,
                    "Continente": continent,
                    "Timezone": tz,
                    "Lat": lat,
                    "Lon": lon,
                }
            for row in rows_out:
                info = ip_loc.get(row["IP"])
                if info:
                    row.update(info)

        st.dataframe(rows_out, width="stretch", hide_index=True)

        # Mapa com pontos (Lat/Lon) quando disponíveis
        points = [
            {"lat": row.get("Lat"), "lon": row.get("Lon")}
            for row in rows_out
            if row.get("Lat") is not None and row.get("Lon") is not None
        ]
        if points:
            st.subheader("Visualização em mapa")
            df_map = pd.DataFrame(points)

            # Centro aproximado (média dos pontos) para focar o mapa
            center_lat = float(df_map["lat"].mean())
            center_lon = float(df_map["lon"].mean())

            # ScatterplotLayer permite controlar o tamanho do ponto.
            # O valor abaixo foi ajustado para ficar ~2.5x o tamanho padrão do st.map.
            layer = pdk.Layer(
                "ScatterplotLayer",
                data=df_map,
                get_position="[lon, lat]",
                get_radius=60000,  # raio em metros (ajustado para dar boa visibilidade)
                get_fill_color=[200, 30, 0, 160],
                pickable=True,
            )
            view_state = pdk.ViewState(
                latitude=center_lat,
                longitude=center_lon,
                zoom=4,
                pitch=0,
            )
            st.pydeck_chart(pdk.Deck(layers=[layer], initial_view_state=view_state))

        # Resumo por IP (com país/continente quando disponível)
        if ips:
            st.subheader("Contagem por IP")
            for ip, count in Counter([r["IP"] for r in rows_out if r.get("IP")]).most_common(20):
                info = ip_loc.get(ip, {})
                loc_str = ""
                if info.get("País"):
                    loc_str = f" ({info['País']}, {info.get('Continente')})"
                st.caption(f"**{ip}**{loc_str}: {count} ocorrências")

        # Rede de contas por IP compartilhado (somente quando o identificador é DSID)
        if term.isdigit():
            st.subheader("Rede de contas por IP compartilhado")
            st.markdown(
                "Cada nó representa um **DSID** (conta). Uma aresta indica que as duas contas "
                "compartilharam pelo menos um mesmo endereço IP em algum momento do histórico. "
                "Quanto mais conexões um nó tiver, maior o número de contas com as quais ele "
                "compartilha IPs."
            )
            try:
                G_ip = build_ip_graph(conn)
                comp = get_ip_component_for_dsid(G_ip, term)
                related = sorted(comp - {term})
                if related:
                    labels = get_identity_labels(conn, related + [term])
                    rows_rel = []
                    for dsid in related:
                        edge = G_ip.get_edge_data(term, dsid, default=None)
                        shared_ips = []
                        detalhes = []
                        if edge and "ips" in edge:
                            for ip in sorted(list(edge["ips"]))[:5]:
                                shared_ips.append(ip)
                                datas = (edge.get("ip_dates") or {}).get(ip, {})
                                primeira = datas.get("primeira")
                                ultima = datas.get("ultima")
                                if primeira and ultima and primeira != ultima:
                                    detalhes.append(f"{ip} (de {primeira} a {ultima})")
                                elif primeira:
                                    detalhes.append(f"{ip} ({primeira})")
                                else:
                                    detalhes.append(ip)
                        info = labels.get(dsid, {})
                        rows_rel.append(
                            {
                                "DSID relacionado": dsid,
                                "IPs compartilhados (amostra)": ", ".join(shared_ips),
                                "Detalhes IP/data": "; ".join(detalhes),
                                "Nome": info.get("nome") or "",
                                "E-mail": info.get("email") or "",
                            }
                        )
                    st.dataframe(rows_rel, width="stretch", hide_index=True)

                    sub = build_component_subgraph(G_ip, term, max_hops=2)
                    if sub and sub.number_of_edges() > 0:
                        pos = build_layout_for_subgraph(sub, term)
                        x_nodes = [pos[n][0] for n in sub.nodes()]
                        y_nodes = [pos[n][1] for n in sub.nodes()]
                        text_nodes = list(sub.nodes())
                        colors = ["red" if n == term else "#2ca02c" for n in sub.nodes()]
                        sizes = [18 if n == term else 12 for n in sub.nodes()]

                        edge_x = []
                        edge_y = []
                        for u, v in sub.edges():
                            x0, y0 = pos[u]
                            x1, y1 = pos[v]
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
                        fig = go.Figure(data=[edge_trace, node_trace])
                        fig.update_layout(
                            showlegend=False,
                            margin=dict(l=0, r=0, t=10, b=0),
                            xaxis=dict(visible=False),
                            yaxis=dict(visible=False),
                        )
                        st.plotly_chart(fig, use_container_width=True)
                else:
                    st.caption("Nenhuma outra conta compartilhou IP com este DSID.")
            except Exception as e:
                st.caption(f"Não foi possível calcular a rede de IPs: {e}")

    conn.close()
except Exception as e:
    st.error(str(e))

render_footer()
