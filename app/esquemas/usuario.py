from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, StringConstraints, field_validator
from uuid import UUID
from datetime import datetime


class UsuarioBase(BaseModel):
    name: str
    email: EmailStr


class CriacaoUsuario(UsuarioBase):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
    password: Annotated[str, StringConstraints(min_length=8, max_length=72)]

    @field_validator("email", mode="before")
    @classmethod
    def normalizar_email(cls, valor: str) -> str:
        return valor.strip().lower() if isinstance(valor, str) else valor

    @field_validator("password")
    @classmethod
    def validar_senha(cls, valor: str) -> str:
        if len(valor.encode("utf-8")) > 72:
            raise ValueError("A senha deve ter no máximo 72 bytes")
        if not any(caractere.isalpha() for caractere in valor):
            raise ValueError("A senha deve conter pelo menos uma letra")
        if not any(caractere.isdigit() for caractere in valor):
            raise ValueError("A senha deve conter pelo menos um número")
        return valor


class RespostaUsuario(UsuarioBase):
    id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CredenciaisUsuario(BaseModel):
    email: EmailStr
    password: str


class RespostaToken(BaseModel):
    access_token: str
    token_type: str = "bearer"


# Para decodificar JWT
class ConteudoToken(BaseModel):
    sub: str
    email: str
