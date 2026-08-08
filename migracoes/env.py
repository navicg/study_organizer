from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.banco_dados import Base
from app.modelos.estudo import Materia, Tarefa  # noqa: F401
from app.modelos.cadastro import CadastroPendente  # noqa: F401
from app.modelos.usuario import Usuario  # noqa: F401
from app.nucleo.configuracao import obter_configuracoes


config = context.config
configuracoes = obter_configuracoes()
config.set_main_option("sqlalchemy.url", configuracoes.DATABASE_URL.replace("%", "%%"))

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def executar_migracoes_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def executar_migracoes_online() -> None:
    secao = config.get_section(config.config_ini_section, {})
    motor = engine_from_config(
        secao,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with motor.connect() as conexao:
        context.configure(
            connection=conexao,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    executar_migracoes_offline()
else:
    executar_migracoes_online()
