"""Conexao com os bancos SQL Server (ToolMGNT, PlanoIndustrial e Tool_Data)."""
from __future__ import annotations

import sys
from dataclasses import dataclass, field

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import URL

from app.config import DbSettings, load_settings


def criar_engine(db: DbSettings, *, pool_size: int = 3, max_overflow: int = 5) -> Engine:
    """Cria o 'motor' de conexao de um banco. Nao conecta agora: so quando for usado.

    A senha vai no campo proprio da URL (e nao dentro de uma string ODBC solta), assim o
    SQLAlchemy a esconde ao imprimir o engine e cuida dos caracteres especiais.
    """
    query = {
        "driver": db.driver,
        "Encrypt": "yes",
        "TrustServerCertificate": "yes" if db.trust_server_cert else "no",
    }
    if db.read_only:
        query["ApplicationIntent"] = "ReadOnly"

    url = URL.create(
        "mssql+pyodbc",
        username=db.user,
        password=db.password,
        host=db.host,
        port=db.port,
        database=db.name,
        query=query,
    )
    return create_engine(
        url,
        pool_size=pool_size,  # conexoes mantidas abertas
        max_overflow=max_overflow,  # conexoes extras em horario de pico
        pool_timeout=30,  # espera maxima por uma conexao livre, em segundos
        pool_recycle=1800,  # renova conexoes com mais de 30 minutos
        pool_pre_ping=True,  # testa a conexao antes de usar (evita conexao morta)
        connect_args={"timeout": 10},  # espera maxima para conectar, em segundos
    )


@dataclass(frozen=True)
class ResultadoConexao:
    configurado: bool
    ok: bool
    banco: str | None = None
    servidor: str | None = None
    usuario: str | None = None
    erro: str | None = None
    faltando: list[str] = field(default_factory=list)


def _mensagem_segura(exc: Exception, db: DbSettings) -> str:
    """Texto do erro do driver, sem a senha e com tamanho limitado."""
    mensagem = str(getattr(exc, "orig", exc))
    if db.password:
        mensagem = mensagem.replace(db.password, "***")
    return mensagem[:300]


def verificar_conexao(db: DbSettings) -> ResultadoConexao:
    """Tenta conectar e diz em qual banco e com qual usuario caiu. Nunca levanta erro."""
    if not db.is_configured:
        return ResultadoConexao(configurado=False, ok=False, faltando=db.missing())

    engine = criar_engine(db, pool_size=1, max_overflow=0)
    try:
        with engine.connect() as conexao:
            banco, servidor, usuario = conexao.execute(
                text("SELECT DB_NAME(), @@SERVERNAME, SUSER_SNAME()")
            ).one()
        return ResultadoConexao(True, True, banco=banco, servidor=servidor, usuario=usuario)
    except Exception as exc:  # diagnostico: qualquer falha vira um resultado, nao uma excecao
        return ResultadoConexao(True, False, erro=_mensagem_segura(exc, db))
    finally:
        engine.dispose()


def main() -> int:
    """python -m app.db : testa os tres bancos configurados no .env."""
    settings = load_settings()
    algum_falhou = False
    for rotulo, db in (
        ("ToolMGNT", settings.toolmgnt),
        ("PlanoIndustrial", settings.pi),
        ("Tool_Data", settings.app),
    ):
        r = verificar_conexao(db)
        if not r.configurado:
            print(f"{rotulo}: NÃO CONFIGURADO | faltando: {', '.join(r.faltando)}")
        elif r.ok:
            print(f"{rotulo}: OK | banco={r.banco} | servidor={r.servidor} | usuario={r.usuario}")
        else:
            algum_falhou = True
            print(f"{rotulo}: FALHOU | {r.erro}")
    return 1 if algum_falhou else 0


if __name__ == "__main__":
    sys.exit(main())
