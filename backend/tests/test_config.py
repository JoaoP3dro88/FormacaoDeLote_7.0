from __future__ import annotations

from pathlib import Path

import pytest

from app import config
from app.config import DbSettings

VARIAVEIS = (
    "TOOLMGNT_DB_HOST", "TOOLMGNT_DB_PORT", "TOOLMGNT_DB_NAME", "TOOLMGNT_DB_USER",
    "TOOLMGNT_DB_PASSWORD", "PI_DB_HOST", "PI_DB_PORT", "PI_DB_NAME", "PI_DB_USER",
    "PI_DB_PASSWORD", "APP_DB_HOST", "APP_DB_PORT", "APP_DB_NAME", "APP_DB_USER",
    "APP_DB_PASSWORD", "DB_DRIVER", "DB_TRUST_SERVER_CERT", "SYNC_INTERVAL_SECONDS",
)  # fmt: skip


@pytest.fixture()
def ambiente_limpo(tmp_path: Path, monkeypatch) -> Path:
    """Pasta base temporaria, sem nenhuma variavel de banco no ambiente."""
    for nome in VARIAVEIS:
        monkeypatch.delenv(nome, raising=False)
    monkeypatch.setattr(config, "get_base_dir", lambda: tmp_path)
    return tmp_path


def test_missing_diz_quais_variaveis_faltam():
    assert DbSettings("TOOLMGNT_DB").missing() == [
        "TOOLMGNT_DB_HOST", "TOOLMGNT_DB_NAME", "TOOLMGNT_DB_USER", "TOOLMGNT_DB_PASSWORD",
    ]  # fmt: skip
    assert not DbSettings("PI_DB").is_configured


def test_senha_nao_aparece_no_repr():
    db = DbSettings("APP_DB", host="h", name="n", user="u", password="Segredo!")
    assert "Segredo!" not in repr(db)


def test_load_settings_le_os_tres_bancos_do_env(ambiente_limpo: Path):
    (ambiente_limpo / ".env").write_text(
        "TOOLMGNT_DB_HOST=tm\nTOOLMGNT_DB_NAME=ToolMGNT\nTOOLMGNT_DB_USER=u1\nTOOLMGNT_DB_PASSWORD=p1\n"
        "PI_DB_HOST=pi\nPI_DB_NAME=PlanoIndustrial\nPI_DB_USER=u2\nPI_DB_PASSWORD=p2\n"
        "APP_DB_HOST=app\nAPP_DB_PORT=1500\nAPP_DB_NAME=Tool_Data\nAPP_DB_USER=u3\nAPP_DB_PASSWORD=p3\n"
    )
    s = config.load_settings()
    assert (s.toolmgnt.host, s.pi.host, s.app.host) == ("tm", "pi", "app")
    assert s.app.port == 1500 and s.toolmgnt.port == 1433
    assert s.toolmgnt.is_configured and s.pi.is_configured and s.app.is_configured


def test_somente_leitura_vale_para_as_fontes(ambiente_limpo: Path):
    s = config.load_settings()
    assert s.toolmgnt.read_only and s.pi.read_only
    assert not s.app.read_only


def test_variavel_do_ambiente_vence_o_arquivo_env(ambiente_limpo: Path, monkeypatch):
    (ambiente_limpo / ".env").write_text("APP_DB_HOST=do-arquivo\n")
    monkeypatch.setenv("APP_DB_HOST", "do-ambiente")
    assert config.load_settings().app.host == "do-ambiente"


def test_valores_invalidos_caem_no_padrao(ambiente_limpo: Path):
    (ambiente_limpo / ".env").write_text("SYNC_INTERVAL_SECONDS=abc\nAPP_DB_PORT=xyz\n")
    s = config.load_settings()
    assert s.sync_interval_seconds == 10 and s.app.port == 1433
