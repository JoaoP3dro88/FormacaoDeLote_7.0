"""Tabelas do banco da aplicacao (Tool_Data).

Todas as datas sao horario local, sem fuso, como as das fontes.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    SmallInteger,
    String,
    Unicode,
    text,
)
from sqlalchemy.dialects.mssql import DATETIME2
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Nomes previsiveis para chaves, indices e checks (facilita alterar tabelas no SQL Server).
NOMES = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

# DATETIME2(3) no SQL Server: precisao de milissegundos, como a DataAbertura das ordens.
Momento = DateTime().with_variant(DATETIME2(3), "mssql")
# Chave autoincremento grande; no SQLite (usado nos testes) precisa ser INTEGER para funcionar.
IdGrande = BigInteger().with_variant(Integer(), "sqlite")


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NOMES)


class FormacaoFerramenta(Base):
    """Tabela principal: uma linha por ferramenta, com Q, a ultima atualizacao e a prioridade."""

    __tablename__ = "formacao_ferramenta"
    __table_args__ = (
        CheckConstraint(
            "prioridade IS NULL OR prioridade IN ('P0','P1','P2','P3','P4','P5')",
            name="prioridade",
        ),
    )

    tool: Mapped[str] = mapped_column(Unicode(100), primary_key=True)
    q: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    ultima_atualizacao: Mapped[datetime] = mapped_column(Momento, nullable=False)
    primeira_vez_em: Mapped[datetime] = mapped_column(Momento, nullable=False)
    na_lista: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("1"))
    # resultado do calculo de prioridade (prioridade vazia = nao foi possivel calcular)
    prioridade: Mapped[str | None] = mapped_column(String(2))
    caminho: Mapped[int | None] = mapped_column(SmallInteger)
    tipo_ajuste: Mapped[int | None] = mapped_column(SmallInteger)
    lote_recalculado: Mapped[int | None] = mapped_column(Integer)
    motivo: Mapped[str | None] = mapped_column(Unicode(200))
    campos: Mapped[str | None] = mapped_column(Unicode(200))
    calculado_em: Mapped[datetime | None] = mapped_column(Momento)


class OrdemAfiacao(Base):
    """Ordem de afiacao, para rastreabilidade: quantidade na abertura e no fechamento."""

    __tablename__ = "ordem_afiacao"
    __table_args__ = (Index("ix_ordem_afiacao_tool_data_abertura", "tool", "data_abertura"),)

    id_ordem: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    tool: Mapped[str] = mapped_column(Unicode(100), nullable=False)
    nro_ordem_sap: Mapped[str | None] = mapped_column(Unicode(50))
    qtd_inicial: Mapped[int] = mapped_column(Integer, nullable=False)
    qtd_fechamento: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(Unicode(20), nullable=False)
    data_abertura: Mapped[datetime] = mapped_column(Momento, nullable=False)
    data_fechamento: Mapped[datetime | None] = mapped_column(Momento)
    lida_em: Mapped[datetime] = mapped_column(Momento, nullable=False)
    atualizada_em: Mapped[datetime] = mapped_column(Momento, nullable=False)


class MovimentoAplicado(Base):
    """Trilha de auditoria: cada movimento que entrou na conta de Q, e o Q logo depois."""

    __tablename__ = "movimento_aplicado"
    __table_args__ = (
        CheckConstraint("tipo IN ('entrada','saida')", name="tipo"),
        Index("ix_movimento_aplicado_tool_momento", "tool", "momento"),
    )

    id: Mapped[int] = mapped_column(IdGrande, primary_key=True, autoincrement=True)
    tool: Mapped[str] = mapped_column(Unicode(100), nullable=False)
    tipo: Mapped[str] = mapped_column(String(10), nullable=False)
    quantidade: Mapped[int] = mapped_column(Integer, nullable=False)
    momento: Mapped[datetime] = mapped_column(Momento, nullable=False)
    id_ordem: Mapped[int | None] = mapped_column(Integer)  # nas saidas
    usuario: Mapped[str | None] = mapped_column(Unicode(100))  # nas entradas
    q_apos: Mapped[int] = mapped_column(Integer, nullable=False)
    aplicado_em: Mapped[datetime] = mapped_column(Momento, nullable=False)


class CorrecaoQuantidade(Base):
    """Correcao manual de Q: define o novo valor e passa a ser o ponto de partida da conta."""

    __tablename__ = "correcao_quantidade"
    __table_args__ = (Index("ix_correcao_quantidade_tool_corrigida_em", "tool", "corrigida_em"),)

    id: Mapped[int] = mapped_column(IdGrande, primary_key=True, autoincrement=True)
    tool: Mapped[str] = mapped_column(Unicode(100), nullable=False)
    q_antes: Mapped[int] = mapped_column(Integer, nullable=False)
    q_depois: Mapped[int] = mapped_column(Integer, nullable=False)
    usuario: Mapped[str] = mapped_column(Unicode(100), nullable=False)
    motivo: Mapped[str | None] = mapped_column(Unicode(500))
    corrigida_em: Mapped[datetime] = mapped_column(Momento, nullable=False)


class Ocorrencia(Base):
    """Alerta de erro de apontamento (Q negativa). So fecha com uma correcao."""

    __tablename__ = "ocorrencia"
    __table_args__ = (
        CheckConstraint("status IN ('Aberta','Corrigida')", name="status"),
        # no maximo UMA ocorrencia aberta por ferramenta
        Index(
            "ux_ocorrencia_aberta_por_tool",
            "tool",
            unique=True,
            mssql_where=text("status = 'Aberta'"),
            sqlite_where=text("status = 'Aberta'"),
        ),
    )

    id: Mapped[int] = mapped_column(IdGrande, primary_key=True, autoincrement=True)
    tool: Mapped[str] = mapped_column(Unicode(100), nullable=False)
    tipo: Mapped[str] = mapped_column(String(30), nullable=False, server_default="Q_NEGATIVA")
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="Aberta")
    id_ordem: Mapped[int | None] = mapped_column(ForeignKey("ordem_afiacao.id_ordem"))
    q_no_momento: Mapped[int] = mapped_column(Integer, nullable=False)
    momento: Mapped[datetime] = mapped_column(Momento, nullable=False)
    detectada_em: Mapped[datetime] = mapped_column(Momento, nullable=False)
    corrigida_em: Mapped[datetime | None] = mapped_column(Momento)
    id_correcao: Mapped[int | None] = mapped_column(ForeignKey("correcao_quantidade.id"))
