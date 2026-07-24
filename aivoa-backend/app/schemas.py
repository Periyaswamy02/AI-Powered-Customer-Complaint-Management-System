import uuid
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel


class ComplaintOut(BaseModel):
    id: uuid.UUID
    status: str

    complaint_source: Optional[str] = None
    customer_name: Optional[str] = None

    product_name: Optional[str] = None
    product_strength_grade: Optional[str] = None
    batch_lot_number: Optional[str] = None
    manufacturing_date: Optional[date] = None
    expiry_date: Optional[date] = None
    quantity_affected: Optional[float] = None
    quantity_unit: Optional[str] = None

    complaint_type: Optional[str] = None
    complaint_date: Optional[date] = None
    detailed_description: Optional[str] = None

    ai_severity: Optional[str] = None
    ai_priority: Optional[str] = None
    ai_suggested_action: Optional[str] = None
    ai_risk_rationale: Optional[str] = None
    ai_confidence: Optional[float] = None

    field_source: Optional[dict] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ComplaintPatch(BaseModel):
    """Manual edits — AI-locked fields (ai_*) are intentionally excluded."""
    complaint_source: Optional[str] = None
    customer_name: Optional[str] = None
    product_name: Optional[str] = None
    product_strength_grade: Optional[str] = None
    batch_lot_number: Optional[str] = None
    manufacturing_date: Optional[date] = None
    expiry_date: Optional[date] = None
    quantity_affected: Optional[float] = None
    quantity_unit: Optional[str] = None
    complaint_type: Optional[str] = None
    complaint_date: Optional[date] = None
    detailed_description: Optional[str] = None


class TextIngestRequest(BaseModel):
    text: str


class ChatMessageIn(BaseModel):
    content: str


class ChatMessageOut(BaseModel):
    id: uuid.UUID
    role: str
    content: str
    field_updates: Optional[dict] = None
    created_at: datetime

    class Config:
        from_attributes = True


class IngestRunOut(BaseModel):
    run_id: uuid.UUID
    complaint: ComplaintOut
