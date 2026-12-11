"""Tabelas iniciais: formacao, ordens, movimentos aplicados, correcoes e ocorrencias.

Revision ID: 0001
Revises:
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mssql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


# ATENCAO: nas CheckConstraint use so o nome curto (ex.: "status"). A convencao de nomes dos
# modelos ("ck_<tabela>_<nome>") e aplicada tambem aqui; o nome completo sairia duplicado.

# Copias dos tipos dos modelos: uma migracao e um retrato fixo e nao deve importar o codigo
# da aplicacao, que muda com o tempo.
MOMENTO = sa.DateTime().with_variant(mssql.DATETIME2(3), "mssql")
ID_GRANDE = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "ordem_afiacao",
        sa.Column("id_ordem", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("tool", sa.Unicode(100), nullable=False),
        sa.Column("nro_ordem_sap", sa.Unicode(50), nullable=True),
        sa.Column("qtd_inicial", sa.Integer(), nullable=False),
        sa.Column("qtd_fechamento", sa.Integer(), nullable=True),
        sa.Column("status", sa.Unicode(20), nullable=False),
        sa.Column("data_abertura", MOMENTO, nullable=False),
        sa.Column("data_fechamento", MOMENTO, nullable=True),
        sa.Column("lida_em", MOMENTO, nullable=False),
        sa.Column("atualizada_em", MOMENTO, nullable=False),
        sa.PrimaryKeyConstraint("id_ordem", name="pk_ordem_afiacao"),
    )
    op.create_index(
        "ix_ordem_afiacao_tool_data_abertura", "ordem_afiacao", ["tool", "data_abertura"]
    )

    op.create_table(
        "correcao_quantidade",
        sa.Column("id", ID_GRANDE, autoincrement=True, nullable=False),
        sa.Column("tool", sa.Unicode(100), nullable=False),
        sa.Column("q_antes", sa.Integer(), nullable=False),
        sa.Column("q_depois", sa.Integer(), nullable=False),
        sa.Column("usuario", sa.Unicode(100), nullable=False),
        sa.Column("motivo", sa.Unicode(500), nullable=True),
        sa.Column("corrigida_em", MOMENTO, nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_correcao_quantidade"),
    )
    op.create_index(
        "ix_correcao_quantidade_tool_corrigida_em", "correcao_quantidade", ["tool", "corrigida_em"]
    )

    op.create_table(
        "formacao_ferramenta",
        sa.Column("tool", sa.Unicode(100), nullable=False),
        sa.Column("q", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("ultima_atualizacao", MOMENTO, nullable=False),
        sa.Column("primeira_vez_em", MOMENTO, nullable=False),
        sa.Column("na_lista", sa.Boolean(), server_default=sa.text("1"), nullable=False),
        sa.Column("prioridade", sa.String(2), nullable=True),
        sa.Column("caminho", sa.SmallInteger(), nullable=True),
        sa.Column("tipo_ajuste", sa.SmallInteger(), nullable=True),
        sa.Column("lote_recalculado", sa.Integer(), nullable=True),
        sa.Column("motivo", sa.Unicode(200), nullable=True),
        sa.Column("campos", sa.Unicode(200), nullable=True),
        sa.Column("calculado_em", MOMENTO, nullable=True),
        sa.CheckConstraint(
            "prioridade IS NULL OR prioridade IN ('P0','P1','P2','P3','P4','P5')",
            name="prioridade",
        ),
        sa.PrimaryKeyConstraint("tool", name="pk_formacao_ferramenta"),
    )

    op.create_table(
        "movimento_aplicado",
        sa.Column("id", ID_GRANDE, autoincrement=True, nullable=False),
        sa.Column("tool", sa.Unicode(100), nullable=False),
        sa.Column("tipo", sa.String(10), nullable=False),
        sa.Column("quantidade", sa.Integer(), nullable=False),
        sa.Column("momento", MOMENTO, nullable=False),
        sa.Column("id_ordem", sa.Integer(), nullable=True),
        sa.Column("usuario", sa.Unicode(100), nullable=True),
        sa.Column("q_apos", sa.Integer(), nullable=False),
        sa.Column("aplicado_em", MOMENTO, nullable=False),
        sa.CheckConstraint("tipo IN ('entrada','saida')", name="tipo"),
        sa.PrimaryKeyConstraint("id", name="pk_movimento_aplicado"),
    )
    op.create_index(
        "ix_movimento_aplicado_tool_momento", "movimento_aplicado", ["tool", "momento"]
    )

    op.create_table(
        "ocorrencia",
        sa.Column("id", ID_GRANDE, autoincrement=True, nullable=False),
        sa.Column("tool", sa.Unicode(100), nullable=False),
        sa.Column("tipo", sa.String(30), server_default="Q_NEGATIVA", nullable=False),
        sa.Column("status", sa.String(20), server_default="Aberta", nullable=False),
        sa.Column("id_ordem", sa.Integer(), nullable=True),
        sa.Column("q_no_momento", sa.Integer(), nullable=False),
        sa.Column("momento", MOMENTO, nullable=False),
        sa.Column("detectada_em", MOMENTO, nullable=False),
        sa.Column("corrigida_em", MOMENTO, nullable=True),
        sa.Column("id_correcao", ID_GRANDE, nullable=True),
        sa.CheckConstraint("status IN ('Aberta','Corrigida')", name="status"),
        sa.ForeignKeyConstraint(
            ["id_ordem"], ["ordem_afiacao.id_ordem"],
            name="fk_ocorrencia_id_ordem_ordem_afiacao",
        ),
        sa.ForeignKeyConstraint(
            ["id_correcao"], ["correcao_quantidade.id"],
            name="fk_ocorrencia_id_correcao_correcao_quantidade",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_ocorrencia"),
    )
    # no maximo UMA ocorrencia aberta por ferramenta
    op.create_index(
        "ux_ocorrencia_aberta_por_tool",
        "ocorrencia",
        ["tool"],
        unique=True,
        mssql_where=sa.text("status = 'Aberta'"),
        sqlite_where=sa.text("status = 'Aberta'"),
    )


def downgrade() -> None:
    op.drop_index("ux_ocorrencia_aberta_por_tool", table_name="ocorrencia")
    op.drop_table("ocorrencia")
    op.drop_index("ix_movimento_aplicado_tool_momento", table_name="movimento_aplicado")
    op.drop_table("movimento_aplicado")
    op.drop_table("formacao_ferramenta")
    op.drop_index("ix_correcao_quantidade_tool_corrigida_em", table_name="correcao_quantidade")
    op.drop_table("correcao_quantidade")
    op.drop_index("ix_ordem_afiacao_tool_data_abertura", table_name="ordem_afiacao")
    op.drop_table("ordem_afiacao")
