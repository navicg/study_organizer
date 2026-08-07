import uuid
from sqlalchemy import Column, DateTime
from sqlalchemy.dialects.postgresql import UUID
from app.banco_dados import Base
from app.nucleo.datas import agora_utc

class ModeloBase(Base):
    __abstract__ = True  # Não cria tabela para essa classe
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at = Column(DateTime(timezone=True), default=agora_utc)
    updated_at = Column(DateTime(timezone=True), default=agora_utc, onupdate=agora_utc)
