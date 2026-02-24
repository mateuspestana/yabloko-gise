# Author: Matheus C. Pestana
# Componentes de UI comuns (rodapé com créditos).

import textwrap
from typing import Iterable, Mapping

import streamlit as st

CREDITS_TEXT = "Parceria GENI / UFF SR / RJ / PF"


def render_footer() -> None:
    # st.divider()
    # st.caption(CREDITS_TEXT)
    pass


def render_cards(
    items: list[Mapping[str, object]],
    *,
    cols: int = 3,
    max_items: int | None = None,
    header_key: str | None = None,
    subheader_key: str | None = None,
) -> None:
    """
    Renderiza uma grade simples de cards a partir de uma lista de dicionários.

    Cada card mostra chave/valor em formato compacto. Use helpers específicos
    (como render_device_cards) para layouts mais direcionados.
    """
    if not items:
        return

    data = items[: max_items or len(items)]
    n_cols = max(1, min(cols, 6))

    for i in range(0, len(data), n_cols):
        row = data[i : i + n_cols]
        cols_streamlit = st.columns(len(row))
        for col, item in zip(cols_streamlit, row):
            with col:
                # Layout com header/subheader opcional; se não houver header_key,
                # mantém o comportamento compacto original.
                if header_key:
                    header_value = str(item.get(header_key, "") or "").strip()
                    subheader_value = (
                        str(item.get(subheader_key, "") or "").strip() if subheader_key else ""
                    )
                    body_keys = [
                        k for k in item.keys() if k not in {header_key, subheader_key}
                    ]
                    body_lines = [
                        f"<b>{k}</b>: {item.get(k, '')}" for k in body_keys if item.get(k, "") not in (None, "")
                    ]
                    body_html = "<br/>".join(body_lines)
                    st.markdown(
                        textwrap.dedent(
                            f"""
                            <div style="border: 1px solid #444; border-radius: 6px; padding: 0.5rem 0.75rem; margin-bottom: 0.75rem;">
                              <div style="font-weight: 600; font-size: 0.9rem; margin-bottom: 0.1rem;">{header_value}</div>
                              <div style="font-size: 0.8rem; color: #bbb; margin-bottom: 0.35rem;">{subheader_value}</div>
                              <div style="font-size: 0.8rem; line-height: 1.2;">
                                {body_html}
                              </div>
                            </div>
                            """
                        ),
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        textwrap.dedent(
                            f"""
                            <div style="border: 1px solid #444; border-radius: 6px; padding: 0.5rem 0.75rem; margin-bottom: 0.75rem;">
                              <div style="font-size: 0.85rem;">
                                {"<br/>".join(f"<b>{k}</b>: {item.get(k, '')}" for k in item.keys())}
                              </div>
                            </div>
                            """
                        ),
                        unsafe_allow_html=True,
                    )


def render_device_cards(
    devices: Iterable[Mapping[str, object]],
    *,
    cols: int = 3,
    max_items: int | None = 30,
) -> None:
    """
    Renderiza uma grade de cards para dispositivos Apple.

    Espera chaves usuais como:
    - serial_number
    - marketing_part_number / product_description
    - imei_number
    - customer_name / first_name + last_name
    - purchase_date / date_reg_received
    """
    devices = list(devices)
    if not devices:
        return

    data = devices[: max_items or len(devices)]
    n_cols = max(1, min(cols, 5))

    for i in range(0, len(data), n_cols):
        row = data[i : i + n_cols]
        cols_streamlit = st.columns(len(row))
        for col, dev in zip(cols_streamlit, row):
            serial = dev.get("serial_number") or dev.get("SERIAL_NR") or dev.get("serial_nr")
            model = dev.get("marketing_part_number") or dev.get("product_description")
            imei = dev.get("imei_number") or dev.get("IMEI")
            name = dev.get("customer_name") or dev.get("contact_name")
            first = dev.get("first_name")
            last = dev.get("last_name")
            if first or last:
                name = f"{first or ''} {last or ''}".strip() or name
            email = dev.get("email_address")
            purchase = dev.get("purchase_date")
            reg_date = dev.get("date_reg_received")

            header = serial or "(serial desconhecido)"
            subtitle = str(model or "").strip()

            details: list[str] = []
            if imei:
                details.append(f"IMEI: {imei}")
            if name:
                details.append(f"Nome: {name}")
            if email:
                details.append(f"E-mail: {email}")
            if purchase:
                details.append(f"Compra: {purchase}")
            if reg_date:
                details.append(f"Registro: {reg_date}")
            details_html = "<br/>".join(details)

            with col:
                st.markdown(
                    textwrap.dedent(
                        f"""
                        <div style="border: 1px solid #444; border-radius: 6px; padding: 0.5rem 0.75rem; margin-bottom: 0.75rem;">
                          <div style="font-weight: 600; font-size: 0.9rem; margin-bottom: 0.1rem;">{header}</div>
                          <div style="font-size: 0.8rem; color: #bbb; margin-bottom: 0.35rem;">{subtitle}</div>
                          <div style="font-size: 0.8rem; line-height: 1.2;">
                            {details_html}
                          </div>
                        </div>
                        """
                    ),
                    unsafe_allow_html=True,
                )
