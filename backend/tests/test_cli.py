from __future__ import annotations

import pytest

from app.cli import build_parser, parse_origins


def test_parse_origins_tira_barra_final_e_separa_por_virgula():
    got = parse_origins(["https://a.com/", "http://localhost:5173,https://b.com"])
    assert got == ["https://a.com", "http://localhost:5173", "https://b.com"]


@pytest.mark.parametrize("ruim", ["https://a.com/app", "a.com", "ftp://a.com", "https://"])
def test_parse_origins_rejeita_formato_invalido(ruim: str):
    with pytest.raises(ValueError):
        parse_origins([ruim])


def test_padroes_sao_seguros_para_desenvolvimento():
    args = build_parser().parse_args([])
    assert args.host == "127.0.0.1"  # so a propria maquina enxerga
    assert args.port == 8000
    assert args.cors_origins == []
