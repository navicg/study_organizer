import uuid

from sqlalchemy import Column, DateTime, Integer, String
from sqlalchemy.dialects.postgresql import UUID

from app.banco_dados import Base
from app.nucleo.datas import agora_utc


class CadastroPendente(Base):
    __tablename__ = "pending_registrations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    verification_code_hash = Column(String(64), nullable=True)
    verification_code_expires_at = Column(DateTime(timezone=True), nullable=True)
    verification_code_sent_at = Column(DateTime(timezone=True), nullable=True)
    verification_send_count = Column(Integer, nullable=False, default=0)
    verification_window_started_at = Column(DateTime(timezone=True), nullable=True)
    verification_attempts = Column(Integer, nullable=False, default=0)
    email_verified_at = Column(DateTime(timezone=True), nullable=True)
    registration_session_token_hash = Column(String(64), nullable=True)
    registration_session_expires_at = Column(DateTime(timezone=True), nullable=True)
    pending_registration_expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=agora_utc)
