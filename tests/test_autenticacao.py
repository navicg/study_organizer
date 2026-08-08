from datetime import datetime, timedelta, timezone

import pytest
from jose import jwt

from app.modelos.cadastro import CadastroPendente
from app.modelos.usuario import Usuario
from app.nucleo.configuracao import obter_configuracoes
from app.nucleo.envio_email import ErroEnvioEmail


def iniciar_cadastro(cliente, email="pessoa@example.com", nome="Pessoa Teste"):
    return cliente.post("/auth/register", json={"name": nome, "email": email})


def confirmar_email(cliente, emails_enviados, email="pessoa@example.com"):
    codigo = next(
        item["codigo"]
        for item in reversed(emails_enviados)
        if item["email"] == email.lower()
    )
    return cliente.post("/auth/verify-email", json={"email": email, "code": codigo})


def concluir_cadastro(cliente, senha="Senha123", confirmacao=None):
    return cliente.post(
        "/auth/complete-registration",
        json={
            "password": senha,
            "confirm_password": senha if confirmacao is None else confirmacao,
        },
    )


def cadastrar_usuario_completo(
    cliente,
    emails_enviados,
    email="pessoa@example.com",
    senha="Senha123",
):
    cadastro = iniciar_cadastro(cliente, email=email)
    assert cadastro.status_code == 201
    confirmacao = confirmar_email(cliente, emails_enviados, email=email)
    assert confirmacao.status_code == 200
    conclusao = concluir_cadastro(cliente, senha=senha)
    assert conclusao.status_code == 201
    return conclusao


def entrar(cliente, email="pessoa@example.com", senha="Senha123"):
    return cliente.post("/auth/login", data={"username": email, "password": senha})


def test_primeira_etapa_normaliza_dados_e_cria_apenas_cadastro_pendente(
    cliente,
    emails_enviados,
    banco_teste,
):
    resposta = iniciar_cadastro(
        cliente,
        email="  PESSOA@EXAMPLE.COM  ",
        nome="  Pessoa Teste  ",
    )

    assert resposta.status_code == 201
    assert resposta.json()["name"] == "Pessoa Teste"
    assert resposta.json()["email"] == "pessoa@example.com"
    assert resposta.json()["account_status"] == "pending"
    assert resposta.json()["verification_email_sent"] is True
    assert resposta.json()["resend_after_seconds"] == 60
    assert "password" not in resposta.json()
    assert banco_teste.query(Usuario).count() == 0
    assert banco_teste.query(CadastroPendente).count() == 1
    assert len(emails_enviados) == 1
    assert len(emails_enviados[0]["codigo"]) == 6

    cookie = resposta.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=lax" in cookie


def test_retomada_de_cadastro_pendente_nao_o_trata_como_conta_ativa(cliente, emails_enviados):
    assert iniciar_cadastro(cliente).status_code == 201

    retomada = iniciar_cadastro(cliente)

    assert retomada.status_code == 200
    assert retomada.json()["account_status"] == "pending"
    assert retomada.json()["verification_email_sent"] is False
    assert len(emails_enviados) == 1

    login = entrar(cliente)
    assert login.status_code == 403
    assert login.json()["detail"]["code"] == "REGISTRATION_NOT_COMPLETED"


def test_codigo_incorreto_depois_correto_ainda_nao_cria_usuario(
    cliente,
    emails_enviados,
    banco_teste,
):
    iniciar_cadastro(cliente)
    codigo_correto = emails_enviados[-1]["codigo"]
    codigo_incorreto = "000000" if codigo_correto != "000000" else "000001"

    incorreto = cliente.post(
        "/auth/verify-email",
        json={"email": "pessoa@example.com", "code": codigo_incorreto},
    )
    correto = confirmar_email(cliente, emails_enviados)

    assert incorreto.status_code == 400
    assert incorreto.json()["detail"]["code"] == "INVALID_VERIFICATION_CODE"
    assert correto.status_code == 200
    assert correto.json()["email"] == "pessoa@example.com"
    assert correto.json()["completion_expires_seconds"] == 900
    assert banco_teste.query(Usuario).count() == 0
    assert banco_teste.query(CadastroPendente).one().email_verified_at is not None
    assert entrar(cliente).json()["detail"]["code"] == "REGISTRATION_NOT_COMPLETED"


def test_conta_so_e_criada_depois_da_senha(cliente, emails_enviados, banco_teste):
    iniciar_cadastro(cliente)
    confirmar_email(cliente, emails_enviados)

    conclusao = concluir_cadastro(cliente)

    assert conclusao.status_code == 201
    assert conclusao.json()["email_verified"] is True
    assert conclusao.json()["account_status"] == "active"
    assert banco_teste.query(Usuario).count() == 1
    assert banco_teste.query(CadastroPendente).count() == 0
    assert entrar(cliente).status_code == 200


@pytest.mark.parametrize(
    ("senha", "confirmacao"),
    [
        ("curta1", "curta1"),
        ("apenasletras", "apenasletras"),
        ("12345678", "12345678"),
        ("senha１２３４", "senha１２３４"),
        ("Senha123", "Outra123"),
    ],
)
def test_conclusao_rejeita_senha_fraca_ou_confirmacao_diferente(
    cliente,
    emails_enviados,
    senha,
    confirmacao,
):
    iniciar_cadastro(cliente)
    confirmar_email(cliente, emails_enviados)

    resposta = concluir_cadastro(cliente, senha=senha, confirmacao=confirmacao)

    assert resposta.status_code == 422


def test_conclusao_exige_sessao_da_confirmacao(cliente, emails_enviados):
    iniciar_cadastro(cliente)
    confirmar_email(cliente, emails_enviados)
    cliente.cookies.clear()

    resposta = concluir_cadastro(cliente)

    assert resposta.status_code == 401
    assert resposta.json()["detail"]["code"] == "REGISTRATION_SESSION_REQUIRED"


def test_sessao_de_conclusao_expira(cliente, emails_enviados, monkeypatch):
    iniciar_cadastro(cliente)
    confirmar_email(cliente, emails_enviados)
    instante_futuro = datetime.now(timezone.utc) + timedelta(minutes=16)
    monkeypatch.setattr("app.rotas.autenticacao.agora_utc", lambda: instante_futuro)

    resposta = concluir_cadastro(cliente)

    assert resposta.status_code == 401
    assert resposta.json()["detail"]["code"] == "REGISTRATION_SESSION_EXPIRED"


def test_corrige_email_sem_senha_e_invalida_codigo_anterior(cliente, emails_enviados):
    assert iniciar_cadastro(cliente, email="errado@example.com").status_code == 201
    codigo_anterior = emails_enviados[-1]["codigo"]

    correcao = cliente.post(
        "/auth/change-verification-email",
        json={"current_email": "errado@example.com", "new_email": "CORRETO@EXAMPLE.COM"},
    )

    assert correcao.status_code == 200
    assert correcao.json()["email"] == "correto@example.com"
    assert emails_enviados[-1]["email"] == "correto@example.com"
    antigo = cliente.post(
        "/auth/verify-email",
        json={"email": "correto@example.com", "code": codigo_anterior},
    )
    assert antigo.status_code == 400
    assert antigo.json()["detail"]["code"] == "INVALID_VERIFICATION_CODE"
    assert confirmar_email(cliente, emails_enviados, "correto@example.com").status_code == 200
    assert concluir_cadastro(cliente).status_code == 201


def test_correcao_exige_sessao_e_diferencia_email_ativo_de_pendente(cliente, emails_enviados):
    cadastrar_usuario_completo(cliente, emails_enviados, email="ativa@example.com")
    iniciar_cadastro(cliente, email="outra-pendente@example.com")
    iniciar_cadastro(cliente, email="atual@example.com")

    pendente = cliente.post(
        "/auth/change-verification-email",
        json={"current_email": "atual@example.com", "new_email": "outra-pendente@example.com"},
    )
    ativa = cliente.post(
        "/auth/change-verification-email",
        json={"current_email": "atual@example.com", "new_email": "ativa@example.com"},
    )

    assert pendente.status_code == 409
    assert pendente.json()["detail"]["code"] == "EMAIL_HAS_PENDING_REGISTRATION"
    assert ativa.status_code == 409
    assert ativa.json()["detail"]["code"] == "EMAIL_ALREADY_REGISTERED"

    cliente.cookies.clear()
    sem_sessao = cliente.post(
        "/auth/change-verification-email",
        json={"current_email": "atual@example.com", "new_email": "novo@example.com"},
    )
    assert sem_sessao.status_code == 401
    assert sem_sessao.json()["detail"]["code"] == "REGISTRATION_SESSION_REQUIRED"


def test_codigo_expirado_exige_novo_envio(cliente, emails_enviados, monkeypatch):
    iniciar_cadastro(cliente)
    instante_futuro = datetime.now(timezone.utc) + timedelta(minutes=11)
    monkeypatch.setattr("app.rotas.autenticacao.agora_utc", lambda: instante_futuro)

    resposta = confirmar_email(cliente, emails_enviados)

    assert resposta.status_code == 400
    assert resposta.json()["detail"]["code"] == "VERIFICATION_CODE_EXPIRED"


def test_codigo_bloqueia_apos_limite_de_tentativas(cliente, emails_enviados):
    iniciar_cadastro(cliente)
    codigo_correto = emails_enviados[-1]["codigo"]
    codigo_incorreto = "000000" if codigo_correto != "000000" else "000001"

    for tentativa in range(5):
        resposta = cliente.post(
            "/auth/verify-email",
            json={"email": "pessoa@example.com", "code": codigo_incorreto},
        )
        assert resposta.status_code == (429 if tentativa == 4 else 400)

    bloqueado = cliente.post(
        "/auth/verify-email",
        json={"email": "pessoa@example.com", "code": codigo_correto},
    )
    assert bloqueado.status_code == 429
    assert bloqueado.json()["detail"]["code"] == "VERIFICATION_ATTEMPTS_EXCEEDED"


def test_reenvio_respeita_intervalo_e_invalida_codigo_anterior(
    cliente,
    emails_enviados,
    monkeypatch,
):
    iniciar_cadastro(cliente)
    codigo_anterior = emails_enviados[-1]["codigo"]

    imediato = cliente.post(
        "/auth/resend-verification",
        json={"email": "pessoa@example.com"},
    )
    assert imediato.status_code == 429
    assert imediato.json()["detail"]["code"] == "VERIFICATION_RESEND_COOLDOWN"

    instante_futuro = datetime.now(timezone.utc) + timedelta(seconds=61)
    monkeypatch.setattr("app.rotas.autenticacao.agora_utc", lambda: instante_futuro)
    reenvio = cliente.post(
        "/auth/resend-verification",
        json={"email": "pessoa@example.com"},
    )

    assert reenvio.status_code == 202
    assert emails_enviados[-1]["codigo"] != codigo_anterior
    antigo = cliente.post(
        "/auth/verify-email",
        json={"email": "pessoa@example.com", "code": codigo_anterior},
    )
    assert antigo.status_code == 400


def test_cadastro_pendente_expirado_pode_ser_reiniciado(cliente, emails_enviados, monkeypatch):
    inicial = iniciar_cadastro(cliente)
    instante_futuro = datetime.now(timezone.utc) + timedelta(hours=25)
    monkeypatch.setattr("app.rotas.autenticacao.agora_utc", lambda: instante_futuro)

    novo = iniciar_cadastro(cliente)

    assert novo.status_code == 201
    assert novo.json()["id"] != inicial.json()["id"]
    assert len(emails_enviados) == 2


def test_limita_quantidade_de_envios_por_hora(cliente, monkeypatch):
    from app.rotas import autenticacao

    relogio = [datetime(2026, 8, 7, 12, 0, tzinfo=timezone.utc)]
    monkeypatch.setattr(autenticacao, "agora_utc", lambda: relogio[0])
    assert iniciar_cadastro(cliente).status_code == 201

    for _ in range(4):
        relogio[0] += timedelta(seconds=61)
        resposta = cliente.post(
            "/auth/resend-verification",
            json={"email": "pessoa@example.com"},
        )
        assert resposta.status_code == 202

    relogio[0] += timedelta(seconds=61)
    bloqueado = cliente.post(
        "/auth/resend-verification",
        json={"email": "pessoa@example.com"},
    )
    assert bloqueado.status_code == 429
    assert bloqueado.json()["detail"]["code"] == "VERIFICATION_SEND_LIMIT"


def test_falha_no_envio_mantem_cadastro_pendente_e_permite_reenvio(
    cliente,
    emails_enviados,
    monkeypatch,
    banco_teste,
):
    from app.rotas import autenticacao

    def falhar_envio(*args):
        raise ErroEnvioEmail("falha simulada")

    monkeypatch.setattr(autenticacao, "enviar_codigo_verificacao", falhar_envio)
    cadastro = iniciar_cadastro(cliente)
    assert cadastro.status_code == 503
    assert banco_teste.query(Usuario).count() == 0
    assert banco_teste.query(CadastroPendente).count() == 1

    def simular_envio(email_destino, nome_destinatario, codigo):
        emails_enviados.append({"email": email_destino, "nome": nome_destinatario, "codigo": codigo})

    monkeypatch.setattr(autenticacao, "enviar_codigo_verificacao", simular_envio)
    reenvio = cliente.post(
        "/auth/resend-verification",
        json={"email": "pessoa@example.com"},
    )
    assert reenvio.status_code == 202


def test_email_ativo_nao_pode_iniciar_outro_cadastro(cliente, emails_enviados):
    cadastrar_usuario_completo(cliente, emails_enviados)

    duplicado = iniciar_cadastro(cliente)

    assert duplicado.status_code == 409
    assert duplicado.json()["detail"]["code"] == "EMAIL_ALREADY_REGISTERED"


def test_login_usa_cookie_httponly_e_logout_remove_sessao(cliente, emails_enviados):
    cadastrar_usuario_completo(cliente, emails_enviados)

    resposta_login = entrar(cliente, email="PESSOA@EXAMPLE.COM")
    assert resposta_login.status_code == 200
    assert resposta_login.json()["access_token"]
    cookie = resposta_login.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=lax" in cookie
    assert cliente.get("/auth/me").status_code == 200

    assert cliente.post("/auth/logout").status_code == 204
    assert cliente.get("/auth/me").status_code == 401


def test_token_bearer_continua_compativel(cliente, emails_enviados):
    cadastrar_usuario_completo(cliente, emails_enviados)
    token = entrar(cliente).json()["access_token"]
    cliente.cookies.clear()

    resposta = cliente.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resposta.status_code == 200


def test_token_expirado_e_rejeitado(cliente, emails_enviados):
    usuario = cadastrar_usuario_completo(cliente, emails_enviados).json()
    configuracoes = obter_configuracoes()
    token = jwt.encode(
        {
            "sub": usuario["id"],
            "email": usuario["email"],
            "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
        },
        configuracoes.SECRET_KEY,
        algorithm=configuracoes.ALGORITHM,
    )
    cliente.cookies.set(configuracoes.COOKIE_NAME, token)

    assert cliente.get("/auth/me").status_code == 401
