from datetime import UTC, datetime, timedelta
import hashlib
import hmac
import math
import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.banco_dados import obter_banco
from app.esquemas.usuario import (
    ConfirmacaoEmail,
    ConclusaoCadastro,
    CorrecaoEmailPendente,
    CriacaoUsuario,
    ReenvioCodigoEmail,
    RespostaCadastroPendente,
    RespostaConfirmacaoEmail,
    RespostaMensagem,
    RespostaToken,
    RespostaUsuario,
)
from app.modelos.cadastro import CadastroPendente
from app.modelos.usuario import Usuario
from app.nucleo.configuracao import obter_configuracoes
from app.nucleo.datas import agora_utc
from app.nucleo.envio_email import ErroEnvioEmail, enviar_codigo_verificacao
from app.nucleo.seguranca import criar_token_acesso, gerar_hash_senha, obter_usuario_atual, verificar_senha


roteador = APIRouter(prefix="/auth", tags=["Auth"])
configuracoes = obter_configuracoes()


def criar_excecao(
    status_code: int,
    codigo: str,
    mensagem: str,
    headers: dict | None = None,
    detalhes_adicionais: dict | None = None,
):
    detalhe = {"code": codigo, "message": mensagem}
    if detalhes_adicionais:
        detalhe.update(detalhes_adicionais)
    return HTTPException(status_code=status_code, detail=detalhe, headers=headers)


def normalizar_data_utc(valor: datetime | None) -> datetime | None:
    if valor is None:
        return None
    if valor.tzinfo is None:
        return valor.replace(tzinfo=UTC)
    return valor.astimezone(UTC)


def gerar_codigo_verificacao() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def gerar_hash_codigo(email: str, codigo: str) -> str:
    conteudo = f"{email}:{codigo}".encode("utf-8")
    return hmac.new(configuracoes.SECRET_KEY.encode("utf-8"), conteudo, hashlib.sha256).hexdigest()


def gerar_hash_sessao(token: str) -> str:
    return hmac.new(
        configuracoes.SECRET_KEY.encode("utf-8"),
        token.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def obter_usuario_por_email(banco: Session, email: str, bloquear: bool = False):
    consulta = banco.query(Usuario).filter(func.lower(Usuario.email) == email)
    if bloquear:
        consulta = consulta.with_for_update()
    return consulta.first()


def obter_cadastro_por_email(banco: Session, email: str, bloquear: bool = False):
    consulta = banco.query(CadastroPendente).filter(func.lower(CadastroPendente.email) == email)
    if bloquear:
        consulta = consulta.with_for_update()
    return consulta.first()


def cadastro_pendente_expirado(
    cadastro: CadastroPendente,
    momento_atual: datetime | None = None,
) -> bool:
    momento_atual = momento_atual or agora_utc()
    expiracao = normalizar_data_utc(cadastro.pending_registration_expires_at)
    return expiracao is None or momento_atual >= expiracao


def excluir_cadastro_pendente(cadastro: CadastroPendente, banco: Session) -> None:
    banco.delete(cadastro)
    banco.commit()


def segundos_ate_reenvio(
    cadastro: CadastroPendente,
    momento_atual: datetime | None = None,
) -> int:
    ultimo_envio = normalizar_data_utc(cadastro.verification_code_sent_at)
    if not ultimo_envio:
        return 0
    momento_atual = momento_atual or agora_utc()
    espera = configuracoes.EMAIL_VERIFICATION_RESEND_COOLDOWN_SECONDS
    return max(0, math.ceil(espera - (momento_atual - ultimo_envio).total_seconds()))


def validar_limite_envios(
    cadastro: CadastroPendente,
    momento_atual: datetime,
    aplicar_intervalo: bool = True,
) -> None:
    ultimo_envio = normalizar_data_utc(cadastro.verification_code_sent_at)
    if aplicar_intervalo and ultimo_envio:
        segundos_restantes = segundos_ate_reenvio(cadastro, momento_atual)
        if segundos_restantes > 0:
            raise criar_excecao(
                status.HTTP_429_TOO_MANY_REQUESTS,
                "VERIFICATION_RESEND_COOLDOWN",
                f"Aguarde {segundos_restantes} segundos antes de solicitar outro código",
                headers={"Retry-After": str(segundos_restantes)},
                detalhes_adicionais={"retry_after_seconds": segundos_restantes},
            )

    inicio_janela = normalizar_data_utc(cadastro.verification_window_started_at)
    janela_expirada = not inicio_janela or momento_atual - inicio_janela >= timedelta(hours=1)
    if not janela_expirada and cadastro.verification_send_count >= configuracoes.EMAIL_VERIFICATION_MAX_SENDS_PER_HOUR:
        segundos_restantes = max(
            1,
            math.ceil((inicio_janela + timedelta(hours=1) - momento_atual).total_seconds()),
        )
        raise criar_excecao(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "VERIFICATION_SEND_LIMIT",
            "Limite de envios atingido. Tente novamente mais tarde",
            headers={"Retry-After": str(segundos_restantes)},
            detalhes_adicionais={"retry_after_seconds": segundos_restantes},
        )


def enviar_novo_codigo(
    cadastro: CadastroPendente,
    banco: Session,
    email_codigo_anterior: str | None = None,
) -> None:
    momento_atual = agora_utc()
    hash_anterior = cadastro.verification_code_hash
    codigo = gerar_codigo_verificacao()
    hash_codigo = gerar_hash_codigo(cadastro.email, codigo)
    while hash_codigo == hash_anterior or (
        email_codigo_anterior is not None
        and hash_anterior is not None
        and hmac.compare_digest(
            gerar_hash_codigo(email_codigo_anterior, codigo),
            hash_anterior,
        )
    ):
        codigo = gerar_codigo_verificacao()
        hash_codigo = gerar_hash_codigo(cadastro.email, codigo)

    cadastro.verification_code_hash = hash_codigo
    cadastro.verification_code_expires_at = momento_atual + timedelta(
        minutes=configuracoes.EMAIL_VERIFICATION_CODE_EXPIRE_MINUTES
    )
    cadastro.verification_attempts = 0
    cadastro.email_verified_at = None
    cadastro.pending_registration_expires_at = momento_atual + timedelta(
        hours=configuracoes.PENDING_REGISTRATION_EXPIRE_HOURS
    )
    banco.flush()

    try:
        enviar_codigo_verificacao(cadastro.email, cadastro.name, codigo)
    except ErroEnvioEmail as erro:
        banco.rollback()
        raise criar_excecao(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "EMAIL_DELIVERY_FAILED",
            "Não foi possível enviar o código agora. Tente reenviar em instantes",
        ) from erro

    inicio_janela = normalizar_data_utc(cadastro.verification_window_started_at)
    if not inicio_janela or momento_atual - inicio_janela >= timedelta(hours=1):
        cadastro.verification_window_started_at = momento_atual
        cadastro.verification_send_count = 1
    else:
        cadastro.verification_send_count += 1

    cadastro.verification_code_sent_at = momento_atual
    banco.commit()
    banco.refresh(cadastro)


def definir_cookie_sessao(
    resposta: Response,
    cadastro: CadastroPendente,
    banco: Session,
    duracao: timedelta,
) -> None:
    token = secrets.token_urlsafe(32)
    expiracao = agora_utc() + duracao
    cadastro.registration_session_token_hash = gerar_hash_sessao(token)
    cadastro.registration_session_expires_at = expiracao
    banco.commit()
    banco.refresh(cadastro)

    resposta.set_cookie(
        key=configuracoes.REGISTRATION_COOKIE_NAME,
        value=f"{cadastro.id}.{token}",
        max_age=max(1, int(duracao.total_seconds())),
        httponly=True,
        secure=configuracoes.COOKIE_SECURE,
        samesite=configuracoes.COOKIE_SAMESITE,
        domain=configuracoes.COOKIE_DOMAIN,
        path="/auth",
    )


def apagar_cookie_sessao(resposta: Response) -> None:
    resposta.delete_cookie(
        key=configuracoes.REGISTRATION_COOKIE_NAME,
        secure=configuracoes.COOKIE_SECURE,
        httponly=True,
        samesite=configuracoes.COOKIE_SAMESITE,
        domain=configuracoes.COOKIE_DOMAIN,
        path="/auth",
    )


def obter_cadastro_da_sessao(
    requisicao: Request,
    banco: Session,
    bloquear: bool = False,
) -> CadastroPendente:
    cookie = requisicao.cookies.get(configuracoes.REGISTRATION_COOKIE_NAME)
    if not cookie or "." not in cookie:
        raise criar_excecao(
            status.HTTP_401_UNAUTHORIZED,
            "REGISTRATION_SESSION_REQUIRED",
            "A sessão do cadastro não foi encontrada. Inicie novamente pelo nome e email",
        )

    identificador_texto, token = cookie.split(".", 1)
    try:
        identificador = uuid.UUID(identificador_texto)
    except ValueError as erro:
        raise criar_excecao(
            status.HTTP_401_UNAUTHORIZED,
            "INVALID_REGISTRATION_SESSION",
            "A sessão do cadastro é inválida. Inicie o cadastro novamente",
        ) from erro

    consulta = banco.query(CadastroPendente).filter(CadastroPendente.id == identificador)
    if bloquear:
        consulta = consulta.with_for_update()
    cadastro = consulta.first()
    if not cadastro or not cadastro.registration_session_token_hash:
        raise criar_excecao(
            status.HTTP_401_UNAUTHORIZED,
            "INVALID_REGISTRATION_SESSION",
            "A sessão do cadastro é inválida. Inicie o cadastro novamente",
        )
    if cadastro_pendente_expirado(cadastro):
        excluir_cadastro_pendente(cadastro, banco)
        raise criar_excecao(
            status.HTTP_410_GONE,
            "PENDING_REGISTRATION_EXPIRED",
            "O cadastro pendente expirou. Inicie um novo cadastro",
        )

    expiracao_sessao = normalizar_data_utc(cadastro.registration_session_expires_at)
    token_valido = hmac.compare_digest(
        cadastro.registration_session_token_hash,
        gerar_hash_sessao(token),
    )
    if not token_valido or not expiracao_sessao or agora_utc() >= expiracao_sessao:
        raise criar_excecao(
            status.HTTP_401_UNAUTHORIZED,
            "REGISTRATION_SESSION_EXPIRED",
            "A sessão do cadastro expirou. Confirme o email novamente",
        )
    return cadastro


def criar_resposta_cadastro(
    cadastro: CadastroPendente,
    mensagem: str,
    email_enviado: bool,
    segundos_reenvio: int | None = None,
) -> RespostaCadastroPendente:
    return RespostaCadastroPendente(
        id=cadastro.id,
        name=cadastro.name,
        email=cadastro.email,
        resend_after_seconds=(
            configuracoes.EMAIL_VERIFICATION_RESEND_COOLDOWN_SECONDS
            if segundos_reenvio is None
            else segundos_reenvio
        ),
        verification_email_sent=email_enviado,
        message=mensagem,
    )


@roteador.post(
    "/register",
    response_model=RespostaCadastroPendente,
    status_code=status.HTTP_201_CREATED,
)
def cadastrar_usuario(
    dados_usuario: CriacaoUsuario,
    resposta: Response,
    banco: Session = Depends(obter_banco),
):
    email = str(dados_usuario.email).strip().lower()
    if obter_usuario_por_email(banco, email):
        raise criar_excecao(
            status.HTTP_409_CONFLICT,
            "EMAIL_ALREADY_REGISTERED",
            "Este email já pertence a uma conta ativa",
        )

    cadastro = obter_cadastro_por_email(banco, email, bloquear=True)
    if cadastro and cadastro_pendente_expirado(cadastro):
        excluir_cadastro_pendente(cadastro, banco)
        cadastro = None

    if cadastro:
        cadastro.name = dados_usuario.name
        cadastro.email_verified_at = None
        banco.commit()
        segundos_reenvio = segundos_ate_reenvio(cadastro)
        email_enviado = False
        mensagem = "Cadastro pendente encontrado. Digite o código já enviado ou solicite outro"
        if segundos_reenvio == 0:
            validar_limite_envios(cadastro, agora_utc())
            enviar_novo_codigo(cadastro, banco)
            email_enviado = True
            segundos_reenvio = configuracoes.EMAIL_VERIFICATION_RESEND_COOLDOWN_SECONDS
            mensagem = "Enviamos um novo código para continuar seu cadastro"

        definir_cookie_sessao(
            resposta,
            cadastro,
            banco,
            timedelta(hours=configuracoes.PENDING_REGISTRATION_EXPIRE_HOURS),
        )
        resposta.status_code = status.HTTP_200_OK
        return criar_resposta_cadastro(cadastro, mensagem, email_enviado, segundos_reenvio)

    cadastro = CadastroPendente(
        name=dados_usuario.name,
        email=email,
        pending_registration_expires_at=agora_utc()
        + timedelta(hours=configuracoes.PENDING_REGISTRATION_EXPIRE_HOURS),
    )
    banco.add(cadastro)
    try:
        banco.commit()
    except IntegrityError as erro:
        banco.rollback()
        if obter_usuario_por_email(banco, email):
            mensagem = "Este email já pertence a uma conta ativa"
            codigo = "EMAIL_ALREADY_REGISTERED"
        else:
            mensagem = "Este email já possui um cadastro pendente. Tente continuar novamente"
            codigo = "EMAIL_HAS_PENDING_REGISTRATION"
        raise criar_excecao(status.HTTP_409_CONFLICT, codigo, mensagem) from erro

    banco.refresh(cadastro)
    enviar_novo_codigo(cadastro, banco)
    definir_cookie_sessao(
        resposta,
        cadastro,
        banco,
        timedelta(hours=configuracoes.PENDING_REGISTRATION_EXPIRE_HOURS),
    )
    return criar_resposta_cadastro(
        cadastro,
        "Enviamos um código para confirmar seu email",
        email_enviado=True,
    )


@roteador.post("/verify-email", response_model=RespostaConfirmacaoEmail)
def confirmar_email(
    dados: ConfirmacaoEmail,
    resposta: Response,
    banco: Session = Depends(obter_banco),
):
    email = str(dados.email).strip().lower()
    cadastro = obter_cadastro_por_email(banco, email, bloquear=True)
    if not cadastro:
        if obter_usuario_por_email(banco, email):
            raise criar_excecao(
                status.HTTP_409_CONFLICT,
                "ACCOUNT_ALREADY_ACTIVE",
                "Este email já pertence a uma conta ativa",
            )
        raise criar_excecao(
            status.HTTP_404_NOT_FOUND,
            "PENDING_ACCOUNT_NOT_FOUND",
            "Não existe um cadastro pendente para o email informado",
        )
    if cadastro_pendente_expirado(cadastro):
        excluir_cadastro_pendente(cadastro, banco)
        raise criar_excecao(
            status.HTTP_410_GONE,
            "PENDING_REGISTRATION_EXPIRED",
            "O cadastro pendente expirou. Inicie um novo cadastro",
        )

    momento_atual = agora_utc()
    expiracao = normalizar_data_utc(cadastro.verification_code_expires_at)
    if not cadastro.verification_code_hash or not expiracao:
        raise criar_excecao(
            status.HTTP_400_BAD_REQUEST,
            "VERIFICATION_CODE_NOT_REQUESTED",
            "Solicite um novo código de verificação",
        )
    if momento_atual >= expiracao:
        cadastro.verification_code_hash = None
        cadastro.verification_code_expires_at = None
        cadastro.verification_attempts = 0
        banco.commit()
        raise criar_excecao(
            status.HTTP_400_BAD_REQUEST,
            "VERIFICATION_CODE_EXPIRED",
            "O código expirou. Solicite um novo código",
        )
    if cadastro.verification_attempts >= configuracoes.EMAIL_VERIFICATION_MAX_ATTEMPTS:
        raise criar_excecao(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "VERIFICATION_ATTEMPTS_EXCEEDED",
            "Limite de tentativas atingido. Solicite um novo código",
        )

    hash_informado = gerar_hash_codigo(cadastro.email, dados.code)
    if not hmac.compare_digest(cadastro.verification_code_hash, hash_informado):
        cadastro.verification_attempts += 1
        tentativas_restantes = max(
            0,
            configuracoes.EMAIL_VERIFICATION_MAX_ATTEMPTS - cadastro.verification_attempts,
        )
        banco.commit()
        if tentativas_restantes == 0:
            raise criar_excecao(
                status.HTTP_429_TOO_MANY_REQUESTS,
                "VERIFICATION_ATTEMPTS_EXCEEDED",
                "Limite de tentativas atingido. Solicite um novo código",
            )
        raise criar_excecao(
            status.HTTP_400_BAD_REQUEST,
            "INVALID_VERIFICATION_CODE",
            f"O código informado é inválido. Você ainda possui {tentativas_restantes} tentativa(s)",
        )

    cadastro.email_verified_at = momento_atual
    cadastro.verification_code_hash = None
    cadastro.verification_code_expires_at = None
    cadastro.verification_attempts = 0
    banco.commit()
    definir_cookie_sessao(
        resposta,
        cadastro,
        banco,
        timedelta(minutes=configuracoes.REGISTRATION_COMPLETION_EXPIRE_MINUTES),
    )
    return RespostaConfirmacaoEmail(
        email=cadastro.email,
        message="Email confirmado. Agora crie sua senha para concluir o cadastro",
        completion_expires_seconds=configuracoes.REGISTRATION_COMPLETION_EXPIRE_MINUTES * 60,
    )


@roteador.post("/complete-registration", response_model=RespostaUsuario, status_code=status.HTTP_201_CREATED)
def concluir_cadastro(
    dados: ConclusaoCadastro,
    requisicao: Request,
    resposta: Response,
    banco: Session = Depends(obter_banco),
):
    cadastro = obter_cadastro_da_sessao(requisicao, banco, bloquear=True)
    if cadastro.email_verified_at is None:
        raise criar_excecao(
            status.HTTP_403_FORBIDDEN,
            "EMAIL_NOT_VERIFIED",
            "Confirme o código enviado ao email antes de criar a senha",
        )
    if obter_usuario_por_email(banco, cadastro.email):
        excluir_cadastro_pendente(cadastro, banco)
        apagar_cookie_sessao(resposta)
        raise criar_excecao(
            status.HTTP_409_CONFLICT,
            "EMAIL_ALREADY_REGISTERED",
            "Este email já pertence a uma conta ativa",
        )

    usuario = Usuario(
        name=cadastro.name,
        email=cadastro.email,
        password_hash=gerar_hash_senha(dados.password),
        email_verified=True,
    )
    banco.add(usuario)
    banco.delete(cadastro)
    try:
        banco.commit()
    except IntegrityError as erro:
        banco.rollback()
        raise criar_excecao(
            status.HTTP_409_CONFLICT,
            "EMAIL_ALREADY_REGISTERED",
            "Este email já pertence a uma conta ativa",
        ) from erro

    banco.refresh(usuario)
    apagar_cookie_sessao(resposta)
    return usuario


@roteador.post(
    "/resend-verification",
    response_model=RespostaMensagem,
    status_code=status.HTTP_202_ACCEPTED,
)
def reenviar_codigo(dados: ReenvioCodigoEmail, banco: Session = Depends(obter_banco)):
    email = str(dados.email).strip().lower()
    cadastro = obter_cadastro_por_email(banco, email, bloquear=True)
    if not cadastro:
        if obter_usuario_por_email(banco, email):
            raise criar_excecao(
                status.HTTP_409_CONFLICT,
                "ACCOUNT_ALREADY_ACTIVE",
                "Este email já pertence a uma conta ativa",
            )
        raise criar_excecao(
            status.HTTP_404_NOT_FOUND,
            "PENDING_ACCOUNT_NOT_FOUND",
            "Não existe um cadastro pendente para o email informado",
        )
    if cadastro_pendente_expirado(cadastro):
        excluir_cadastro_pendente(cadastro, banco)
        raise criar_excecao(
            status.HTTP_410_GONE,
            "PENDING_REGISTRATION_EXPIRED",
            "O cadastro pendente expirou. Inicie um novo cadastro",
        )

    validar_limite_envios(cadastro, agora_utc())
    enviar_novo_codigo(cadastro, banco)
    return RespostaMensagem(
        message="Um novo código foi enviado para o seu email",
        resend_after_seconds=configuracoes.EMAIL_VERIFICATION_RESEND_COOLDOWN_SECONDS,
    )


@roteador.post("/change-verification-email", response_model=RespostaCadastroPendente)
def corrigir_email_pendente(
    dados: CorrecaoEmailPendente,
    requisicao: Request,
    resposta: Response,
    banco: Session = Depends(obter_banco),
):
    email_atual = str(dados.current_email).strip().lower()
    novo_email = str(dados.new_email).strip().lower()
    cadastro = obter_cadastro_da_sessao(requisicao, banco, bloquear=True)

    if cadastro.email != email_atual:
        raise criar_excecao(
            status.HTTP_400_BAD_REQUEST,
            "PENDING_EMAIL_MISMATCH",
            "O email atual não corresponde ao cadastro pendente desta sessão",
        )
    if novo_email == email_atual:
        raise criar_excecao(
            status.HTTP_400_BAD_REQUEST,
            "EMAIL_NOT_CHANGED",
            "Informe um email diferente do atual",
        )
    if obter_usuario_por_email(banco, novo_email):
        raise criar_excecao(
            status.HTTP_409_CONFLICT,
            "EMAIL_ALREADY_REGISTERED",
            "O novo email já pertence a uma conta ativa",
        )

    outro_cadastro = obter_cadastro_por_email(banco, novo_email)
    if outro_cadastro:
        if cadastro_pendente_expirado(outro_cadastro):
            excluir_cadastro_pendente(outro_cadastro, banco)
            cadastro = obter_cadastro_da_sessao(requisicao, banco, bloquear=True)
        else:
            raise criar_excecao(
                status.HTTP_409_CONFLICT,
                "EMAIL_HAS_PENDING_REGISTRATION",
                "O novo email já possui um cadastro pendente",
            )

    validar_limite_envios(cadastro, agora_utc(), aplicar_intervalo=False)
    cadastro.email = novo_email
    try:
        enviar_novo_codigo(cadastro, banco, email_codigo_anterior=email_atual)
    except IntegrityError as erro:
        banco.rollback()
        if obter_usuario_por_email(banco, novo_email):
            codigo = "EMAIL_ALREADY_REGISTERED"
            mensagem = "O novo email já pertence a uma conta ativa"
        else:
            codigo = "EMAIL_HAS_PENDING_REGISTRATION"
            mensagem = "O novo email já possui um cadastro pendente"
        raise criar_excecao(status.HTTP_409_CONFLICT, codigo, mensagem) from erro

    definir_cookie_sessao(
        resposta,
        cadastro,
        banco,
        timedelta(hours=configuracoes.PENDING_REGISTRATION_EXPIRE_HOURS),
    )
    return criar_resposta_cadastro(
        cadastro,
        "Email corrigido. Enviamos um novo código para o endereço informado",
        email_enviado=True,
    )


@roteador.post("/login", response_model=RespostaToken)
def entrar(
    resposta: Response,
    dados_formulario: OAuth2PasswordRequestForm = Depends(),
    banco: Session = Depends(obter_banco),
):
    email = dados_formulario.username.strip().lower()
    usuario = obter_usuario_por_email(banco, email)
    if not usuario:
        cadastro = obter_cadastro_por_email(banco, email)
        if cadastro:
            if cadastro_pendente_expirado(cadastro):
                excluir_cadastro_pendente(cadastro, banco)
                raise criar_excecao(
                    status.HTTP_410_GONE,
                    "PENDING_REGISTRATION_EXPIRED",
                    "O cadastro pendente expirou. Inicie um novo cadastro",
                )
            raise criar_excecao(
                status.HTTP_403_FORBIDDEN,
                "REGISTRATION_NOT_COMPLETED",
                "Este cadastro ainda não foi concluído. Confirme o email e crie sua senha",
            )
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email ou senha incorretos")
    if not verificar_senha(dados_formulario.password, usuario.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email ou senha incorretos")

    token_acesso = criar_token_acesso({"sub": str(usuario.id), "email": usuario.email})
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


@roteador.get("/me", response_model=RespostaUsuario)
def ler_usuario_atual(usuario_atual: Usuario = Depends(obter_usuario_atual)):
    return usuario_atual
