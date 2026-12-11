"""Entrada de `biwenger-remote`."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from ..errors import BiwengerError
from .login import is_interactive, run_login


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="biwenger-remote", description="Modo remoto de Biwenger MCP.")
    sub = parser.add_subparsers(dest="command", required=True)
    login = sub.add_parser("login", help="Inicia sesión en Biwenger y guarda el documento de sesión")
    login.add_argument("--user", required=True, help="Identificador del usuario (a-z, 0-9, guiones)")
    login.add_argument("--output", required=True, type=Path, help="Fichero de sesión a crear")
    args = parser.parse_args(argv)
    try:
        if args.command == "login":
            if not is_interactive():
                raise BiwengerError(
                    "terminal_required",
                    "Ejecuta login en un terminal interactivo. No pegues credenciales en el chat.",
                )
            asyncio.run(run_login(args.user, args.output))
        return 0
    except BiwengerError as error:
        print(json.dumps(error.public(), ensure_ascii=False), file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("Operación cancelada.", file=sys.stderr)
        return 130
    except Exception:
        print("No se pudo completar la operación.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
