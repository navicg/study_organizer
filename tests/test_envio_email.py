from types import SimpleNamespace

import pytest

from app.nucleo import envio_email
from app.nucleo.envio_email import ErroEnvioEmail, enviar_codigo_verificacao


def criar_configuracoes_smtp(**alteracoes):
    valores = {
        "SMTP_HOST": "smtp.example.com",
        "SMTP_PORT": 587,
        "SMTP_USERNAME": "usuario@example.com",
        "SMTP_PASSWORD": "senha-de-teste",
        "SMTP_FROM_EMAIL": "no-reply@example.com",
        "SMTP_FROM_NAME": "Study Organizer",
        "SMTP_USE_TLS": True,
        "SMTP_USE_SSL": False,
        "SMTP_TIMEOUT_SECONDS": 10,
        "EMAIL_VERIFICATION_CODE_EXPIRE_MINUTES": 10,
    }
    valores.update(alteracoes)
    return SimpleNamespace(**valores)


def test_envio_exige_configuracao_smtp(monkeypatch):
    configuracoes = criar_configuracoes_smtp(SMTP_HOST=None, SMTP_FROM_EMAIL=None, SMTP_USERNAME=None)
    monkeypatch.setattr(envio_email, "obter_configuracoes", lambda: configuracoes)

    with pytest.raises(ErroEnvioEmail):
        enviar_codigo_verificacao("pessoa@example.com", "Pessoa", "123456")


def test_envio_monta_mensagem_e_usa_starttls(monkeypatch):
    configuracoes = criar_configuracoes_smtp()
    registro = {}

    class ServidorSmtpFalso:
        def __init__(self, host, port, timeout):
            registro.update({"host": host, "port": port, "timeout": timeout})

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def ehlo(self):
            registro["ehlo"] = registro.get("ehlo", 0) + 1

        def starttls(self, context):
            registro["starttls"] = context is not None

        def login(self, usuario, senha):
            registro["login"] = (usuario, senha)

        def send_message(self, mensagem):
            registro["mensagem"] = mensagem

    monkeypatch.setattr(envio_email, "obter_configuracoes", lambda: configuracoes)
    monkeypatch.setattr(envio_email.smtplib, "SMTP", ServidorSmtpFalso)

    enviar_codigo_verificacao("pessoa@example.com", "Pessoa Teste", "123456")

    assert registro["host"] == "smtp.example.com"
    assert registro["starttls"] is True
    assert registro["login"] == ("usuario@example.com", "senha-de-teste")
    assert registro["mensagem"]["To"] == "pessoa@example.com"
    assert "123456" in registro["mensagem"].as_string()
