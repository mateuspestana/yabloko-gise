# Author: Matheus C. Pestana

from __future__ import annotations

import re
from collections import OrderedDict

import streamlit as st

from app.lib.db import get_connection

_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _safe_identifier(value: str) -> bool:
    return bool(_IDENTIFIER_RE.match(value or ""))


def _fetch_suggestions(
    typed: str,
    *,
    sources: list[tuple[str, str]],
    per_source_limit: int = 10,
) -> list[str]:
    """
    Busca sugestões por prefixo em múltiplas fontes (tabela, coluna).
    """
    typed = typed.strip()
    if len(typed) < 2:
        return []

    prefix = f"{typed}%"
    out: "OrderedDict[str, None]" = OrderedDict()

    conn = get_connection()
    try:
        cur = conn.cursor()
        for table, column in sources:
            if not (_safe_identifier(table) and _safe_identifier(column)):
                continue
            try:
                cur.execute(
                    f'SELECT DISTINCT "{column}" FROM {table} '
                    f'WHERE "{column}" IS NOT NULL AND "{column}" != "" AND "{column}" LIKE ? '
                    f"LIMIT {int(per_source_limit)}",
                    (prefix,),
                )
                for row in cur.fetchall():
                    value = str(row[0]).strip()
                    if value:
                        out[value] = None
            except Exception:
                # Tabela/coluna pode não existir dependendo da ingestão carregada.
                continue
    finally:
        conn.close()

    return list(out.keys())[:30]


# Chaves de input usadas nas páginas; ao limpar o filtro da sidebar, essas chaves são resetadas.
SIDEBAR_CLEAR_KEYS = [
    "sidebar_search_typed",
    "sidebar_search_select",
    "perfil_ident_typed",
    "perfil_ident_select",
    "mapa_disp_dsid_typed",
    "mapa_disp_dsid_select",
    "mapa_ips_ident_typed",
    "mapa_ips_ident_select",
    "compras_dsid_typed",
    "compras_dsid_select",
    "financeiro_dsid_typed",
    "financeiro_dsid_select",
    "timeline_dsid_typed",
    "timeline_dsid_select",
    "invest_disp_ident_typed",
    "invest_disp_ident_select",
    "rede_contas_dsid_typed",
    "rede_contas_dsid_select",
    "busca_termo_typed",
    "busca_termo_select",
]


def autocomplete_input(
    label: str,
    *,
    placeholder: str,
    key_prefix: str,
    sources: list[tuple[str, str]],
    default_value: str | None = None,
) -> str:
    """
    Renderiza input + dropdown de sugestões por prefixo.

    Se default_value for informado, o campo é pré-preenchido quando ainda não
    existe valor em session_state (ex.: filtro global da sidebar).

    Retorna o valor selecionado no dropdown; se nada for selecionado,
    retorna o texto digitado.
    """
    typed_key = f"{key_prefix}_typed"
    if typed_key not in st.session_state and default_value:
        st.session_state[typed_key] = default_value
    typed = st.text_input(label, placeholder=placeholder, key=typed_key)
    typed = typed.strip()
    if len(typed) < 2:
        return typed

    options = _fetch_suggestions(typed, sources=sources)
    if not options:
        st.caption("Sem sugestões para esse prefixo. Continue digitando.")
        return typed

    selected = st.selectbox(
        "Sugestões",
        options=["(manter texto digitado)"] + options,
        key=f"{key_prefix}_select",
    )
    if selected and selected != "(manter texto digitado)":
        return selected.strip()
    return typed

