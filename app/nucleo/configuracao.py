from functools import lru_cache
from typing import Literal

from pydantic import field_validator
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

    @field_validator("COOKIE_DOMAIN", mode="before")
    @classmethod
    def normalizar_dominio_cookie(cls, valor: str | None) -> str | None:
        if isinstance(valor, str) and not valor.strip():
            return None
        return valor

    @property
    def origens_cors(self) -> list[str]:
        return [origem.strip().rstrip("/") for origem in self.CORS_ORIGINS.split(",") if origem.strip()]


@lru_cache
def obter_configuracoes() -> Configuracoes:
    return Configuracoes()
