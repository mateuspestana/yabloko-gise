# Author: Matheus C. Pestana

import streamlit as st

from app.lib.db import get_connection
from app.lib.search_ui import autocomplete_input
from app.lib.ui import render_footer

st.title("Análise financeira")
st.write("Meios de pagamento, totais e gift cards (dados do modelo Nuvem).")

_default = st.session_state.get("global_search_term") or ""
dsid = autocomplete_input(
    "DSID",
    placeholder="Ex.: 123456789",
    key_prefix="financeiro_dsid",
    sources=[
        ("ams_transactions_account", "person_id"),
        ("gcrm_account", "dsid"),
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

    cur.execute(
        """SELECT credit_card_name, card_last_four, card_expiration, card_type, card_bank_name, card_issuer_country,
                  actl_price_amt, estimated_total_amt, purchase_gift_card, create_ts
           FROM ams_transactions_account WHERE person_id = ? AND source_model = 'nuvem'
           ORDER BY create_ts DESC LIMIT 200""",
        (pid,),
    )
    rows = cur.fetchall()
    if rows:
        st.dataframe(
            [
                {
                    "Cartão": r[0], "Últimos 4": r[1], "Validade": r[2], "Tipo": r[3],
                    "Banco": r[4], "País emissor": r[5], "Preço": r[6], "Total est.": r[7],
                    "Gift card": r[8], "Data": r[9],
                }
                for r in rows
            ],
            width="stretch",
            hide_index=True,
        )
        # Resumo
        cur.execute(
            """SELECT COUNT(*), SUM(CAST(actl_price_amt AS REAL)) FROM ams_transactions_account
               WHERE person_id = ? AND source_model = 'nuvem' AND actl_price_amt IS NOT NULL AND actl_price_amt != '' AND actl_price_amt != '-'""",
            (pid,),
        )
        r = cur.fetchone()
        if r and r[0]:
            st.metric("Transações (Nuvem)", r[0])
            if r[1] is not None:
                st.metric("Soma preços (aprox.)", f"{r[1]:.2f}")
    else:
        st.info("Nenhuma transação do modelo Nuvem para este DSID. Os campos de cartão/gift card existem apenas nos arquivos MODELO_NUVEM.")

    conn.close()
except Exception as e:
    st.error(str(e))

render_footer()
