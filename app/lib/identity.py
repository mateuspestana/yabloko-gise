from __future__ import annotations

from collections.abc import Iterable
from typing import Any

import sqlite3


def get_identity_labels(
    conn: sqlite3.Connection,
    dsids: Iterable[str],
) -> dict[str, dict[str, Any]]:
    """
    Retorna rótulos básicos (nome/e-mail) para uma lista de DSIDs.

    Prioriza `gcrm_account` (customer_name, email_address) e complementa
    com e-mail de `ams_subscriber_account` quando disponível.
    """
    result: dict[str, dict[str, Any]] = {}

    dsid_list = sorted({str(d).strip() for d in dsids if str(d).strip()})
    if not dsid_list:
        return result

    cur = conn.cursor()

    # Fonte principal: GCRM Account
    placeholders = ",".join("?" * len(dsid_list))
    cur.execute(
        f"""
        SELECT dsid, customer_name, email_address
        FROM gcrm_account
        WHERE dsid IN ({placeholders})
        """,
        dsid_list,
    )
    for dsid, name, email in cur.fetchall():
        key = str(dsid)
        result[key] = {
            "nome": (name or "") or None,
            "email": (email or "") or None,
        }

    # Complementa com e-mail do AMS Subscriber (quando existir)
    cur.execute(
        f"""
        SELECT person_id, email_addr_txt
        FROM ams_subscriber_account
        WHERE person_id IN ({placeholders})
        """,
        dsid_list,
    )
    for person_id, email in cur.fetchall():
        key = str(person_id)
        if key not in result:
            result[key] = {"nome": None, "email": None}
        if email:
            # não sobrescreve se já houver um e-mail de melhor qualidade
            result[key].setdefault("email", email)

    return result

