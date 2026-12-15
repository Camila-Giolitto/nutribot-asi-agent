"""Reporte de mensajes recibidos a Merry Shipmas.

PROVISORIO: falta el snippet oficial del dashboard de Fetch.ai. Mientras tanto
report_message() no envia nada. Nunca se reporta el texto del usuario ni secretos.
"""

from __future__ import annotations

import logging
import os

log = logging.getLogger(__name__)


def ingest_key() -> str | None:
    return os.getenv("MS_INGEST_KEY") or None


def report_message(agent_address: str, sender: str, msg_id: str) -> bool:
    """Reporta un mensaje recibido. Devuelve True si se envio."""
    if not ingest_key():
        return False
    # TODO: implementar con el snippet de Merry Shipmas (header X-MS-Ingest-Key).
    return False
