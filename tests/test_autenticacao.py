from datetime import datetime, timedelta, timezone

import pytest
from jose import jwt

from app.nucleo.configuracao import obter_configuracoes


def cadastrar_usuario(cliente, email="pessoa@example.com", senha="Senha123"):
    return cliente.post(
        "/auth/register",
        json={"name": "Pessoa Teste", "email": email, "password": senha},
    )


def entrar(cliente, email="pessoa@example.com", senha="Senha123"):
    return cliente.post(
        "/auth/login",
        data={"username": email, "password": senha},
    )


def test_cadastro_normaliza_dados_e_rejeita_email_duplicado(cliente):
    resposta = cliente.post(
        "/auth/register",
        json={
            "name": "  Pessoa Teste  ",
            "email": "  PESSOA@EXAMPLE.COM  ",
            "password": "Senha123",
        },
    )

    assert resposta.status_code == 201
    assert resposta.json()["name"] == "Pessoa Teste"
    assert resposta.json()["email"] == "pessoa@example.com"
    assert "password" not in resposta.json()
    assert "password_hash" not in resposta.json()

    duplicado = cadastrar_usuario(cliente, email="pessoa@example.com")
    assert duplicado.status_code == 400
    assert duplicado.json()["detail"] == "Email já cadastrado"


@pytest.mark.parametrize("senha", ["curta1", "apenasletras", "12345678"])
def test_cadastro_rejeita_senha_fraca(cliente, senha):
    resposta = cadastrar_usuario(cliente, senha=senha)
    assert resposta.status_code == 422


def test_login_usa_cookie_httponly_e_logout_remove_sessao(cliente):
    assert cadastrar_usuario(cliente, email="PESSOA@EXAMPLE.COM").status_code == 201

    resposta_login = entrar(cliente, email="pessoa@example.com")
    assert resposta_login.status_code == 200
    assert resposta_login.json()["token_type"] == "bearer"
    assert resposta_login.json()["access_token"]

    cabecalho_cookie = resposta_login.headers["set-cookie"].lower()
    assert "httponly" in cabecalho_cookie
    assert "samesite=lax" in cabecalho_cookie

    resposta_usuario = cliente.get("/auth/me")
    assert resposta_usuario.status_code == 200
    assert resposta_usuario.json()["email"] == "pessoa@example.com"

    resposta_logout = cliente.post("/auth/logout")
    assert resposta_logout.status_code == 204
    assert cliente.get("/auth/me").status_code == 401


def test_token_bearer_continua_compativel(cliente):
    cadastrar_usuario(cliente)
    token = entrar(cliente).json()["access_token"]
    cliente.cookies.clear()

    resposta = cliente.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resposta.status_code == 200


def test_token_expirado_e_rejeitado(cliente):
    usuario = cadastrar_usuario(cliente).json()
    configuracoes = obter_configuracoes()
    token_expirado = jwt.encode(
        {
            "sub": usuario["id"],
            "email": usuario["email"],
            "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
        },
        configuracoes.SECRET_KEY,
        algorithm=configuracoes.ALGORITHM,
    )
    cliente.cookies.set(configuracoes.COOKIE_NAME, token_expirado)

    assert cliente.get("/auth/me").status_code == 401
