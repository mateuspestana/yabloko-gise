# Author: Matheus C. Pestana
# Entrypoint do app Streamlit — navegação multi-página (st.Page + st.navigation).

import sys
from pathlib import Path

# Garante que a raiz do projeto está no path (para importar ingest)
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import streamlit as st

from app.lib.search_ui import SIDEBAR_CLEAR_KEYS, autocomplete_input
from app.lib.ui import render_footer

# Fontes para a busca global (mesmas da página Busca)
SIDEBAR_SEARCH_SOURCES = [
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
]

st.set_page_config(
    page_title="Yabloko — Análise Investigativa",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Páginas por seção
inicio = st.Page("pages/inicio.py", title="Início", icon=":material/home:", default=True)
ingestao = st.Page("pages/ingestao.py", title="Ingestão", icon=":material/upload_file:")
busca = st.Page("pages/busca.py", title="Busca", icon=":material/search:")
perfil = st.Page("pages/perfil.py", title="Perfil do investigado", icon=":material/person:")
timeline = st.Page("pages/timeline.py", title="Timeline", icon=":material/timeline:")
mapa_ips = st.Page("pages/mapa_ips.py", title="Mapa de IPs", icon=":material/router:")
mapa_disp = st.Page("pages/mapa_dispositivos.py", title="Mapa de dispositivos", icon=":material/smartphone:")
compras = st.Page("pages/compras_apps.py", title="Compras e apps", icon=":material/shopping_bag:")
financeiro = st.Page("pages/analise_financeira.py", title="Análise financeira", icon=":material/account_balance:")
invest_disp = st.Page("pages/investigacao_dispositivo.py", title="Investigação por dispositivo", icon=":material/fingerprint:")
rede_contas = st.Page("pages/rede_contas.py", title="Rede de contas", icon=":material/hub:")
alertas = st.Page("pages/alertas.py", title="Alertas e anomalias", icon=":material/warning:")
creditos = st.Page("pages/creditos.py", title="Créditos", icon=":material/info:")

with st.sidebar:
    st.title("Yabloko 🍎")
    st.write("Dashboard do sistema de análise investigativa de metadados Apple.")
    st.divider()
    st.subheader("Busca global")
    global_term = autocomplete_input(
        "Termo (DSID, e-mail, serial, IMEI, GUID, IP)",
        placeholder="Digite para buscar…",
        key_prefix="sidebar_search",
        sources=SIDEBAR_SEARCH_SOURCES,
        default_value=st.session_state.get("global_search_term"),
    )
    if global_term and global_term.strip():
        st.session_state["global_search_term"] = global_term.strip()
    if st.session_state.get("global_search_term"):
        st.caption(f"Filtro ativo: **{st.session_state['global_search_term']}**")
        if st.button("Limpar filtro", key="sidebar_clear_filter"):
            st.session_state["global_search_term"] = ""
            for key in SIDEBAR_CLEAR_KEYS:
                st.session_state.pop(key, None)
            st.rerun()
    st.divider()

nav = st.navigation(
    {
        "Início": [inicio],
        "Dados": [ingestao],
        "Investigação": [busca, perfil, timeline],
        "Análise": [mapa_ips, mapa_disp, compras, financeiro, invest_disp, rede_contas],
        "Sistema": [alertas, creditos],
    }
)

nav.run()
# Rodapé exibido após conteúdo da página (frame comum)
try:
    render_footer()
except Exception:
    pass
