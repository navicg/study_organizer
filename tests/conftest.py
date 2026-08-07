import os

os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
os.environ["SECRET_KEY"] = "chave-exclusiva-para-testes-automatizados-1234567890"
os.environ["COOKIE_SECURE"] = "false"
os.environ["CORS_ORIGINS"] = "http://testserver"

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


@pytest.fixture
def cliente():
    app.dependency_overrides[obter_banco] = substituir_banco
    with TestClient(app) as cliente_teste:
        yield cliente_teste
    app.dependency_overrides.clear()
