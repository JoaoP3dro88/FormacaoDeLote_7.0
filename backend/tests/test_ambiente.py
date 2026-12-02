"""Teste de fumaca: confirma que o ambiente (venv, pythonpath, pytest) esta certo."""
from app import __version__


def test_versao_definida():
    assert __version__ == "0.1.0"
