from __future__ import annotations

from decimal import Decimal
from itertools import product

import pytest

from app.domain.ajustes import FATOR_TIPO1, ajuste_tipo1, ajuste_tipo2, arredondar
from app.domain.erros import ErroDeCadastro


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [("0.4", 0), ("0.5", 1), ("1.5", 2), ("2.5", 3), ("46.4", 46), ("-0.5", -1), ("-2.5", -3)],
)
def test_arredondar_a_metade_sobe(entrada: str, esperado: int):
    assert arredondar(Decimal(entrada)) == esperado


def test_tipo1_exemplo_calculado_a_mao():
    # GM=100 LM=40 GA=70 ES=2 LT=3
    # Ferr = 60 + (-60/5) = 48 ; GiroPuro = 60 - 48 = 12 ; Novo = (70 - 12) x 0,8 = 46,4
    assert ajuste_tipo1(100, 40, 70, 2, 3) == 46


def test_tipo1_arredonda_a_metade_para_cima():
    # GM=50 LM=43 GA=4 ES=3 LT=5 -> GiroPuro = 7/8 = 0,875 ; Novo = 3,125 x 0,8 = 2,5 -> 3
    assert ajuste_tipo1(50, 43, 4, 3, 5) == 3


def test_tipo1_bate_com_a_forma_simplificada():
    """Verificacao cruzada: NovoLote = 0,8 x (GA - (GM - LM) / (ES + LT))."""
    for gm, lm, ga, es, lt in product((10, 55, 100), (5, 40), (0, 20, 70), (0, 2), (1, 3, 9)):
        simplificado = arredondar((Decimal(ga) - Decimal(gm - lm) / Decimal(es + lt)) * FATOR_TIPO1)
        assert ajuste_tipo1(gm, lm, ga, es, lt) == simplificado


def test_tipo1_com_estoque_e_lead_time_zerados_diz_quais():
    with pytest.raises(ErroDeCadastro) as erro:
        ajuste_tipo1(100, 40, 70, 0, 0)
    assert erro.value.campos == ("estoque_seguranca", "lead_time")
    assert "estoque de segurança e lead time" in erro.value.motivo


def test_tipo1_so_um_zerado_nao_e_erro():
    # ES=5 e LT=0: a soma e 5, a formula funciona. So a SOMA importa, entao o
    # resultado e o mesmo do exemplo calculado a mao (ES=2, LT=3).
    assert ajuste_tipo1(100, 40, 70, 5, 0) == 46


def test_tipo1_aponta_apenas_o_valor_invalido():
    with pytest.raises(ErroDeCadastro) as erro:
        ajuste_tipo1(100, 40, 70, -2, 2)  # soma zero, mas so o estoque de seguranca e negativo
    assert erro.value.campos == ("estoque_seguranca",)


def test_tipo2_exemplos():
    assert ajuste_tipo2(100, 3, 4) == 88
    assert ajuste_tipo2(100, Decimal("2.5"), 15) == 63  # 62,5 sobe
    assert ajuste_tipo2(10, 3, 5) == -5  # resultado negativo e permitido


def test_float_e_recusado():
    with pytest.raises(TypeError):
        ajuste_tipo2(70, 2.5, 15)
