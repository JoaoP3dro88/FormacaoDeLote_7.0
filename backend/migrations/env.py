"""Configuracao do Alembic: descobre o banco da aplicacao (Tool_Data) pelo .env."""
from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from app.config import load_settings
from app.db import criar_engine
from app.storage.modelos import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata


def _criar_engine():
    url = config.get_main_option("sqlalchemy.url")
    if url:  # so usado nos testes, que apontam para um banco temporario
        return create_engine(url, poolclass=pool.NullPool)
    db = load_settings().app
    if not db.is_configured:
        raise SystemExit(
            "Banco da aplicação não configurado no .env. Faltando: " + ", ".join(db.missing())
        )
    return criar_engine(db, pool_size=1, max_overflow=0)


def run_migrations_offline() -> None:
    """Modo --sql: gera o script T-SQL sem conectar em nenhum banco."""
    url = config.get_main_option("sqlalchemy.url") or "mssql+pyodbc://"
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = _criar_engine()
    with engine.connect() as conexao:
        context.configure(connection=conexao, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
