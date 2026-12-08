"""Fabrica da aplicacao FastAPI."""
from __future__ import annotations

import logging
import time
from collections.abc import Sequence

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import APP_NAME, __version__
from app.api import health
from app.config import Settings

logger = logging.getLogger("formacao")


def create_app(settings: Settings, cors_origins: Sequence[str] = ()) -> FastAPI:
    app = FastAPI(title=APP_NAME, version=__version__)
    app.state.settings = settings
    app.state.started_at = time.monotonic()

    @app.middleware("http")
    async def captura_erros(request: Request, call_next):
        # Transforma erros nao tratados em resposta 500 DENTRO da pilha, para o CORS
        # (registrado depois, logo mais externo) ainda anexar os cabecalhos. Sem isso,
        # o navegador mostra "erro de CORS" no lugar do erro real.
        try:
            return await call_next(request)
        except Exception:
            logger.exception("Erro nao tratado em %s %s", request.method, request.url.path)
            return JSONResponse({"detail": "Erro interno do servidor"}, status_code=500)

    # SEMPRE o ultimo add_middleware: e a camada mais externa.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(cors_origins),
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router)
    return app
