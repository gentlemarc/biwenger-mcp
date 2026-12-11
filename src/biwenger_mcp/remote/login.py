"""Login por terminal: genera el documento de sesión de un usuario remoto."""

from __future__ import annotations

import base64
import getpass
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from ..auth import AuthenticationClient
from ..errors import BiwengerError
from .sessions import USER_PATTERN, SessionRecord


def token_expiry(token: str) -> datetime | None:
    """Lee `exp` de un JWT sin verificar la firma; None si no se puede saber."""
    parts = token.split(".")
    if len(parts) != 3:
        return None
    try:
        padded = parts[1] + "=" * (-len(parts[1]) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")))
    except Exception:
        return None
    exp = payload.get("exp") if isinstance(payload, dict) else None
    if type(exp) is not int or exp <= 0:
        return None
    try:
        return datetime.fromtimestamp(exp, timezone.utc)
    except (OverflowError, OSError, ValueError):
        return None


def _write_private(path: Path, text: str) -> None:
    descriptor, temporary = tempfile.mkstemp(prefix=".session-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            if hasattr(os, "fchmod"):
                os.fchmod(output.fileno(), 0o600)
            output.write(text)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _index(text: str, size: int) -> int:
    number = int(text.strip())
    if not 1 <= number <= size:
        raise IndexError()
    return number - 1


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


async def run_login(
    user: str,
    output: Path,
    *,
    auth: AuthenticationClient | None = None,
    ask=input,
    ask_secret=getpass.getpass,
    now=_utc_now,
) -> SessionRecord:
    if not re.fullmatch(USER_PATTERN, user):
        raise BiwengerError(
            "invalid_config", "El usuario solo admite minúsculas, números y guiones (máx. 32)."
        )
    if output.exists() or output.is_symlink():
        raise BiwengerError(
            "output_exists", "El fichero de salida ya existe; elige otra ruta o bórralo."
        )
    if not output.parent.is_dir():
        raise BiwengerError(
            "invalid_config", "La carpeta del fichero de salida no existe; créala o elige otra ruta."
        )
    owns_auth = auth is None
    client = auth or AuthenticationClient()
    try:
        email = ask("Correo de Biwenger: ").strip()
        password = ask_secret("Contraseña de Biwenger (oculta): ")
        try:
            session = await client.authenticate(email, password)
        finally:
            password = ""
        if not session.leagues:
            raise BiwengerError(
                "no_compatible_league",
                "No hay ligas compatibles: se admite LaLiga con fichajes Clásica y puntuación predefinida.",
            )
        if len(session.leagues) == 1:
            choice = session.leagues[0]
        else:
            print("Ligas disponibles:")
            for number, league in enumerate(session.leagues, start=1):
                public = league.public()
                print(f"  {number}. {public['name']} ({public['score_name']})")
            try:
                choice = session.leagues[_index(ask("Número de la liga: "), len(session.leagues))]
            except (ValueError, IndexError):
                raise BiwengerError("invalid_league", "Esa liga no está en la lista.") from None
        settings = await client.verify(session, choice)
        expires_at = token_expiry(session.token.get_secret_value())
        record = SessionRecord(user, settings, now(), expires_at)
        _write_private(output, record.to_json())
    finally:
        if owns_auth:
            await client.close()
    print(f"Sesión de «{user}» guardada en {output} con permisos 600.")
    if expires_at is not None:
        print(f"El token caduca el {expires_at.isoformat()}.")
    else:
        print("No se puede saber cuándo caduca este token: no lleva fecha dentro.")
    return record


def is_interactive() -> bool:
    return sys.stdin.isatty()
