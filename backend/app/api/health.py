"""Endpoint de saude: confirma que o processo esta de pe."""
from __future__ import annotations

import time

from fastapi import APIRouter, Request

from app import APP_NAME, __version__
from app.config import Settings

router = APIRouter()


@router.get("/health")
def health(request: Request) -> dict:
    settings: Settings = request.app.state.settings
    return {
        "status": "ok",
        "app": APP_NAME,
        "version": __version__,
        "uptime_seconds": round(time.monotonic() - request.app.state.started_at),
        "databases": {
            "toolmgnt": {"configurado": settings.toolmgnt.is_configured},
            "pi": {"configurado": settings.pi.is_configured},
            "app": {"configurado": settings.app.is_configured},
        },
    }
