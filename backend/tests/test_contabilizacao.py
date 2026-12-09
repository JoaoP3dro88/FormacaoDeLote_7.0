from __future__ import annotations

import random
from datetime import datetime

from app.domain.contabilizacao import Movimento, Queda, TipoMovimento, contabilizar

ENTRADA, SAIDA = TipoMovimento.ENTRADA, TipoMovimento.SAIDA


def hora(texto: str) -> datetime:
    """'09:41:35' -> 09/12/2026 09:41:35 (o dia nao importa nos testes)."""
    return datetime.fromisoformat(f"2026-12-09T{texto}")


def entrada(h: str, qtd: int) -> Movimento:
    return Movimento(hora(h), ENTRADA, qtd)


def saida(h: str, qtd: int, ordem: str = "OS-1") -> Movimento:
    return Movimento(hora(h), SAIDA, qtd, ordem)


ULTIMA = hora("09:41:35")
AGORA = hora("09:43:21")


def test_exemplo_do_enunciado_23_mais_3_menos_12_mais_6_e_20():
    movimentos = [saida("09:42:12", 12), entrada("09:41:54", 3), entrada("09:43:03", 6)]
    r = contabilizar(23, ULTIMA, AGORA, movimentos)
    assert r.q == 20
    assert r.movimentos_aplicados == 3
    assert r.quedas == ()


def test_resultado_nao_depende_da_ordem_em_que_os_movimentos_chegam():
    movimentos = [saida("09:42:12", 12), entrada("09:41:54", 3), entrada("09:43:03", 6)]
    for _ in range(10):
        random.shuffle(movimentos)
        assert contabilizar(23, ULTIMA, AGORA, movimentos).q == 20


def test_movimentos_ate_a_ultima_atualizacao_sao_ignorados_e_ate_agora_sao_incluidos():
    movimentos = [
        entrada("09:41:35", 100),  # exatamente na ultima atualizacao: ja contado antes
        entrada("09:41:00", 100),  # anterior: ja contado antes
        entrada("09:43:21", 7),  # exatamente em 'ate': entra agora
        entrada("09:43:22", 100),  # depois de 'ate': fica para o proximo ciclo
    ]
    r = contabilizar(23, ULTIMA, AGORA, movimentos)
    assert (r.q, r.movimentos_aplicados) == (30, 1)


def test_ciclos_seguidos_nao_contam_nem_perdem_nenhum_movimento():
    movimentos = [entrada("09:42:00", 5), saida("09:43:21", 2), entrada("09:44:00", 4)]
    primeiro = contabilizar(10, ULTIMA, AGORA, movimentos)
    segundo = contabilizar(primeiro.q, AGORA, hora("09:45:00"), movimentos)
    assert (primeiro.q, segundo.q) == (13, 17)
    assert primeiro.movimentos_aplicados + segundo.movimentos_aplicados == 3


def test_sem_movimentos_q_nao_muda():
    r = contabilizar(23, ULTIMA, AGORA, [])
    assert (r.q, r.movimentos_aplicados, r.quedas) == (23, 0, ())


# ---- quedas: a ordem cronologica importa para detectar o buraco ----

def test_saida_maior_que_o_saldo_e_uma_queda_mesmo_que_um_apontamento_cubra_depois():
    movimentos = [saida("09:42:00", 12, "OS-7"), entrada("09:43:00", 10)]
    r = contabilizar(5, ULTIMA, AGORA, movimentos)
    assert r.q == 3  # o saldo final e positivo...
    assert r.quedas == (Queda(hora("09:42:00"), "OS-7", -7),)  # ...mas passou por -7


def test_o_mesmo_movimento_em_outra_ordem_cronologica_nao_gera_queda():
    movimentos = [entrada("09:41:50", 10), saida("09:42:00", 12, "OS-7")]
    r = contabilizar(5, ULTIMA, AGORA, movimentos)
    assert (r.q, r.quedas) == (3, ())


def test_empate_de_horario_entrada_vem_antes_da_saida():
    movimentos = [saida("09:42:00", 12, "OS-7"), entrada("09:42:00", 10)]
    r = contabilizar(5, ULTIMA, AGORA, movimentos)
    assert (r.q, r.quedas) == (3, ())


def test_ferramenta_nova_com_q_zero_e_saida_gera_queda():
    r = contabilizar(0, ULTIMA, AGORA, [saida("09:42:00", 5, "OS-9")])
    assert r.q == -5
    assert r.quedas == (Queda(hora("09:42:00"), "OS-9", -5),)


def test_q_ja_negativa_nao_gera_nova_queda_ate_voltar_a_ser_positiva():
    movimentos = [
        saida("09:41:40", 3, "OS-1"),  # -4 -> -7: ja estava negativa, nao e queda
        entrada("09:42:00", 10),  # -7 -> 3
        saida("09:42:30", 5, "OS-2"),  # 3 -> -2: queda
    ]
    r = contabilizar(-4, ULTIMA, AGORA, movimentos)
    assert r.q == -2
    assert r.quedas == (Queda(hora("09:42:30"), "OS-2", -2),)


def test_duas_quedas_no_mesmo_ciclo_saem_em_ordem_cronologica():
    movimentos = [
        saida("09:42:00", 5, "OS-1"),  # 2 -> -3
        entrada("09:42:20", 6),  # -3 -> 3
        saida("09:42:40", 4, "OS-2"),  # 3 -> -1
    ]
    r = contabilizar(2, ULTIMA, AGORA, movimentos)
    assert [q.referencia for q in r.quedas] == ["OS-1", "OS-2"]


def test_saida_que_zera_exatamente_nao_e_queda():
    r = contabilizar(5, ULTIMA, AGORA, [saida("09:42:00", 5)])
    assert (r.q, r.quedas) == (0, ())
