from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.nucleo.configuracao import obter_configuracoes

configuracoes = obter_configuracoes()
argumentos_conexao = (
    {"check_same_thread": False}
    if configuracoes.DATABASE_URL.startswith("sqlite")
    else {}
)

motor_banco = create_engine(
    configuracoes.DATABASE_URL,
    connect_args=argumentos_conexao,
    pool_pre_ping=True,
)

SessaoLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=motor_banco
)

Base = declarative_base()

def obter_banco():
    banco = SessaoLocal()
    try:
        yield banco
    finally:
        banco.close()
