"""Sonda de paso cero: ¿responde Biwenger a las IP de Google Cloud?"""

from __future__ import annotations

from datetime import datetime, timezone

from ..client import BiwengerClient
from ..errors import BiwengerError
from .sessions import SessionRecord


async def run_probe(record: SessionRecord, *, client: BiwengerClient | None = None) -> dict:
    """Una consulta pública y otra privada. Sin reintentos propios ni cabeceras añadidas."""
    owns_client = client is None
    client = client or BiwengerClient(record.settings)
    report = {
        "public": "ok",
        "private": "not_checked",
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "token_expires_at": record.expires_at.isoformat() if record.expires_at else None,
    }
    try:
        try:
            await client.get_context(include_private=False)
        except BiwengerError as error:
            report["public"] = error.code
            return report
        try:
            result = (await client.get_context())["data"]
            if result["connection"] == "connected":
                report["private"] = "ok"
            elif result["connection"] == "private_unavailable":
                report["private"] = result["private_error"]["code"]
            else:
                report["private"] = "not_configured"
        except BiwengerError as error:
            report["private"] = error.code
        except Exception:
            # Sin mensaje ni detalle: podría arrastrar el token.
            report["private"] = "unexpected_error"
        return report
    finally:
        if owns_client:
            await client.close()
