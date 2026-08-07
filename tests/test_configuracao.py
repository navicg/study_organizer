import pytest
from pydantic import ValidationError

from app.nucleo.configuracao import Configuracoes


def test_configuracao_rejeita_chave_padrao_de_desenvolvimento():
    with pytest.raises(ValidationError):
        Configuracoes(
            DATABASE_URL="sqlite+pysqlite:///:memory:",
            SECRET_KEY="dev-secret-key",
            _env_file=None,
        )


def test_origens_cors_sao_parametrizaveis():
    configuracoes = Configuracoes(
        DATABASE_URL="sqlite+pysqlite:///:memory:",
        SECRET_KEY="uma-chave-de-teste-que-nao-e-utilizada-em-producao",
        CORS_ORIGINS="https://app.example.com, https://admin.example.com/",
        _env_file=None,
    )

    assert configuracoes.origens_cors == [
        "https://app.example.com",
        "https://admin.example.com",
    ]
