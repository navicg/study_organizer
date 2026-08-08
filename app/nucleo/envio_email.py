import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr
from html import escape

from app.nucleo.configuracao import obter_configuracoes


logger = logging.getLogger(__name__)


class ErroEnvioEmail(RuntimeError):
    pass


def enviar_codigo_verificacao(email_destino: str, nome_destinatario: str, codigo: str) -> None:
    configuracoes = obter_configuracoes()
    email_remetente = configuracoes.SMTP_FROM_EMAIL or configuracoes.SMTP_USERNAME

    if not configuracoes.SMTP_HOST or not email_remetente:
        raise ErroEnvioEmail("O serviço de envio de e-mail não está configurado")

    mensagem = EmailMessage()
    mensagem["Subject"] = "Seu código de verificação — Study Organizer"
    mensagem["From"] = formataddr((configuracoes.SMTP_FROM_NAME, email_remetente))
    mensagem["To"] = email_destino
    mensagem.set_content(
        f"Olá, {nome_destinatario}!\n\n"
        f"Seu código de verificação é: {codigo}\n\n"
        f"Ele expira em {configuracoes.EMAIL_VERIFICATION_CODE_EXPIRE_MINUTES} minutos. "
        "Se você não solicitou este cadastro, ignore esta mensagem."
    )
    mensagem.add_alternative(
        f"""
        <!doctype html>
        <html lang="pt-BR">
          <body style="margin:0;background:#f7f1e8;color:#493d38;font-family:Arial,sans-serif;padding:32px 16px">
            <div style="max-width:520px;margin:auto;background:#fffdf9;border:1px solid #e6d9cc;border-radius:20px;padding:32px">
              <p style="margin:0 0 8px;color:#65613f;font-size:14px;font-weight:700">STUDY ORGANIZER</p>
              <h1 style="margin:0 0 16px;color:#6b403b;font-size:25px">Confirme seu e-mail</h1>
              <p style="line-height:1.6">Olá, {escape(nome_destinatario)}! Use o código abaixo para ativar sua conta:</p>
              <p style="margin:24px 0;padding:18px;border-radius:14px;background:#ebe1c6;color:#6b403b;font-size:30px;font-weight:700;letter-spacing:8px;text-align:center">{escape(codigo)}</p>
              <p style="line-height:1.6">O código expira em {configuracoes.EMAIL_VERIFICATION_CODE_EXPIRE_MINUTES} minutos.</p>
              <p style="margin-bottom:0;color:#746b65;font-size:13px">Se você não solicitou este cadastro, ignore esta mensagem.</p>
            </div>
          </body>
        </html>
        """,
        subtype="html",
    )

    try:
        if configuracoes.SMTP_USE_SSL:
            cliente_smtp = smtplib.SMTP_SSL(
                configuracoes.SMTP_HOST,
                configuracoes.SMTP_PORT,
                timeout=configuracoes.SMTP_TIMEOUT_SECONDS,
                context=ssl.create_default_context(),
            )
        else:
            cliente_smtp = smtplib.SMTP(
                configuracoes.SMTP_HOST,
                configuracoes.SMTP_PORT,
                timeout=configuracoes.SMTP_TIMEOUT_SECONDS,
            )

        with cliente_smtp as servidor:
            servidor.ehlo()
            if configuracoes.SMTP_USE_TLS:
                servidor.starttls(context=ssl.create_default_context())
                servidor.ehlo()
            if configuracoes.SMTP_USERNAME and configuracoes.SMTP_PASSWORD:
                servidor.login(configuracoes.SMTP_USERNAME, configuracoes.SMTP_PASSWORD)
            servidor.send_message(mensagem)
    except (OSError, smtplib.SMTPException) as erro:
        logger.exception("Não foi possível enviar o código de verificação")
        raise ErroEnvioEmail("Não foi possível enviar o e-mail de verificação") from erro
