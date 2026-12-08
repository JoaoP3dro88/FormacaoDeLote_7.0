from __future__ import annotations

from decimal import Decimal

import pytest

from app.domain.modelos import DadosFerramenta
from app.domain.prioridade import calcular_prioridade


def dados(**alteracoes) -> DadosFerramenta:
    """Ferramenta de referencia: no PI, Q abaixo do lote minimo, giro negativo, sem estoque.

    Ajuste tipo 1: d = 100 - 60 = 40 ; GiroPuro = 40 / (2 + 3) = 8 ; (70 - 8) x 0,8 = 49,6 -> 50
    Ajuste tipo 2: 70 - (3 x 4) = 58
    """
    base = {
        "q": 10, "no_pi": True, "com_quebra": False,
        "lote_minimo": 60, "giro_minimo": 100, "giro_atual": 70, "estoque": 0,
        "estoque_seguranca": 2, "lead_time": 3, "consumo_diario": 3, "num_operacoes_afiacao": 4,
    }  # fmt: skip
    base.update(alteracoes)
    return DadosFerramenta(**base)


# ---- os 8 caminhos do diagrama (docs/regras-de-negocio.md, secao 3.2) ----

def test_caminho_1_no_pi_com_q_no_lote_minimo_e_p2():
    r = calcular_prioridade(dados(q=60))
    assert (r.prioridade, r.caminho) == ("P2", 1)


def test_caminho_1_fora_do_pi_mas_com_quebra_tambem_e_p2():
    r = calcular_prioridade(dados(no_pi=False, com_quebra=True, q=70))
    assert (r.prioridade, r.caminho) == ("P2", 1)


def test_caminho_2_fora_do_pi_e_sem_quebra_e_p5():
    r = calcular_prioridade(dados(no_pi=False, com_quebra=False))
    assert (r.prioridade, r.caminho) == ("P5", 2)


def test_caminho_3_giro_nao_negativo_e_p4():
    r = calcular_prioridade(dados(giro_atual=100))  # igual ao minimo: nao e negativo
    assert (r.prioridade, r.caminho) == ("P4", 3)


def test_caminho_4_estoque_que_cobre_o_giro_e_p3():
    # falta de giro = 30; estoque 30 cobre exatamente (30 + (70 - 100) = 0, e >= 0)
    r = calcular_prioridade(dados(estoque=30))
    assert (r.prioridade, r.caminho) == ("P3", 4)


def test_estoque_que_nao_cobre_o_giro_vai_para_o_ajuste_tipo_1():
    r = calcular_prioridade(dados(estoque=29))
    assert r.tipo_ajuste == 1


def test_caminho_5_tipo_1_com_q_no_novo_lote_e_p1():
    # novo lote = 50, abaixo do lote minimo (60): so assim o P1 e alcancavel
    r = calcular_prioridade(dados(q=50))
    assert (r.prioridade, r.caminho, r.tipo_ajuste, r.lote_recalculado) == ("P1", 5, 1, 50)


def test_caminho_6_tipo_1_com_q_abaixo_do_novo_lote_e_p4():
    r = calcular_prioridade(dados(q=49))
    assert (r.prioridade, r.caminho, r.tipo_ajuste, r.lote_recalculado) == ("P4", 6, 1, 50)


def test_caminho_7_tipo_2_com_q_no_novo_lote_e_p0():
    # GA=8: o tipo 1 da (8 - 8) x 0,8 = 0 (nao e > 0) e cai no tipo 2: 8 - (1 x 2) = 6
    r = calcular_prioridade(dados(giro_atual=8, consumo_diario=1, num_operacoes_afiacao=2, q=6))
    assert (r.prioridade, r.caminho, r.tipo_ajuste, r.lote_recalculado) == ("P0", 7, 2, 6)


def test_caminho_8_tipo_2_com_q_abaixo_do_novo_lote_e_p1():
    r = calcular_prioridade(dados(giro_atual=8, consumo_diario=1, num_operacoes_afiacao=2, q=5))
    assert (r.prioridade, r.caminho, r.tipo_ajuste, r.lote_recalculado) == ("P1", 8, 2, 6)


def test_consumo_diario_decimal_funciona():
    r = calcular_prioridade(
        dados(giro_atual=8, consumo_diario=Decimal("0.5"), num_operacoes_afiacao=3, q=10)
    )
    assert r.lote_recalculado == 7  # 8 - 1,5 = 6,5 -> 7


# ---- Q ----

def test_q_zero_nao_e_erro_e_fica_marcada_como_formacao_vazia():
    r = calcular_prioridade(dados(q=0))
    assert r.formacao_vazia and not r.q_negativa
    assert r.prioridade == "P4"  # o fluxo segue normalmente


def test_q_negativa_gera_sinal_de_ocorrencia_e_ainda_calcula():
    r = calcular_prioridade(dados(q=-5))
    assert r.q_negativa and not r.formacao_vazia
    assert r.prioridade == "P4"


# ---- dados faltando: so e cobrado onde o fluxo usa ----

def test_p5_nao_exige_nenhum_dado_de_cadastro():
    r = calcular_prioridade(DadosFerramenta(q=10, no_pi=False, com_quebra=False))
    assert r.prioridade == "P5"


def test_p2_nao_exige_giro():
    r = calcular_prioridade(DadosFerramenta(q=50, no_pi=True, com_quebra=False, lote_minimo=40))
    assert r.prioridade == "P2"


def test_lote_minimo_ausente_ou_zerado_e_erro_de_cadastro():
    ausente = calcular_prioridade(dados(lote_minimo=None))
    assert ausente.prioridade is None and ausente.campos == ("lote_minimo",)
    assert "lote mínimo" in ausente.motivo
    zerado = calcular_prioridade(dados(lote_minimo=0))
    assert zerado.prioridade is None and zerado.motivo == "Lote mínimo zerado"


def test_giro_minimo_zerado_e_erro_de_cadastro():
    r = calcular_prioridade(dados(giro_minimo=0))
    assert r.prioridade is None and r.motivo == "Giro mínimo zerado"


def test_giro_atual_zero_nao_e_erro():
    r = calcular_prioridade(dados(giro_atual=0))
    assert r.prioridade is not None


def test_sem_nenhum_dado_de_giro():
    r = calcular_prioridade(dados(giro_minimo=None, giro_atual=None))
    assert r.motivo == "Sem dados de giro"
    assert r.campos == ("giro_minimo", "giro_atual")


def test_estoque_ausente_so_e_cobrado_quando_o_giro_e_negativo():
    assert calcular_prioridade(dados(estoque=None, giro_atual=100)).prioridade == "P4"
    r = calcular_prioridade(dados(estoque=None))
    assert r.prioridade is None and r.campos == ("estoque",)


def test_tipo_1_aponta_apenas_o_que_falta():
    r = calcular_prioridade(dados(lead_time=None))
    assert r.prioridade is None and r.campos == ("lead_time",)
    assert r.motivo == "Faltando no cadastro: lead time"


def test_tipo_1_com_estoque_de_seguranca_e_lead_time_zerados():
    r = calcular_prioridade(dados(estoque_seguranca=0, lead_time=0))
    assert r.prioridade is None
    assert r.campos == ("estoque_seguranca", "lead_time")


def test_tipo_2_sem_numero_de_operacoes_de_afiacao():
    # situacao esperada ate a view de afiacao existir
    r = calcular_prioridade(dados(giro_atual=8, num_operacoes_afiacao=None))
    assert r.prioridade is None and r.campos == ("num_operacoes_afiacao",)
    assert "operações de afiação" in r.motivo


def test_sinais_de_q_continuam_quando_ha_erro_de_cadastro():
    r = calcular_prioridade(dados(q=-3, lote_minimo=None))
    assert r.prioridade is None and r.q_negativa


@pytest.mark.parametrize(
    ("q", "esperada"),
    [(-1, "P4"), (0, "P4"), (49, "P4"), (50, "P1"), (59, "P1"), (60, "P2"), (61, "P2")],
)
def test_prioridade_muda_nos_limites_de_q(q: int, esperada: str):
    # limites: novo lote (50) e lote minimo (60)
    assert calcular_prioridade(dados(q=q)).prioridade == esperada
