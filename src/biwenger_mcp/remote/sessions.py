"""Documento de sesión de un usuario del modo remoto."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime

from pydantic import SecretStr

from ..config import Settings
from ..errors import BiwengerError

USER_PATTERN = r"[a-z0-9-]{1,32}"
SESSION_VERSION = 1


def _invalid() -> BiwengerError:
    return BiwengerError("invalid_config", "El documento de sesión no es válido.")


def _parse_date(value) -> datetime:
    if not isinstance(value, str):
        raise ValueError()
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError()
    return parsed


@dataclass(frozen=True)
class SessionRecord:
    user: str
    settings: Settings
    logged_in_at: datetime
    expires_at: datetime | None

    def to_json(self) -> str:
        """Incluye el token: es el contenido del documento. Nunca la contraseña ni el correo."""
        settings = self.settings
        document = {
            "version": SESSION_VERSION,
            "user": self.user,
            "logged_in_at": self.logged_in_at.isoformat(),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "settings": {
                "token": settings.token.get_secret_value() if settings.token else None,
                "league_id": settings.league_id,
                "user_id": settings.user_id,
                "client_version": settings.client_version,
                "score_id": settings.score_id,
                "league_settings_confirmed": settings.league_settings_confirmed,
            },
        }
        return json.dumps(document, indent=2, ensure_ascii=False)

    @classmethod
    def from_json(cls, text: str) -> SessionRecord:
        try:
            data = json.loads(text)
            if (
                not isinstance(data, dict)
                or type(data.get("version")) is not int
                or data["version"] != SESSION_VERSION
            ):
                raise ValueError()
            user = data.get("user")
            if not isinstance(user, str) or not re.fullmatch(USER_PATTERN, user):
                raise ValueError()
            raw = data.get("settings")
            if not isinstance(raw, dict):
                raise ValueError()
            settings = Settings.model_validate(
                {**raw, "token": SecretStr(raw["token"]) if raw.get("token") else None}
            )
            expires = data.get("expires_at")
            return cls(
                user=user,
                settings=settings,
                logged_in_at=_parse_date(data.get("logged_in_at")),
                expires_at=_parse_date(expires) if expires is not None else None,
            )
        except Exception:
            # Sin detalle del error original: podría arrastrar el token.
            raise _invalid() from None
