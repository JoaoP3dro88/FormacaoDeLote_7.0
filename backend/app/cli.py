"""Ponto de entrada: sobe a API pela linha de comando."""
from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from urllib.parse import urlparse

import uvicorn

from app import APP_NAME, __version__
from app.config import load_settings
from app.main import create_app


def parse_origins(values: Sequence[str] | None) -> list[str]:
    """Valida os enderecos do frontend permitidos no CORS.

    Um endereco valido tem esquema + host (+ porta), SEM caminho e SEM barra final.
    Aceita valores separados por espaco e/ou virgula.
    """
    origins: list[str] = []
    for item in values or []:
        for raw in item.split(","):
            origin = raw.strip().rstrip("/")
            if not origin:
                continue
            parsed = urlparse(origin)
            if parsed.scheme not in ("http", "https") or not parsed.netloc or parsed.path:
                raise ValueError(
                    f"Origem CORS invalida: {raw.strip()!r}. "
                    "Use esquema + host, sem caminho (ex.: https://ct0devtefsrv01.br.bosch.com)"
                )
            origins.append(origin)
    return origins


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="FormacaoDeLote_api", description=f"API do {APP_NAME}")
    p.add_argument("--host", default="127.0.0.1", help="interface de rede (producao: 0.0.0.0)")
    p.add_argument("--port", type=int, default=8000, help="porta (padrao: 8000)")
    p.add_argument(
        "--cors-origins", nargs="*", default=[], help="enderecos do frontend, sem caminho"
    )
    p.add_argument("--version", action="version", version=f"{APP_NAME} {__version__}")
    return p


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        origins = parse_origins(args.cors_origins)
    except ValueError as exc:
        parser.error(str(exc))

    # workers=1: um unico processo, para a sincronizacao futura nao rodar em duplicidade
    uvicorn.run(
        create_app(load_settings(), origins),
        host=args.host,
        port=args.port,
        workers=1,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
