"""Erros de dominio."""
from __future__ import annotations


class ErroDeCadastro(Exception):
    """Dado de cadastro ausente ou invalido que impede o calculo da prioridade.

    `motivo` e o texto mostrado ao usuario; `campos` sao os nomes tecnicos dos
    valores com problema (para a tela destacar quais faltam).
    """

    def __init__(self, motivo: str, campos: tuple[str, ...] = ()) -> None:
        super().__init__(motivo)
        self.motivo = motivo
        self.campos = campos
