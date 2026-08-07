# Migrações

As alterações de estrutura do banco são controladas pelo Alembic.

- Aplicar migrações: `alembic upgrade head`
- Criar uma revisão: `alembic revision --autogenerate -m "descricao"`
- Reverter a última revisão: `alembic downgrade -1`

Consulte o `README.md` da raiz antes de executar a migração inicial em um banco que já possua as tabelas antigas.
