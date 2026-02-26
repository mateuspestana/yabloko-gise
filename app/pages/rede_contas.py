# Author: Matheus C. Pestana

import streamlit as st
import plotly.graph_objects as go

from app.lib.db import get_connection
from app.lib.graph_relations import (
    build_guid_graph,
    build_ip_graph,
    build_component_subgraph,
    build_layout_for_subgraph,
    summarize_guid_component,
    summarize_ip_component,
)
from app.lib.identity import get_identity_labels
from app.lib.search_ui import autocomplete_input
from app.lib.ui import render_footer


st.title("Rede de contas")
st.write(
    "Visualização da rede de contas (DSIDs) conectadas por **dispositivos** (GUIDs) e "
    "**endereços IP** compartilhados. Útil para identificar grupos de contas possivelmente "
    "relacionadas, contas que funcionam como \"ponte\" entre grupos, e padrões de uso coletivo."
)

_default = st.session_state.get("global_search_term") or ""
dsid = autocomplete_input(
    "DSID central",
    placeholder="Ex.: 123456789",
    key_prefix="rede_contas_dsid",
    sources=[
        ("ams_transactions_account", "person_id"),
        ("ams_updates_account", "person_id"),
        ("idms_signons_account", "person_id"),
        ("gcrm_account", "dsid"),
    ],
    default_value=_default if _default else None,
)
if not dsid or not dsid.strip():
    st.caption("Informe um DSID numérico para explorar a rede.")
    render_footer()
    st.stop()

term = dsid.strip()
if not term.isdigit():
    st.error("Por enquanto, esta visualização aceita apenas DSIDs numéricos.")
    render_footer()
    st.stop()

try:
    conn = get_connection()
    G_guid = build_guid_graph(conn)
    G_ip = build_ip_graph(conn)

    st.subheader("Resumo da posição do DSID na rede")
    summary_guid = summarize_guid_component(G_guid, term)
    summary_ip = summarize_ip_component(G_ip, term)

    st.markdown(
        f"""
        - **Por dispositivos (GUIDs)**:
          - Tamanho da componente: **{summary_guid['size']}** contas.
          - Número de conexões (arestas) na componente: **{summary_guid['edges']}**.
          - Grau do DSID (quantas contas ele conecta diretamente por dispositivos): **{summary_guid['degree']}**.
        - **Por IPs compartilhados**:
          - Tamanho da componente: **{summary_ip['size']}** contas.
          - Número de conexões (arestas) na componente: **{summary_ip['edges']}**.
          - Grau do DSID (quantas contas ele conecta diretamente por IP): **{summary_ip['degree']}**.
        """
    )

    # Subgrafos e listas de contas relacionadas
    sub_guid = build_component_subgraph(G_guid, term, max_hops=2)
    sub_ip = build_component_subgraph(G_ip, term, max_hops=2)

    related_guid = sorted(set(sub_guid.nodes()) - {term}) if sub_guid else []
    related_ip = sorted(set(sub_ip.nodes()) - {term}) if sub_ip else []

    todos_relacionados = sorted(set(related_guid) | set(related_ip))
    labels = get_identity_labels(conn, todos_relacionados + [term])

    if todos_relacionados:
        st.subheader("Contas relacionadas")
        rows = []
        for ds in todos_relacionados:
            origem = []
            detalhes_ip = ""
            if ds in related_guid:
                origem.append("GUID")
            if ds in related_ip:
                origem.append("IP")
                edge = G_ip.get_edge_data(term, ds, default=None)
                if edge and "ips" in edge:
                    detalhes: list[str] = []
                    for ip in sorted(list(edge["ips"]))[:5]:
                        datas = (edge.get("ip_dates") or {}).get(ip, {})
                        primeira = datas.get("primeira")
                        ultima = datas.get("ultima")
                        if primeira and ultima and primeira != ultima:
                            detalhes.append(f"{ip} (de {primeira} a {ultima})")
                        elif primeira:
                            detalhes.append(f"{ip} ({primeira})")
                        else:
                            detalhes.append(ip)
                    detalhes_ip = "; ".join(detalhes)
            info = labels.get(ds, {})
            rows.append(
                {
                    "DSID": ds,
                    "Origem da conexão": ", ".join(origem),
                    "IPs e datas (amostra)": detalhes_ip,
                    "Nome": info.get("nome") or "",
                    "E-mail": info.get("email") or "",
                }
            )
        st.dataframe(rows, width="stretch", hide_index=True)
    else:
        st.caption("Nenhuma outra conta conectada a este DSID por GUIDs ou IPs.")

    # Função auxiliar para plotar
    def plot_subgraph(sub, center: str, title: str, color: str) -> None:
        if not sub or sub.number_of_edges() == 0:
            st.caption(f"Nenhuma conexão encontrada para {title.lower()}.")
            return
        pos = build_layout_for_subgraph(sub, center)
        x_nodes = [pos[n][0] for n in sub.nodes()]
        y_nodes = [pos[n][1] for n in sub.nodes()]
        text_nodes = list(sub.nodes())
        colors = [color if n != center else "red" for n in sub.nodes()]
        sizes = [12 if n != center else 18 for n in sub.nodes()]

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
            title=title,
            showlegend=False,
            margin=dict(l=0, r=0, t=30, b=0),
            xaxis=dict(visible=False),
            yaxis=dict(visible=False),
        )
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Visualizações da rede")
    st.markdown(
        "Os grafos abaixo mostram o DSID central em vermelho. Os demais nós são contas conectadas "
        "ao foco. Linhas representam relações **diretas**: compartilhamento de pelo menos um GUID "
        "ou IP. Caminhos mais longos (vários saltos) indicam cadeias de contas ligadas indiretamente."
    )

    plot_subgraph(sub_guid, term, "Rede por dispositivos (GUIDs compartilhados)", "#1f77b4")
    plot_subgraph(sub_ip, term, "Rede por IPs compartilhados", "#2ca02c")

    conn.close()
except Exception as e:
    st.error(str(e))

render_footer()

