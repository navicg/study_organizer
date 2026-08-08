from sqlalchemy import Boolean, Column, DateTime, String
from sqlalchemy.dialects.postgresql import UUID
import uuid

from app.banco_dados import Base
from app.nucleo.datas import agora_utc

class Usuario(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    email_verified = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=agora_utc)

    @property
    def account_status(self) -> str:
        return "active"
