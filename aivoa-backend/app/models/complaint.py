import uuid
from datetime import datetime

from sqlalchemy import Column, String, Text, Numeric, Date, DateTime, ForeignKey, Integer, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class Complaint(Base):
    __tablename__ = "complaints"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    status = Column(String(30), nullable=False, default="pending_triage")

    # Section 1: Origin & Customer
    complaint_source = Column(String(50))
    customer_name = Column(String(255))

    # Section 2: Product & Batch
    product_name = Column(String(255))
    product_strength_grade = Column(String(100))
    batch_lot_number = Column(String(100))
    manufacturing_date = Column(Date)
    expiry_date = Column(Date)
    quantity_affected = Column(Numeric)
    quantity_unit = Column(String(20))

    # Section 3: Complaint Details
    complaint_type = Column(String(100))
    complaint_date = Column(Date)
    detailed_description = Column(Text)

    # Section 4: AI Co-Pilot Risk Assessment (AI-only writes, locked in UI)
    ai_severity = Column(String(20))
    ai_priority = Column(String(20))
    ai_suggested_action = Column(Text)
    ai_risk_rationale = Column(Text)
    ai_confidence = Column(Numeric)

    # Field provenance for audit trail: {"customer_name": "ai" | "manual", ...}
    field_source = Column(JSON, default=dict)

    source_document_path = Column(String(500))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(String(255))

    chat_messages = relationship("ComplaintChatMessage", back_populates="complaint", cascade="all, delete-orphan")
    agent_runs = relationship("AgentRun", back_populates="complaint", cascade="all, delete-orphan")


class ComplaintChatMessage(Base):
    __tablename__ = "complaint_chat_messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    complaint_id = Column(UUID(as_uuid=True), ForeignKey("complaints.id", ondelete="CASCADE"))
    role = Column(String(20), nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    field_updates = Column(JSON)  # what the AI changed as a result of this turn
    created_at = Column(DateTime, default=datetime.utcnow)

    complaint = relationship("Complaint", back_populates="chat_messages")


class AgentRun(Base):
    __tablename__ = "agent_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    complaint_id = Column(UUID(as_uuid=True), ForeignKey("complaints.id", ondelete="CASCADE"))
    trigger_type = Column(String(30))  # document_upload, text_paste, chat_edit
    graph_state = Column(JSON)
    duration_ms = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)

    complaint = relationship("Complaint", back_populates="agent_runs")


class ComplaintEmbedding(Base):
    __tablename__ = "complaint_embeddings"

    complaint_id = Column(UUID(as_uuid=True), ForeignKey("complaints.id", ondelete="CASCADE"), primary_key=True)
    embedding_summary = Column(Text)  # normalized text used for similarity comparison
