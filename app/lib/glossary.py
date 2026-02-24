# Author: Matheus C. Pestana
# Glossário de termos esotéricos usados no app, derivado de DATA.md/Guias.

from __future__ import annotations

from typing import Iterable

import streamlit as st

GLOSSARY: dict[str, str] = {
    "DSID": "Identificador numérico único de uma conta Apple ID — a 'identidade digital' do usuário na Apple. É o elo principal entre tabelas.",
    "Person ID": "Outro nome para DSID — identificador da conta Apple ID nos sistemas Apple Media Services.",
    "GUID": "Identificador único global do dispositivo físico (UDID). Permite rastrear o aparelho mesmo se a conta mudar.",
    "UDID": "Unique Device ID — mesmo conceito de GUID neste contexto.",
    "SERIAL_NR": "Número de série do hardware do dispositivo Apple.",
    "serial number": "Número de série do hardware do dispositivo Apple.",
    "IMEI": "Identificador internacional do equipamento móvel, registrado pela operadora a cada chamada/conexão.",
    "MEID": "Mobile Equipment Identifier — variante do IMEI usada em algumas redes.",
    "ADAM ID": "Identificador de conteúdo digital na Apple (app, música, livro, filme, etc.).",
    "AMS": "Apple Media Services — plataforma de compras digitais (App Store, iTunes, Apple TV+, etc.).",
    "GCRM": "Global Customer Relationship Management — cadastro de produtos Apple registrados/instalados.",
    "iDMS": "Identity Management System — sistema de autenticação da Apple; registra cada login.",
    "store_front_name": "País/região da loja Apple usada na transação; indica onde o dispositivo estava configurado.",
    "ip_addr_txt": "Endereço IP do dispositivo na transação/atividade.",
    "login_machine_ip_addr_txt": "Endereço IP da máquina/dispositivo no momento do login (iDMS Signons).",
    "client_ip_nr": "Endereço IP do cliente em atividades no portal My Apple ID / iForgot.",
    "ip_address_txt": "Endereço IP do dispositivo em sessões de Game Center.",
    "global_unique_id": "GUID/UDID do dispositivo associado à transação/download.",
    "content_group": "Categoria do conteúdo (app, música, livro, filme, assinatura, etc.).",
    "failed_signon_ind": "Indicador de login falho (1 = falha, 0 = sucesso) em iDMS Signons.",
    "card_last_four": "Últimos 4 dígitos do cartão utilizado (modelo Nuvem).",
    "card_issuer_country": "País de emissão do cartão de pagamento.",
}


def render_glossary(terms: Iterable[str]) -> None:
    """Renderiza captions com explicações dos termos informados, se conhecidos."""
    shown = []
    for term in terms:
        desc = GLOSSARY.get(term)
        if not desc:
            # tentar chave em variação simples
            desc = GLOSSARY.get(term.upper()) or GLOSSARY.get(term.lower()) or GLOSSARY.get(term.title())
        if desc:
            st.caption(f"**{term}**: {desc}")
            shown.append(term)

    # Não retorna nada; apenas escreve na página

