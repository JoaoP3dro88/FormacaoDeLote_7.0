"""Tipos de entrada e saida das regras de negocio."""
from __future__ import annotations

from dataclasses import dataclass

from app.domain.ajustes import Numero


@dataclass(frozen=True)
class DadosFerramenta:
    """Tudo que o fluxo de prioridade precisa saber de UMA ferramenta.

    Um campo None significa "dado ausente no cadastro".
    """

    q: int  # quantidade em formacao
    no_pi: bool  # a ferramenta consta no PI?
    com_quebra: bool  # quebra ou fim de vida util nos ultimos 3 meses?
    lote_minimo: Numero | None = None
    giro_minimo: Numero | None = None
    giro_atual: Numero | None = None
    estoque: Numero | None = None
    estoque_seguranca: Numero | None = None
    lead_time: Numero | None = None
    consumo_diario: Numero | None = None
    num_operacoes_afiacao: Numero | None = None


@dataclass(frozen=True)
class ResultadoPrioridade:
    prioridade: str | None  # "P0" a "P5"; None quando nao foi possivel calcular
    caminho: int | None = None  # 1 a 8: linha da tabela de caminhos (docs/regras-de-negocio.md)
    motivo: str | None = None  # por que nao foi possivel calcular
    campos: tuple[str, ...] = ()  # valores de cadastro com problema
    tipo_ajuste: int | None = None  # 1 ou 2, quando o lote minimo foi recalculado
    lote_recalculado: int | None = None
    formacao_vazia: bool = False  # Q == 0: nao ha ferramenta na formacao
    q_negativa: bool = False  # Q < 0: erro de apontamento (gera ocorrencia)


