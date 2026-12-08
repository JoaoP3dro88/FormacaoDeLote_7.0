from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.config import DbSettings, Settings
from app.main import create_app

ORIGEM = "https://ct0devtefsrv01.br.bosch.com"


@pytest.fixture()
def settings() -> Settings:
    return Settings(
        toolmgnt=DbSettings("TOOLMGNT_DB", read_only=True),
        pi=DbSettings("PI_DB", read_only=True),
        app=DbSettings("APP_DB"),
    )


def test_health_responde_ok_e_informa_os_bancos(settings: Settings):
    resp = TestClient(create_app(settings)).get("/health")
    assert resp.status_code == 200
    corpo = resp.json()
    assert corpo["status"] == "ok" and corpo["app"] == "FormacaoDeLote"
    assert corpo["databases"]["toolmgnt"] == {"configurado": False}


def test_health_nao_vaza_senha():
    configurado = {"host": "h", "name": "n", "user": "u"}
    s = Settings(
        toolmgnt=DbSettings("TOOLMGNT_DB", password="segredo-1", **configurado),
        pi=DbSettings("PI_DB", password="segredo-2", **configurado),
        app=DbSettings("APP_DB", password="segredo-3", **configurado),
    )
    texto = TestClient(create_app(s)).get("/health").text
    assert "segredo" not in texto
    assert texto.count('"configurado":true') == 3


def test_cors_libera_somente_a_origem_configurada(settings: Settings):
    client = TestClient(create_app(settings, [ORIGEM]))
    permitida = client.get("/health", headers={"Origin": ORIGEM})
    outra = client.get("/health", headers={"Origin": "https://outro.exemplo"})
    assert permitida.headers.get("access-control-allow-origin") == ORIGEM
    assert "access-control-allow-origin" not in outra.headers


def test_cors_tambem_nas_respostas_de_erro_500(settings: Settings):
    app = create_app(settings, [ORIGEM])

    @app.get("/boom")
    def boom():
        raise RuntimeError("falha de teste")

    client = TestClient(app, raise_server_exceptions=False)
    resp = client.get("/boom", headers={"Origin": ORIGEM})
    assert resp.status_code == 500
    assert resp.headers.get("access-control-allow-origin") == ORIGEM
