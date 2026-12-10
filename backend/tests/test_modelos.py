from __future__ import annotations

from datetime import datetime

import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.dialects import mssql
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateIndex, CreateTable

from app.storage.modelos import (
    Base,
    CorrecaoQuantidade,
    FormacaoFerramenta,
    Ocorrencia,
)

AGORA = datetime(2026, 12, 9, 9, 43, 21)


@pytest.fixture()
def sessao():
    """Banco SQLite em memoria com todas as tabelas, so para os testes."""
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        yield s


def ocorrencia(tool: str = "X", status: str = "Aberta") -> Ocorrencia:
    return Ocorrencia(
        tool=tool, status=status, q_no_momento=-7, momento=AGORA, detectada_em=AGORA
    )


def test_cria_as_cinco_tabelas_do_desenho():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    assert set(inspect(engine).get_table_names()) == {
        "formacao_ferramenta",
        "ordem_afiacao",
        "movimento_aplicado",
        "correcao_quantidade",
        "ocorrencia",
    }


def test_ferramenta_nova_comeca_com_q_zero_e_na_lista(sessao: Session):
    sessao.add(FormacaoFerramenta(tool="X", ultima_atualizacao=AGORA, primeira_vez_em=AGORA))
    sessao.commit()
    f = sessao.get(FormacaoFerramenta, "X")
    assert f.q == 0 and f.na_lista is True and f.prioridade is None


def test_prioridade_invalida_e_recusada_pelo_banco(sessao: Session):
    sessao.add(
        FormacaoFerramenta(
            tool="X", ultima_atualizacao=AGORA, primeira_vez_em=AGORA, prioridade="P9"
        )
    )
    with pytest.raises(IntegrityError):
        sessao.commit()


def test_so_pode_haver_uma_ocorrencia_aberta_por_ferramenta(sessao: Session):
    sessao.add_all([ocorrencia("X"), ocorrencia("X")])
    with pytest.raises(IntegrityError):
        sessao.commit()


def test_depois_de_corrigida_uma_nova_ocorrencia_pode_abrir(sessao: Session):
    sessao.add(CorrecaoQuantidade(
        tool="X", q_antes=-7, q_depois=10, usuario="joao", corrigida_em=AGORA
    ))
    sessao.add_all([ocorrencia("X", "Corrigida"), ocorrencia("X", "Aberta")])
    sessao.commit()  # nao levanta erro
    assert sessao.query(Ocorrencia).count() == 2


def test_ferramentas_diferentes_podem_ter_ocorrencia_aberta_ao_mesmo_tempo(sessao: Session):
    sessao.add_all([ocorrencia("X"), ocorrencia("Y")])
    sessao.commit()
    assert sessao.query(Ocorrencia).count() == 2


def test_status_invalido_de_ocorrencia_e_recusado(sessao: Session):
    sessao.add(ocorrencia("X", "Normalizada"))
    with pytest.raises(IntegrityError):
        sessao.commit()


def test_ddl_do_sql_server_usa_os_tipos_esperados():
    dialeto = mssql.dialect()
    tabelas = Base.metadata.tables.values()
    ddl = "\n".join(str(CreateTable(t).compile(dialect=dialeto)) for t in tabelas)
    assert "tool NVARCHAR(100) NOT NULL" in ddl
    assert "DATETIME2(3)" in ddl
    assert "id BIGINT NOT NULL IDENTITY" in ddl
    assert "DEFAULT 0" in ddl and "DEFAULT '0'" not in ddl


def test_indice_unico_filtrado_no_sql_server():
    indice = next(
        i for t in Base.metadata.tables.values() for i in t.indexes
        if i.name == "ux_ocorrencia_aberta_por_tool"
    )
    ddl = str(CreateIndex(indice).compile(dialect=mssql.dialect()))
    assert "CREATE UNIQUE INDEX" in ddl and "WHERE status = 'Aberta'" in ddl
