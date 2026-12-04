"""Configuracao: leitura do .env e dados de conexao dos tres bancos."""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

DEFAULT_DRIVER = "ODBC Driver 18 for SQL Server"


def get_base_dir() -> Path:
    """Pasta do .exe (quando empacotado) ou a pasta backend/ (desenvolvimento)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class DbSettings:
    """Dados de conexao com UM banco SQL Server."""

    env_prefix: str  # prefixo das variaveis no .env, ex.: "TOOLMGNT_DB"
    host: str = ""
    port: int = 1433
    name: str = ""
    user: str = ""
    password: str = field(default="", repr=False)  # repr=False: nunca aparece ao imprimir
    driver: str = DEFAULT_DRIVER
    trust_server_cert: bool = True
    read_only: bool = False

    def missing(self) -> list[str]:
        """Nomes das variaveis obrigatorias que estao vazias."""
        required = {
            "HOST": self.host,
            "NAME": self.name,
            "USER": self.user,
            "PASSWORD": self.password,
        }
        return [f"{self.env_prefix}_{chave}" for chave, valor in required.items() if not valor]

    @property
    def is_configured(self) -> bool:
        return not self.missing()


@dataclass(frozen=True)
class Settings:
    toolmgnt: DbSettings  # ToolMGNT: giro, lote minimo, trocas (somente leitura)
    pi: DbSettings  # PlanoIndustrial: produtos em producao (somente leitura)
    app: DbSettings  # Tool_Data: banco da aplicacao (leitura e escrita)
    sync_interval_seconds: int = 10


def _int_env(nome: str, padrao: int) -> int:
    """Le um inteiro positivo do ambiente; se invalido, usa o padrao."""
    try:
        valor = int(os.getenv(nome, "") or padrao)
    except ValueError:
        return padrao
    return valor if valor > 0 else padrao


def _truthy(valor: str | None, padrao: bool) -> bool:
    if valor is None or valor.strip() == "":
        return padrao
    return valor.strip().lower() in {"1", "true", "yes", "y", "sim", "s"}


def _load_db(prefix: str, *, driver: str, trust: bool, read_only: bool) -> DbSettings:
    return DbSettings(
        env_prefix=prefix,
        host=os.getenv(f"{prefix}_HOST", "").strip(),
        port=_int_env(f"{prefix}_PORT", 1433),
        name=os.getenv(f"{prefix}_NAME", "").strip(),
        user=os.getenv(f"{prefix}_USER", "").strip(),
        password=os.getenv(f"{prefix}_PASSWORD", ""),
        driver=driver,
        trust_server_cert=trust,
        read_only=read_only,
    )


def load_settings() -> Settings:
    """Le o .env da pasta base. Variaveis de ambiente reais tem prioridade sobre o .env."""
    load_dotenv(get_base_dir() / ".env")

    driver = os.getenv("DB_DRIVER", "").strip() or DEFAULT_DRIVER
    trust = _truthy(os.getenv("DB_TRUST_SERVER_CERT"), True)
    return Settings(
        toolmgnt=_load_db("TOOLMGNT_DB", driver=driver, trust=trust, read_only=True),
        pi=_load_db("PI_DB", driver=driver, trust=trust, read_only=True),
        app=_load_db("APP_DB", driver=driver, trust=trust, read_only=False),
        sync_interval_seconds=_int_env("SYNC_INTERVAL_SECONDS", 10),
    )
