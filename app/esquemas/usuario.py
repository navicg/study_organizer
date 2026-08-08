from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, StringConstraints, field_validator, model_validator


class UsuarioBase(BaseModel):
    name: str
    email: EmailStr


class CriacaoUsuario(UsuarioBase):
    """Dados iniciais do cadastro, antes da confirmação do email."""

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]

    @field_validator("email", mode="before")
    @classmethod
    def normalizar_email(cls, valor: str) -> str:
        return valor.strip().lower() if isinstance(valor, str) else valor


class ConclusaoCadastro(BaseModel):
    password: Annotated[str, StringConstraints(min_length=8, max_length=72)]
    confirm_password: Annotated[str, StringConstraints(min_length=8, max_length=72)]

    @field_validator("password", "confirm_password")
    @classmethod
    def validar_senha(cls, valor: str) -> str:
        if len(valor.encode("utf-8")) > 72:
            raise ValueError("A senha deve ter no máximo 72 bytes")
        if not any(caractere.isalpha() for caractere in valor):
            raise ValueError("A senha deve conter pelo menos uma letra")
        if not any("0" <= caractere <= "9" for caractere in valor):
            raise ValueError("A senha deve conter pelo menos um número")
        return valor

    @model_validator(mode="after")
    def validar_confirmacao_senha(self):
        if self.password != self.confirm_password:
            raise ValueError("A confirmação da senha não corresponde à senha informada")
        return self


class RespostaUsuario(UsuarioBase):
    id: UUID
    email_verified: bool
    account_status: Literal["active"]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RespostaCadastroPendente(UsuarioBase):
    id: UUID
    account_status: Literal["pending"] = "pending"
    resend_after_seconds: int
    verification_email_sent: bool
    message: str

    model_config = ConfigDict(from_attributes=True)


class RespostaConfirmacaoEmail(BaseModel):
    email: EmailStr
    message: str
    completion_expires_seconds: int


class CredenciaisUsuario(BaseModel):
    email: EmailStr
    password: str


class RespostaToken(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ConfirmacaoEmail(BaseModel):
    email: EmailStr
    code: Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^\d{6}$")]

    @field_validator("email", mode="before")
    @classmethod
    def normalizar_email(cls, valor: str) -> str:
        return valor.strip().lower() if isinstance(valor, str) else valor


class ReenvioCodigoEmail(BaseModel):
    email: EmailStr

    @field_validator("email", mode="before")
    @classmethod
    def normalizar_email(cls, valor: str) -> str:
        return valor.strip().lower() if isinstance(valor, str) else valor


class CorrecaoEmailPendente(BaseModel):
    current_email: EmailStr
    new_email: EmailStr

    @field_validator("current_email", "new_email", mode="before")
    @classmethod
    def normalizar_email(cls, valor: str) -> str:
        return valor.strip().lower() if isinstance(valor, str) else valor


class RespostaMensagem(BaseModel):
    message: str
    resend_after_seconds: int | None = None


class ConteudoToken(BaseModel):
    sub: str
    email: str
