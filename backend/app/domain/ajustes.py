"""Ajustes do lote minimo (tipo 1 e tipo 2), conforme o diagrama de prioridade."""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from app.domain.erros import ErroDeCadastro

Numero = int | Decimal

FATOR_TIPO1 = Decimal("0.8")


def _dec(valor: Numero) -> Decimal:
    if isinstance(valor, float):
        raise TypeError("use int ou Decimal: float causa erro de arredondamento")
    return Decimal(valor)


def arredondar(valor: Decimal) -> int:
    """Arredonda ao inteiro mais proximo; a metade sobe (0,5 vira 1; -0,5 vira -1).

    Nao usamos round(): o do Python arredonda metades para o numero par.
    """
    return int(valor.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def ajuste_tipo1(
    giro_minimo: Numero,
    lote_minimo: Numero,
    giro_atual: Numero,
    estoque_seguranca: Numero,
    lead_time: Numero,
) -> int:
    """Novo lote minimo, tipo 1, ja arredondado.

    FerrEstoqueSeg = (GM - LM) + ((LM - GM) / (ES + LT))
    GiroPuro       = GM - LM - FerrEstoqueSeg
    NovoLote       = (GA - GiroPuro) x 0,8
    """
    gm, lm, ga = _dec(giro_minimo), _dec(lote_minimo), _dec(giro_atual)
    es, lt = _dec(estoque_seguranca), _dec(lead_time)

    if es + lt <= 0:
        invalidos = [
            (rotulo, campo)
            for rotulo, campo, valor in (
                ("estoque de segurança", "estoque_seguranca", es),
                ("lead time", "lead_time", lt),
            )
            if valor <= 0
        ]
        rotulos = " e ".join(rotulo for rotulo, _ in invalidos)
        raise ErroDeCadastro(
            f"Ajuste tipo 1 impossível: {rotulos} zerado(s) ou negativo(s)",
            tuple(campo for _, campo in invalidos),
        )

    ferr_estoque_seg = (gm - lm) + ((lm - gm) / (es + lt))
    giro_puro = gm - lm - ferr_estoque_seg
    return arredondar((ga - giro_puro) * FATOR_TIPO1)


def ajuste_tipo2(
    giro_atual: Numero,
    consumo_diario: Numero,
    num_operacoes_afiacao: Numero,
) -> int:
    """Novo lote minimo, tipo 2, ja arredondado: GA - (CD x NOA)."""
    novo = _dec(giro_atual) - _dec(consumo_diario) * _dec(num_operacoes_afiacao)
    return arredondar(novo) 
