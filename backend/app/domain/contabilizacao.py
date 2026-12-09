"""Contabilizacao da quantidade em formacao (Q): aplica os movimentos desde a ultima atualizacao.

Todas as datas sao horario local, sem fuso (como vem das fontes).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class TipoMovimento(Enum):
    ENTRADA = "entrada"  # apontamento: soma a Q
    SAIDA = "saida"  # abertura de ordem de afiacao: subtrai de Q


@dataclass(frozen=True)
class Movimento:
    momento: datetime
    tipo: TipoMovimento
    quantidade: int
    referencia: str | None = None  # id da ordem, nas saidas


@dataclass(frozen=True)
class Queda:
    """Momento em que Q passou de >= 0 para < 0 (erro de apontamento)."""

    momento: datetime
    referencia: str | None
    q_apos: int


@dataclass(frozen=True)
class ResultadoContabilizacao:
    q: int
    movimentos_aplicados: int
    quedas: tuple[Queda, ...] = ()


def contabilizar(
    q_inicial: int,
    ultima_atualizacao: datetime,
    ate: datetime,
    movimentos: list[Movimento],
) -> ResultadoContabilizacao:
    """Q apos aplicar, em ordem cronologica, os movimentos com
    ultima_atualizacao < momento <= ate.

    O resultado final nao depende da ordem, mas a deteccao de queda sim: por isso a
    conta anda movimento a movimento. No mesmo instante, as entradas vem antes das saidas
    (evita registrar um buraco que so existe por empate de horario).
    """
    janela = [m for m in movimentos if ultima_atualizacao < m.momento <= ate]
    janela.sort(key=lambda m: (m.momento, m.tipo is TipoMovimento.SAIDA, m.referencia or ""))

    q = q_inicial
    quedas: list[Queda] = []
    for m in janela:
        antes = q
        q += m.quantidade if m.tipo is TipoMovimento.ENTRADA else -m.quantidade
        if antes >= 0 > q:
            quedas.append(Queda(m.momento, m.referencia, q))
    return ResultadoContabilizacao(q, len(janela), tuple(quedas))
