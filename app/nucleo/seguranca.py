from passlib.context import CryptContext
from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
import uuid
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.banco_dados import obter_banco
from app.modelos.usuario import Usuario
from app.nucleo.configuracao import obter_configuracoes

# Segurança de senhas 
contexto_senha = CryptContext(schemes=["bcrypt"], deprecated="auto")

configuracoes = obter_configuracoes()

esquema_oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)


# Hash e verificação de senha 
def gerar_hash_senha(senha: str) -> str:
    return contexto_senha.hash(senha)


def verificar_senha(senha: str, hash_senha: str) -> bool:
    return contexto_senha.verify(senha, hash_senha)


# Criação de token JWT
def criar_token_acesso(dados: dict):
    dados_codificar = dados.copy()
    expiracao = datetime.now(timezone.utc) + timedelta(
        minutes=configuracoes.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    dados_codificar.update({"exp": expiracao})
    return jwt.encode(
        dados_codificar,
        configuracoes.SECRET_KEY,
        algorithm=configuracoes.ALGORITHM,
    )


def obter_token_acesso(
    requisicao: Request,
    token_bearer: str | None = Depends(esquema_oauth2),
) -> str | None:
    return token_bearer or requisicao.cookies.get(configuracoes.COOKIE_NAME)


# Função para pegar o usuário logado
def obter_usuario_atual(
    token_acesso: str | None = Depends(obter_token_acesso),
    banco: Session = Depends(obter_banco)
) -> Usuario:
    excecao_credenciais = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Não foi possível validar o token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if token_acesso is None:
        raise excecao_credenciais

    try:
        conteudo_token = jwt.decode(
            token_acesso,
            configuracoes.SECRET_KEY,
            algorithms=[configuracoes.ALGORITHM],
        )
        sub_texto = conteudo_token.get("sub")
        if sub_texto is None:
            raise excecao_credenciais
        # Converte a string do token de volta para UUID
        identificador_usuario = uuid.UUID(sub_texto)
    except (JWTError, ValueError):
        raise excecao_credenciais

    usuario = banco.query(Usuario).filter(Usuario.id == identificador_usuario).first()
    if not usuario:
        raise excecao_credenciais

    if not usuario.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "EMAIL_NOT_VERIFIED",
                "message": "Confirme seu e-mail antes de acessar o sistema",
            },
        )

    return usuario
