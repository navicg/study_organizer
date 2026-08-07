from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.banco_dados import obter_banco
from app.esquemas.usuario import CriacaoUsuario, RespostaUsuario, RespostaToken
from app.modelos.usuario import Usuario
from app.nucleo.seguranca import (
    gerar_hash_senha, verificar_senha, criar_token_acesso,
    obter_usuario_atual
)
from app.nucleo.configuracao import obter_configuracoes

roteador = APIRouter(prefix="/auth", tags=["Auth"])
configuracoes = obter_configuracoes()

# REGISTRO
@roteador.post("/register", response_model=RespostaUsuario, status_code=status.HTTP_201_CREATED)
def cadastrar_usuario(dados_usuario: CriacaoUsuario, banco: Session = Depends(obter_banco)):
    email_normalizado = str(dados_usuario.email).strip().lower()
    usuario_existente = banco.query(Usuario).filter(
        func.lower(Usuario.email) == email_normalizado
    ).first()
    if usuario_existente:
        raise HTTPException(status_code=400, detail="Email já cadastrado")

    novo_usuario = Usuario(
        name=dados_usuario.name,
        email=email_normalizado,
        password_hash=gerar_hash_senha(dados_usuario.password)
    )

    banco.add(novo_usuario)
    banco.commit()
    banco.refresh(novo_usuario)

    return novo_usuario
# ENTRAR
@roteador.post("/login", response_model=RespostaToken)
def entrar(
    resposta: Response,
    dados_formulario: OAuth2PasswordRequestForm = Depends(),
    banco: Session = Depends(obter_banco)
):
    email_normalizado = dados_formulario.username.strip().lower()
    usuario = banco.query(Usuario).filter(
        func.lower(Usuario.email) == email_normalizado
    ).first()
    if not usuario or not verificar_senha(dados_formulario.password, usuario.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email ou senha incorretos"
        )

    dados_token = {"sub": str(usuario.id), "email": usuario.email}
    token_acesso = criar_token_acesso(dados_token)

    resposta.set_cookie(
        key=configuracoes.COOKIE_NAME,
        value=token_acesso,
        max_age=configuracoes.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        httponly=True,
        secure=configuracoes.COOKIE_SECURE,
        samesite=configuracoes.COOKIE_SAMESITE,
        domain=configuracoes.COOKIE_DOMAIN,
        path="/",
    )

    return RespostaToken(access_token=token_acesso)


@roteador.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def sair(resposta: Response):
    resposta.delete_cookie(
        key=configuracoes.COOKIE_NAME,
        secure=configuracoes.COOKIE_SECURE,
        httponly=True,
        samesite=configuracoes.COOKIE_SAMESITE,
        domain=configuracoes.COOKIE_DOMAIN,
        path="/",
    )

# USUÁRIO ATUAL (/me)
@roteador.get("/me", response_model=RespostaUsuario)
def ler_usuario_atual(usuario_atual: Usuario = Depends(obter_usuario_atual)):
    return usuario_atual
