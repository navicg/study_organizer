from pydantic import BaseModel, EmailStr


class SolicitacaoLogin(BaseModel):
    email: EmailStr
    password: str


class RespostaToken(BaseModel):
    access_token: str
    token_type: str = "bearer"
