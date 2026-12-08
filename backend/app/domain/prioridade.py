"""Fluxo de decisao da prioridade de afiacao (diagrama de prioridade)."""
from __future__ import annotations

from app.domain.ajustes import ajuste_tipo1, ajuste_tipo2
from app.domain.erros import ErroDeCadastro
from app.domain.modelos import DadosFerramenta, ResultadoPrioridade

ROTULOS = {
    "lote_minimo": "lote mínimo",
    "giro_minimo": "giro mínimo",
    "giro_atual": "giro atual",
    "estoque": "estoque",
    "estoque_seguranca": "estoque de segurança",
    "lead_time": "lead time",
    "consumo_diario": "consumo diário",
    "num_operacoes_afiacao": "nº de operações de afiação",
}


def _exigir(d: DadosFerramenta, *campos: str) -> tuple:
    """Devolve os valores pedidos; se algum faltar, levanta ErroDeCadastro dizendo quais."""
    faltando = tuple(c for c in campos if getattr(d, c) is None)
    if faltando:
        nomes = ", ".join(ROTULOS[c] for c in faltando)
        raise ErroDeCadastro(f"Faltando no cadastro: {nomes}", faltando)
    return tuple(getattr(d, c) for c in campos)


def _decidir(d: DadosFerramenta) -> tuple[str, int, int | None, int | None]:
    """Percorre o fluxo. Devolve (prioridade, caminho, tipo_ajuste, lote_recalculado).

    Cada dado so e cobrado no ponto do fluxo em que e usado.
    """
    # Ferramenta no PI? Se nao, houve quebra ou fim de vida util recente?
    if not d.no_pi and not d.com_quebra:
        return "P5", 2, None, None

    # Q >= lote minimo?
    (lote,) = _exigir(d, "lote_minimo")
    if lote <= 0:
        raise ErroDeCadastro("Lote mínimo zerado", ("lote_minimo",))
    if d.q >= lote:
        return "P2", 1, None, None

    # Giro negativo (giro atual abaixo do minimo)?
    if d.giro_minimo is None and d.giro_atual is None:
        raise ErroDeCadastro("Sem dados de giro", ("giro_minimo", "giro_atual"))
    gm, ga = _exigir(d, "giro_minimo", "giro_atual")
    if gm <= 0:
        raise ErroDeCadastro("Giro mínimo zerado", ("giro_minimo",))
    if ga >= gm:
        return "P4", 3, None, None

    # Tem estoque, e ele e suficiente para repor o giro?
    (estoque,) = _exigir(d, "estoque")
    if estoque > 0 and estoque + (ga - gm) >= 0:
        return "P3", 4, None, None

    # Ajuste tipo 1
    es, lt = _exigir(d, "estoque_seguranca", "lead_time")
    novo = ajuste_tipo1(gm, lote, ga, es, lt)
    if novo > 0:
        if d.q >= novo:
            return "P1", 5, 1, novo
        return "P4", 6, 1, novo

    # Ajuste tipo 2
    cd, noa = _exigir(d, "consumo_diario", "num_operacoes_afiacao")
    novo = ajuste_tipo2(ga, cd, noa)
    if d.q >= novo:
        return "P0", 7, 2, novo
    return "P1", 8, 2, novo


def calcular_prioridade(d: DadosFerramenta) -> ResultadoPrioridade:
    """Prioridade de uma ferramenta, ou o motivo de nao ter sido possivel calcular."""
    sinais = {"formacao_vazia": d.q == 0, "q_negativa": d.q < 0}
    try:
        prioridade, caminho, tipo, lote = _decidir(d)
    except ErroDeCadastro as erro:
        return ResultadoPrioridade(None, motivo=erro.motivo, campos=erro.campos, **sinais)
    return ResultadoPrioridade(
        prioridade, caminho=caminho, tipo_ajuste=tipo, lote_recalculado=lote, **sinais
    )
