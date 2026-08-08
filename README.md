# Study Organizer

Aplicação web para organizar matérias e tarefas de estudo. Cada usuário possui seu próprio espaço, pode acompanhar tarefas pendentes e concluídas e visualizar estatísticas no painel.

## Funcionalidades

- Cadastro e autenticação de usuários com verificação de e-mail por código.
- Matérias separadas por usuário.
- Criação, listagem, conclusão e exclusão de tarefas.
- Filtros de tarefas pendentes e concluídas.
- Sessão por JWT armazenado em cookie HttpOnly.
- API documentada automaticamente pelo FastAPI.

## Tecnologias

- Python 3.12
- FastAPI
- SQLAlchemy
- PostgreSQL
- Alembic
- Pydantic
- JWT, Passlib e BCrypt
- HTML, CSS e JavaScript
- Pytest

## Estrutura do projeto

```text
app/
├── esquemas/       # Validação dos dados da API
├── modelos/        # Modelos do banco de dados
├── nucleo/         # Configuração e segurança
├── rotas/          # Endpoints da API
├── banco_dados.py
└── main.py
frontend/
├── configuracao.js
├── estilo.css
├── index.html
└── principal.js
migracoes/          # Histórico de alterações do banco
tests/               # Testes automatizados
```

## Pré-requisitos

- Python 3.12 ou compatível
- PostgreSQL
- Um banco de dados vazio para uma instalação nova
- Uma conta ou serviço SMTP para enviar os códigos de verificação

## Configuração local

Crie e ative o ambiente virtual:

```bash
python3 -m venv venv
source venv/bin/activate
```

No Windows PowerShell, a ativação é feita com:

```powershell
venv\Scripts\Activate.ps1
```

Instale as dependências:

```bash
pip install -r requirements.txt
```

Crie o arquivo de configuração a partir do exemplo:

```bash
cp .env.example .env
```

Gere uma chave secreta aleatória:

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

Copie o resultado para `SECRET_KEY` no arquivo `.env` e configure `DATABASE_URL` com os dados do seu PostgreSQL.

Exemplo de conexão:

```env
DATABASE_URL=postgresql://postgres:senha@localhost:5432/study_organizer
```

Nunca publique o arquivo `.env` nem reutilize a chave do ambiente de desenvolvimento em produção.

Configure também o servidor SMTP que enviará os códigos. Use as credenciais fornecidas pelo seu serviço de e-mail e mantenha-as somente no `.env`:

```env
SMTP_HOST=smtp.seu-provedor.com
SMTP_PORT=587
SMTP_USERNAME=seu-usuario
SMTP_PASSWORD=sua-senha-ou-token
SMTP_FROM_EMAIL=no-reply@seu-dominio.com
SMTP_FROM_NAME=Study Organizer
SMTP_USE_TLS=true
SMTP_USE_SSL=false
```

Use `SMTP_USE_TLS=true` normalmente na porta STARTTLS do provedor. Se o provedor exigir conexão SSL direta, desative TLS, ative `SMTP_USE_SSL=true` e use a porta indicada por ele. Sem uma configuração SMTP válida, a API continuará iniciando, mas novos cadastros informarão que não foi possível enviar o código.

## Banco de dados e migrações

Para um banco novo, crie as tabelas com:

```bash
alembic upgrade head
```

Para criar uma nova migração depois de alterar os modelos:

```bash
alembic revision --autogenerate -m "descricao da alteracao"
alembic upgrade head
```

### Banco criado pela versão antiga

Versões anteriores criavam as tabelas automaticamente com `create_all`. Se o banco atual já contém as tabelas `users`, `subjects` e `tasks`, faça um backup, confirme que a estrutura corresponde à migração inicial, registre essa revisão e depois aplique as migrações seguintes:

```bash
alembic stamp 20260807_0001
alembic upgrade head
```

Não execute `alembic upgrade head` diretamente sobre essas tabelas antigas sem antes registrar a revisão, pois o Alembic tentará criá-las novamente.

## Executando a aplicação

Inicie a API na raiz do projeto:

```bash
uvicorn app.main:app --reload
```

A API estará em `http://127.0.0.1:8000`. A documentação interativa estará disponível em:

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

Em outro terminal, sirva o frontend:

```bash
python3 -m http.server 5500 --directory frontend
```

Acesse `http://127.0.0.1:5500`.

Nas portas locais `5500` e `5501`, o frontend identifica automaticamente a API na porta `8000`. Em produção, ele usa o mesmo domínio por padrão. Caso frontend e API tenham origens diferentes, defina `URL_API` em `frontend/configuracao.js` e inclua a origem do frontend em `CORS_ORIGINS`.

## Variáveis de ambiente

| Variável | Obrigatória | Descrição |
|---|---:|---|
| `DATABASE_URL` | Sim | Endereço de conexão com o PostgreSQL. |
| `SECRET_KEY` | Sim | Chave usada para assinar os tokens JWT. |
| `ALGORITHM` | Não | Algoritmo JWT; padrão `HS256`. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Não | Duração da sessão; padrão de 30 minutos. |
| `CORS_ORIGINS` | Não | Origens permitidas, separadas por vírgula. |
| `COOKIE_NAME` | Não | Nome do cookie de autenticação. |
| `COOKIE_SECURE` | Não | Deve ser `true` em produção com HTTPS. |
| `COOKIE_SAMESITE` | Não | Política SameSite: `lax`, `strict` ou `none`. |
| `COOKIE_DOMAIN` | Não | Domínio opcional compartilhado pelo cookie. |
| `SMTP_HOST` | Para cadastros | Servidor SMTP usado no envio dos códigos. |
| `SMTP_PORT` | Não | Porta SMTP; padrão `587`. |
| `SMTP_USERNAME` | Conforme provedor | Usuário da conta SMTP. |
| `SMTP_PASSWORD` | Conforme provedor | Senha ou token da conta SMTP. |
| `SMTP_FROM_EMAIL` | Para cadastros | Endereço remetente; usa `SMTP_USERNAME` se omitido. |
| `SMTP_FROM_NAME` | Não | Nome exibido no remetente. |
| `SMTP_USE_TLS` | Não | Ativa STARTTLS; padrão `true`. |
| `SMTP_USE_SSL` | Não | Ativa SSL direto; padrão `false`. |
| `SMTP_TIMEOUT_SECONDS` | Não | Tempo máximo de conexão; padrão de 10 segundos. |
| `EMAIL_VERIFICATION_CODE_EXPIRE_MINUTES` | Não | Validade do código; padrão de 10 minutos. |
| `EMAIL_VERIFICATION_RESEND_COOLDOWN_SECONDS` | Não | Intervalo mínimo entre envios; padrão de 60 segundos. |
| `EMAIL_VERIFICATION_MAX_SENDS_PER_HOUR` | Não | Máximo de códigos enviados por conta a cada hora; padrão de 5. |
| `EMAIL_VERIFICATION_MAX_ATTEMPTS` | Não | Tentativas permitidas por código; padrão de 5. |
| `PENDING_REGISTRATION_EXPIRE_HOURS` | Não | Validade do cadastro ainda não confirmado; padrão de 24 horas. |
| `REGISTRATION_COMPLETION_EXPIRE_MINUTES` | Não | Validade da sessão para criar a senha após confirmar o código; padrão de 15 minutos. |
| `REGISTRATION_COOKIE_NAME` | Não | Nome do cookie HttpOnly temporário usado durante o cadastro. |

Para produção, prefira servir frontend e API no mesmo site, mantenha `COOKIE_SAMESITE=lax` e configure `COOKIE_SECURE=true`. Uma implantação realmente entre sites exige `COOKIE_SAMESITE=none`, HTTPS e proteção adicional contra CSRF.

## Política de senha

Novas senhas devem possuir:

- entre 8 e 72 caracteres;
- pelo menos uma letra;
- pelo menos um número.

Os e-mails são removidos de espaços externos e convertidos para letras minúsculas antes de serem armazenados e consultados.

## Verificação de e-mail

O cadastro acontece em três etapas:

1. o usuário informa somente nome e e-mail;
2. confirma o código numérico de seis dígitos enviado ao endereço informado;
3. cria e confirma a senha para concluir o cadastro.

Antes da última etapa não existe uma conta em `users`. Os dados temporários ficam em `pending_registrations`, sem senha, e somente depois da confirmação do código e da criação da senha são transformados em uma conta ativa. Pendências não concluídas expiram por padrão em 24 horas.

O código é armazenado somente como hash, expira por padrão em 10 minutos e é invalidado quando um novo código é enviado. Depois de confirmar o código, o navegador recebe uma sessão temporária em cookie HttpOnly, válida por padrão por 15 minutos, para concluir a criação da senha.

Na etapa de confirmação, o usuário pode corrigir um endereço digitado incorretamente. A correção é autorizada pela sessão temporária do cadastro, invalida o código anterior e envia um novo código para o endereço correto. Endereços que já pertencem a contas ativas e endereços com outra pendência recebem tratamentos diferentes.

Repetir nome e e-mail de um cadastro ainda pendente retoma a verificação em vez de informar que já existe uma conta ativa. Somente e-mails presentes em `users` são considerados definitivamente cadastrados.

O reenvio possui intervalo mínimo com contagem regressiva na interface e limite por hora. Tentativas incorretas também são limitadas por código. Contas que já existiam antes da migration de verificação são mantidas como verificadas para não interromper o acesso atual.

## Testes

Os testes usam um banco SQLite isolado e não acessam o PostgreSQL configurado no `.env`.

```bash
pytest
```

A suíte cobre autenticação, cookies, expiração de token, política de senha, confirmação e reenvio de e-mail, limites de abuso, operações de estudo, isolamento entre usuários e verificações de segurança do frontend.

## Segurança da autenticação

O navegador não persiste mais o JWT em `localStorage`. O backend envia um cookie HttpOnly, e o frontend valida `/auth/me` sempre que a página é carregada. Respostas HTTP 401 encerram a sessão visual e solicitam um novo login.

O endpoint de login ainda devolve `access_token` para preservar o uso via Swagger ou clientes externos com o cabeçalho `Authorization: Bearer <token>`.
