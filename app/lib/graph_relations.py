from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from itertools import combinations
from typing import Any

import networkx as nx
import sqlite3

from app.lib.db import get_connection


def _ensure_connection(conn: sqlite3.Connection | None) -> tuple[sqlite3.Connection, bool]:
    """
    Garante uma conexão válida.

    Retorna (conn, created) onde `created` indica se a conexão foi criada aqui
    (e portanto deve ser fechada pelo caller).
    """
    if conn is not None:
        return conn, False
    new_conn = get_connection()
    return new_conn, True


def build_guid_graph(conn: sqlite3.Connection | None = None) -> nx.Graph:
    """
    Cria um grafo não direcionado onde cada nó é um DSID e há arestas entre
    DSIDs que aparecem no mesmo GUID (dispositivo) em ams_transactions_account.

    Arestas trazem atributos:
    - guids: set de GUIDs compartilhados
    - weight: número de GUIDs distintos que conectam o par
    """
    conn, created = _ensure_connection(conn)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT global_unique_id, person_id
            FROM ams_transactions_account
            WHERE global_unique_id IS NOT NULL
              AND TRIM(COALESCE(global_unique_id, '')) != ''
              AND person_id IS NOT NULL
              AND TRIM(COALESCE(person_id, '')) != ''
            """
        )

        guid_to_dsids: dict[str, set[str]] = defaultdict(set)
        for guid, person_id in cur.fetchall():
            g = str(guid).strip() if guid is not None else ""
            p = str(person_id).strip() if person_id is not None else ""
            if not g or not p:
                continue
            guid_to_dsids[g].add(p)

        G = nx.Graph()

        for guid, dsids in guid_to_dsids.items():
            if len(dsids) < 2:
                continue
            for a, b in combinations(sorted(dsids), 2):
                if G.has_edge(a, b):
                    data = G[a][b]
                    data["guids"].add(guid)
                    data["weight"] += 1
                else:
                    G.add_edge(a, b, guids={guid}, weight=1)

        return G
    finally:
        if created:
            conn.close()


def get_guid_component_for_dsid(G: nx.Graph, dsid: str) -> set[str]:
    """
    Retorna a componente conexa do DSID no grafo de GUIDs.
    """
    node = str(dsid)
    if node not in G:
        return set()
    return set(nx.node_connected_component(G, node))


def summarize_guid_component(G: nx.Graph, dsid: str) -> dict[str, Any]:
    """
    Métricas simples da componente de um DSID no grafo de GUIDs.
    """
    comp = get_guid_component_for_dsid(G, dsid)
    if not comp:
        return {"size": 0, "edges": 0, "degree": 0}
    sub = G.subgraph(comp)
    return {
        "size": len(comp),
        "edges": sub.number_of_edges(),
        "degree": sub.degree(str(dsid)) if str(dsid) in sub else 0,
    }


def build_ip_graph(conn: sqlite3.Connection | None = None) -> nx.Graph:
    """
    Cria um grafo não direcionado onde cada nó é um DSID e há arestas entre
    DSIDs que utilizaram o mesmo IP em qualquer uma das fontes (compras,
    updates, logins, Apple ID, Game Center, cadastro cobrança).

    Arestas trazem atributos:
    - ips: set de IPs compartilhados
    - weight: número de IPs distintos que conectam o par
    """
    conn, created = _ensure_connection(conn)
    try:
        cur = conn.cursor()
        ip_to_dsids: dict[str, set[str]] = defaultdict(set)
        # Guarda timestamps por (ip, dsid) para podermos resumir datas nas arestas
        ip_dsid_times: dict[tuple[str, str], list[str]] = defaultdict(list)

        def collect(query: str) -> None:
            cur.execute(query)
            for ip, person_id, ts in cur.fetchall():
                ip_str = (str(ip).strip() if ip is not None else "") or ""
                dsid_str = (str(person_id).strip() if person_id is not None else "") or ""
                if not ip_str or not dsid_str:
                    continue
                ip_to_dsids[ip_str].add(dsid_str)
                if ts and str(ts).strip():
                    ip_dsid_times[(ip_str, dsid_str)].append(str(ts).strip())

        # AMS Transactions - ip_addr_txt, create_ts (só cruza com IP/DSID não vazios)
        collect(
            """
            SELECT ip_addr_txt, person_id, create_ts
            FROM ams_transactions_account
            WHERE ip_addr_txt IS NOT NULL AND TRIM(COALESCE(ip_addr_txt, '')) != ''
              AND person_id IS NOT NULL AND TRIM(COALESCE(person_id, '')) != ''
            """
        )

        # AMS Updates - ip_addr_txt, create_ts
        collect(
            """
            SELECT ip_addr_txt, person_id, create_ts
            FROM ams_updates_account
            WHERE ip_addr_txt IS NOT NULL AND TRIM(COALESCE(ip_addr_txt, '')) != ''
              AND person_id IS NOT NULL AND TRIM(COALESCE(person_id, '')) != ''
            """
        )

        # iDMS Signons - login_machine_ip_addr_txt, signon_ts
        collect(
            """
            SELECT login_machine_ip_addr_txt, person_id, signon_ts
            FROM idms_signons_account
            WHERE login_machine_ip_addr_txt IS NOT NULL AND TRIM(COALESCE(login_machine_ip_addr_txt, '')) != ''
              AND person_id IS NOT NULL AND TRIM(COALESCE(person_id, '')) != ''
            """
        )

        # My AppleID - client_ip_nr, activity_ts
        collect(
            """
            SELECT client_ip_nr, person_id, activity_ts
            FROM my_appleid_account
            WHERE client_ip_nr IS NOT NULL AND TRIM(COALESCE(client_ip_nr, '')) != ''
              AND person_id IS NOT NULL AND TRIM(COALESCE(person_id, '')) != ''
            """
        )

        # Game Center - ip_address_txt, create_ts
        collect(
            """
            SELECT ip_address_txt, person_id, create_ts
            FROM game_center_account
            WHERE ip_address_txt IS NOT NULL AND TRIM(COALESCE(ip_address_txt, '')) != ''
              AND person_id IS NOT NULL AND TRIM(COALESCE(person_id, '')) != ''
            """
        )

        # AMS Subscriber - billing_profile_create_ip, billing_profile_create_ts
        collect(
            """
            SELECT billing_profile_create_ip, person_id, billing_profile_create_ts
            FROM ams_subscriber_account
            WHERE billing_profile_create_ip IS NOT NULL AND TRIM(COALESCE(billing_profile_create_ip, '')) != ''
              AND person_id IS NOT NULL AND TRIM(COALESCE(person_id, '')) != ''
            """
        )

        G = nx.Graph()

        for ip, dsids in ip_to_dsids.items():
            if len(dsids) < 2:
                continue
            for a, b in combinations(sorted(dsids), 2):
                # Datas de uso desse IP por cada DSID
                times_a = ip_dsid_times.get((ip, a), [])
                times_b = ip_dsid_times.get((ip, b), [])
                all_times = times_a + times_b
                first_ts = min(all_times) if all_times else None
                last_ts = max(all_times) if all_times else None

                if G.has_edge(a, b):
                    data = G[a][b]
                    data["ips"].add(ip)
                    data["weight"] += 1
                    ip_dates = data.setdefault("ip_dates", {})
                    ip_dates[ip] = {
                        "primeira": min(
                            filter(None, [ip_dates.get(ip, {}).get("primeira"), first_ts])
                        )
                        if first_ts
                        else ip_dates.get(ip, {}).get("primeira"),
                        "ultima": max(
                            filter(None, [ip_dates.get(ip, {}).get("ultima"), last_ts])
                        )
                        if last_ts
                        else ip_dates.get(ip, {}).get("ultima"),
                    }
                else:
                    ip_dates = {}
                    if first_ts or last_ts:
                        ip_dates[ip] = {"primeira": first_ts, "ultima": last_ts}
                    G.add_edge(a, b, ips={ip}, weight=1, ip_dates=ip_dates)

        return G
    finally:
        if created:
            conn.close()


def get_ip_component_for_dsid(G: nx.Graph, dsid: str) -> set[str]:
    """
    Retorna a componente conexa do DSID no grafo de IPs.
    """
    node = str(dsid)
    if node not in G:
        return set()
    return set(nx.node_connected_component(G, node))


def summarize_ip_component(G: nx.Graph, dsid: str) -> dict[str, Any]:
    """
    Métricas simples da componente de um DSID no grafo de IPs.
    """
    comp = get_ip_component_for_dsid(G, dsid)
    if not comp:
        return {"size": 0, "edges": 0, "degree": 0}
    sub = G.subgraph(comp)
    return {
        "size": len(comp),
        "edges": sub.number_of_edges(),
        "degree": sub.degree(str(dsid)) if str(dsid) in sub else 0,
    }


def build_component_subgraph(G: nx.Graph, center: str, max_hops: int = 2) -> nx.Graph | None:
    """
    Extrai o subgrafo em torno de um DSID até um certo raio (em hops) para
    visualização.
    """
    center = str(center)
    if center not in G:
        return None

    lengths = nx.single_source_shortest_path_length(G, center, cutoff=max_hops)
    nodes = set(lengths.keys())
    return G.subgraph(nodes).copy()


def build_layout_for_subgraph(sub: nx.Graph, center: str) -> dict[str, tuple[float, float]]:
    """
    Calcula um layout 2D para um subgrafo, deixando o nó central levemente
    destacado. Usa spring_layout como base.
    """
    if not sub:
        return {}
    # Layout de mola padrão
    pos = nx.spring_layout(sub, k=0.8, seed=42)
    # Garante que o centro exista e puxa um pouco para o meio
    if center in pos:
        cx, cy = pos[center]
        pos[center] = (cx * 0.5, cy * 0.5)
    return pos

