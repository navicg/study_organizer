from functools import lru_cache
from typing import Literal

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Configuracoes(BaseSettings):
    DATABASE_URL: str
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    CORS_ORIGINS: str = "http://127.0.0.1:5500,http://localhost:5500"
    COOKIE_NAME: str = "study_organizer_access_token"
    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: Literal["lax", "strict", "none"] = "lax"
    COOKIE_DOMAIN: str | None = None
    SMTP_HOST: str | None = None
    SMTP_PORT: int = 587
    SMTP_USERNAME: str | None = None
    SMTP_PASSWORD: str | None = None
    SMTP_FROM_EMAIL: str | None = None
    SMTP_FROM_NAME: str = "Study Organizer"
    SMTP_USE_TLS: bool = True
    SMTP_USE_SSL: bool = False
    SMTP_TIMEOUT_SECONDS: int = 10
    EMAIL_VERIFICATION_CODE_EXPIRE_MINUTES: int = 10
    EMAIL_VERIFICATION_RESEND_COOLDOWN_SECONDS: int = 60
    EMAIL_VERIFICATION_MAX_SENDS_PER_HOUR: int = 5
    EMAIL_VERIFICATION_MAX_ATTEMPTS: int = 5
    PENDING_REGISTRATION_EXPIRE_HOURS: int = 24
    REGISTRATION_COMPLETION_EXPIRE_MINUTES: int = 15
    REGISTRATION_COOKIE_NAME: str = "study_organizer_registration"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("SECRET_KEY")
    @classmethod
    def validar_chave_secreta(cls, valor: str) -> str:
        valores_inseguros = {
            "dev-secret-key",
            "substitua-por-uma-chave-aleatoria-com-pelo-menos-32-caracteres",
        }
        if not valor.strip() or valor in valores_inseguros:
            raise ValueError("SECRET_KEY deve ser configurada com um valor seguro")
        return valor

    @field_validator("ACCESS_TOKEN_EXPIRE_MINUTES")
    @classmethod
    def validar_expiracao_token(cls, valor: int) -> int:
        if valor <= 0:
            raise ValueError("ACCESS_TOKEN_EXPIRE_MINUTES deve ser maior que zero")
        return valor

    @field_validator(
        "SMTP_PORT",
        "SMTP_TIMEOUT_SECONDS",
        "EMAIL_VERIFICATION_CODE_EXPIRE_MINUTES",
        "EMAIL_VERIFICATION_RESEND_COOLDOWN_SECONDS",
        "EMAIL_VERIFICATION_MAX_SENDS_PER_HOUR",
        "EMAIL_VERIFICATION_MAX_ATTEMPTS",
        "PENDING_REGISTRATION_EXPIRE_HOURS",
        "REGISTRATION_COMPLETION_EXPIRE_MINUTES",
    )
    @classmethod
    def validar_inteiro_positivo(cls, valor: int) -> int:
        if valor <= 0:
            raise ValueError("As configurações numéricas de e-mail devem ser maiores que zero")
        return valor

    @field_validator("COOKIE_DOMAIN", mode="before")
    @classmethod
    def normalizar_dominio_cookie(cls, valor: str | None) -> str | None:
        if isinstance(valor, str) and not valor.strip():
            return None
        return valor

    @field_validator(
        "SMTP_HOST",
        "SMTP_USERNAME",
        "SMTP_PASSWORD",
        "SMTP_FROM_EMAIL",
        mode="before",
    )
    @classmethod
    def normalizar_configuracao_opcional(cls, valor: str | None) -> str | None:
        if isinstance(valor, str) and not valor.strip():
            return None
        return valor

    @model_validator(mode="after")
    def validar_seguranca_smtp(self):
        if self.SMTP_USE_TLS and self.SMTP_USE_SSL:
            raise ValueError("SMTP_USE_TLS e SMTP_USE_SSL não podem estar ativos ao mesmo tempo")
        if bool(self.SMTP_USERNAME) != bool(self.SMTP_PASSWORD):
            raise ValueError("SMTP_USERNAME e SMTP_PASSWORD devem ser informados juntos")
        return self

    @property
    def origens_cors(self) -> list[str]:
        return [origem.strip().rstrip("/") for origem in self.CORS_ORIGINS.split(",") if origem.strip()]


@lru_cache
def obter_configuracoes() -> Configuracoes:
    return Configuracoes()
