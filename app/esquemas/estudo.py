from pydantic import BaseModel, ConfigDict
from uuid import UUID
from datetime import datetime
from typing import Optional

class CriacaoMateria(BaseModel):
    name: str

class RespostaMateria(BaseModel):
    id: UUID
    name: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class CriacaoTarefa(BaseModel):
    title: str
    description: str | None = None
    subject_id: UUID

class AtualizacaoTarefa(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    completed: Optional[bool] = None

class RespostaTarefa(BaseModel):
    id: UUID
    title: str
    description: str | None
    completed: bool
    subject_id: UUID
    user_id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
