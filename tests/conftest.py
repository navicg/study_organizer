import os

os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
os.environ["SECRET_KEY"] = "chave-exclusiva-para-testes-automatizados-1234567890"
os.environ["COOKIE_SECURE"] = "false"
os.environ["CORS_ORIGINS"] = "http://testserver"
os.environ["EMAIL_VERIFICATION_CODE_EXPIRE_MINUTES"] = "10"
os.environ["EMAIL_VERIFICATION_RESEND_COOLDOWN_SECONDS"] = "60"
os.environ["EMAIL_VERIFICATION_MAX_SENDS_PER_HOUR"] = "5"
os.environ["EMAIL_VERIFICATION_MAX_ATTEMPTS"] = "5"
os.environ["PENDING_REGISTRATION_EXPIRE_HOURS"] = "24"
os.environ["REGISTRATION_COMPLETION_EXPIRE_MINUTES"] = "15"
os.environ["REGISTRATION_COOKIE_NAME"] = "study_organizer_registration_test"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.banco_dados import Base, obter_banco
from app.main import app


motor_teste = create_engine(
    "sqlite+pysqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
SessaoTeste = sessionmaker(autocommit=False, autoflush=False, bind=motor_teste)
Base.metadata.create_all(bind=motor_teste)


def substituir_banco():
    banco = SessaoTeste()
    try:
        yield banco
    finally:
        banco.close()


@pytest.fixture(autouse=True)
def limpar_banco():
    with motor_teste.begin() as conexao:
        for tabela in reversed(Base.metadata.sorted_tables):
            conexao.execute(tabela.delete())


@pytest.fixture(autouse=True)
def emails_enviados(monkeypatch):
    from app.rotas import autenticacao

    caixa_saida = []

    def simular_envio(email_destino, nome_destinatario, codigo):
        caixa_saida.append(
            {
                "email": email_destino,
                "nome": nome_destinatario,
                "codigo": codigo,
            }
        )

    monkeypatch.setattr(autenticacao, "enviar_codigo_verificacao", simular_envio)
    return caixa_saida


@pytest.fixture
def cliente():
    app.dependency_overrides[obter_banco] = substituir_banco
    with TestClient(app) as cliente_teste:
        yield cliente_teste
    app.dependency_overrides.clear()


@pytest.fixture
def banco_teste():
    banco = SessaoTeste()
    try:
        yield banco
    finally:
        banco.close()
