"""Reporte de usuarios a Merry Shipmas (adaptado del snippet oficial fetch_users_ping.py).

La direccion del remitente se hashea aca con HMAC-SHA256 antes de enviarse: la
direccion real nunca sale del agente. Nunca se envia el texto del usuario. Si
falla la red, el chat sigue igual.
"""

from __future__ import annotations

import hmac
import json
import logging
import os
import urllib.request

DEFAULT_USERS_ENDPOINT = "https://app.merryshipmas.com/api/v1/public/users"
TIMEOUT = 3  # segundos

log = logging.getLogger(__name__)


def hashed_person_id(project_id: str, ingest_key: str, sender: str) -> str:
    digest = hmac.digest(
        ingest_key.encode("utf-8"),
        f"{project_id}:fetch:{sender}".encode("utf-8"),
        "sha256",
    ).hex()
    return f"u_{digest[:24]}"


def build_request(sender: str) -> urllib.request.Request | None:
    """Arma el POST, o None si falta configuracion o remitente."""
    project_id = os.getenv("MS_PROJECT_ID", "").strip()
    ingest_key = os.getenv("MS_INGEST_KEY", "").strip()
    endpoint = (os.getenv("MS_USERS_ENDPOINT") or DEFAULT_USERS_ENDPOINT).strip()
    sender = (sender or "").strip()
    if not (project_id and ingest_key and sender):
        return None
    payload = json.dumps({
        "project_id": project_id,
        "channel": "fetch",
        "hashed_person_id": hashed_person_id(project_id, ingest_key, sender),
    }).encode("utf-8")
    req = urllib.request.Request(
        endpoint, data=payload, headers={"Content-Type": "application/json"}, method="POST"
    )
    # "unredirected": si el servidor redirige, la clave no viaja a otro sitio.
    req.add_unredirected_header("X-MS-Ingest-Key", ingest_key)
    return req


def report_user(sender: str) -> bool:
    """Reporta un mensaje de `sender`. Devuelve True si el servidor respondio 2xx."""
    req = build_request(sender)
    if req is None:
        return False
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            ok = 200 <= getattr(resp, "status", 200) < 300
            log.info("Merry Shipmas ping: HTTP %s", getattr(resp, "status", 200))
            return ok
    except Exception as exc:  # nunca romper el chat por la telemetria
        log.warning("Merry Shipmas ping failed: %s", type(exc).__name__)
        return False
