from __future__ import annotations

import io
from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect

from app.storage.modelos import Base

RAIZ_BACKEND = Path(__file__).resolve().parents[1]

TABELAS = {
    "formacao_ferramenta",
    "ordem_afiacao",
    "movimento_aplicado",
    "correcao_quantidade",
    "ocorrencia",
}


@pytest.fixture()
def banco(tmp_path: Path):
    """(configuracao do Alembic, URL) apontando para um SQLite temporario."""
    url = f"sqlite:///{tmp_path / 'teste.db'}"
    cfg = Config(str(RAIZ_BACKEND / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", url)
    return cfg, url


def test_ha_uma_unica_linha_de_migracoes(banco):
    cfg, _ = banco
    assert len(ScriptDirectory.from_config(cfg).get_heads()) == 1


def test_upgrade_cria_as_tabelas_do_desenho(banco):
    cfg, url = banco
    command.upgrade(cfg, "head")
    nomes = set(inspect(create_engine(url)).get_table_names())
    assert nomes == TABELAS | {"alembic_version"}


def test_migracao_e_modelos_dizem_a_mesma_coisa(banco):
    """Se alguem alterar os modelos e esquecer a migracao (ou o contrario), este teste falha."""
    cfg, url = banco
    command.upgrade(cfg, "head")
    with create_engine(url).connect() as conexao:
        contexto = MigrationContext.configure(conexao, opts={"compare_type": True})
        assert compare_metadata(contexto, Base.metadata) == []


def test_downgrade_remove_todas_as_tabelas(banco):
    cfg, url = banco
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")
    assert set(inspect(create_engine(url)).get_table_names()) == {"alembic_version"}


def test_upgrade_duas_vezes_nao_quebra(banco):
    cfg, url = banco
    command.upgrade(cfg, "head")
    command.upgrade(cfg, "head")  # ja esta na ultima: nao faz nada
    assert TABELAS <= set(inspect(create_engine(url)).get_table_names())


def test_script_sql_para_o_sql_server(banco):
    """Gera o T-SQL (modo --sql) sem conectar em banco nenhum."""
    cfg, _ = banco
    cfg.set_main_option("sqlalchemy.url", "mssql+pyodbc://")
    cfg.output_buffer = io.StringIO()
    command.upgrade(cfg, "head", sql=True)
    sql = cfg.output_buffer.getvalue()
    assert "CREATE TABLE formacao_ferramenta" in sql
    assert "tool NVARCHAR(100) NOT NULL" in sql and "DATETIME2(3)" in sql
    assert "CREATE UNIQUE INDEX ux_ocorrencia_aberta_por_tool" in sql
    assert "WHERE status = 'Aberta'" in sql
    assert "INSERT INTO alembic_version" in sql




def test_nomes_das_restricoes_check_batem_com_os_dos_modelos(banco):
    """Regressao: a convencao de nomes ja inclui o prefixo; nomes duplicados sao um erro."""
    cfg, _ = banco
    cfg.set_main_option("sqlalchemy.url", "mssql+pyodbc://")
    cfg.output_buffer = io.StringIO()
    command.upgrade(cfg, "head", sql=True)
    sql = cfg.output_buffer.getvalue()
    esperados = {
        "ck_formacao_ferramenta_prioridade",
        "ck_movimento_aplicado_tipo",
        "ck_ocorrencia_status",
    }
    achados = {linha.split()[1] for linha in sql.splitlines() if "CONSTRAINT ck_" in linha}
    assert achados == esperados
