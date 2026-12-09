from __future__ import annotations

import pytest

from app import db as modulo_db
from app.config import DbSettings
from app.db import ResultadoConexao, criar_engine, verificar_conexao

SENHA = "Se;gre}do"  # com ';' e '}' de proposito: caracteres que quebram connection strings


def banco(**alteracoes) -> DbSettings:
    base = {"host": "10.0.0.1", "port": 1433, "name": "Tool_Data", "user": "app", "password": SENHA}
    base.update(alteracoes)
    return DbSettings("APP_DB", **base)


def string_odbc(engine) -> str:
    """A connection string ODBC que o SQLAlchemy vai entregar ao driver."""
    return engine.dialect.create_connect_args(engine.url)[0][0]


def test_engine_nao_expoe_a_senha_ao_ser_impresso():
    engine = criar_engine(banco())
    assert SENHA not in repr(engine) and SENHA not in str(engine.url)
    assert "10.0.0.1" in repr(engine)


def test_string_odbc_tem_servidor_banco_e_tls():
    texto = string_odbc(criar_engine(banco()))
    assert "Server=10.0.0.1,1433" in texto
    assert "Database=Tool_Data" in texto
    assert "TrustServerCertificate=yes" in texto and "Encrypt=yes" in texto
    assert "ApplicationIntent" not in texto  # banco da aplicacao: leitura e escrita


def test_senha_com_ponto_e_virgula_e_protegida_na_string_odbc():
    texto = string_odbc(criar_engine(banco()))
    assert "PWD={Se;gre}}do}" in texto  # entre chaves, com '}' dobrado


def test_fonte_pede_intencao_somente_leitura():
    texto = string_odbc(criar_engine(banco(read_only=True)))
    assert "ApplicationIntent=ReadOnly" in texto


def test_pool_usa_os_tamanhos_pedidos():
    engine = criar_engine(banco(), pool_size=4, max_overflow=7)
    assert engine.pool.size() == 4


def test_banco_nao_configurado_nao_tenta_conectar():
    r = verificar_conexao(DbSettings("PI_DB"))
    assert r == ResultadoConexao(
        configurado=False,
        ok=False,
        faltando=["PI_DB_HOST", "PI_DB_NAME", "PI_DB_USER", "PI_DB_PASSWORD"],
    )


class _ConexaoFalsa:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, consulta):
        return self

    def one(self):
        return ("Tool_Data", "SRV01", "app")


class _EngineFalsa:
    def __init__(self, falha: Exception | None = None):
        self.falha = falha
        self.descartada = False

    def connect(self):
        if self.falha:
            raise self.falha
        return _ConexaoFalsa()

    def dispose(self):
        self.descartada = True


def test_conexao_bem_sucedida_informa_banco_servidor_e_usuario(monkeypatch):
    engine = _EngineFalsa()
    monkeypatch.setattr(modulo_db, "criar_engine", lambda *a, **k: engine)
    r = verificar_conexao(banco())
    assert (r.ok, r.banco, r.servidor, r.usuario) == (True, "Tool_Data", "SRV01", "app")
    assert engine.descartada


def test_falha_vira_resultado_e_a_senha_nunca_aparece(monkeypatch):
    engine = _EngineFalsa(RuntimeError(f"Login failed; senha usada: {SENHA}"))
    monkeypatch.setattr(modulo_db, "criar_engine", lambda *a, **k: engine)
    r = verificar_conexao(banco())
    assert r.ok is False and r.configurado is True
    assert SENHA not in r.erro and "***" in r.erro
    assert engine.descartada


def test_mensagem_de_erro_e_limitada():
    longo = RuntimeError("x" * 1000)
    assert len(modulo_db._mensagem_segura(longo, banco())) == 300


@pytest.mark.parametrize("campo", ["host", "name", "user", "password"])
def test_qualquer_campo_vazio_conta_como_nao_configurado(campo: str):
    assert not verificar_conexao(banco(**{campo: ""})).configurado
