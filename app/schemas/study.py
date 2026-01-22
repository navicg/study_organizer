from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from typing import Optional

class SubjectCreate(BaseModel):
    name: str

class SubjectResponse(BaseModel):
    id: UUID
    name: str
    created_at: datetime

    class Config:
        from_attributes = True

class TaskCreate(BaseModel):
    title: str
    description: str | None = None
    subject_id: UUID

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    completed: Optional[bool] = None

class TaskResponse(BaseModel):
    id: UUID
    title: str
    description: str | None
    completed: bool
    subject_id: UUID
    user_id: UUID
    created_at: datetime

    class Config:
        from_attributes = True