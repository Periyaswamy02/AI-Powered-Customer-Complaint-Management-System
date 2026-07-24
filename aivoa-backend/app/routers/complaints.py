import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.complaint import Complaint
from app.schemas import ComplaintOut, ComplaintPatch

router = APIRouter(prefix="/api/complaints", tags=["complaints"])


@router.post("", response_model=ComplaintOut)
def create_draft(db: Session = Depends(get_db)):
    """Called when the user opens 'Log Customer Complaint' — creates an empty draft
    the right-hand AI assistant will populate."""
    complaint = Complaint(status="pending_triage", field_source={})
    db.add(complaint)
    db.commit()
    db.refresh(complaint)
    return complaint


@router.get("", response_model=list[ComplaintOut])
def list_complaints(db: Session = Depends(get_db)):
    return db.query(Complaint).order_by(Complaint.created_at.desc()).all()


@router.get("/{complaint_id}", response_model=ComplaintOut)
def get_complaint(complaint_id: uuid.UUID, db: Session = Depends(get_db)):
    complaint = db.get(Complaint, complaint_id)
    if not complaint:
        raise HTTPException(404, "Complaint not found")
    return complaint


@router.patch("/{complaint_id}", response_model=ComplaintOut)
def update_complaint(complaint_id: uuid.UUID, patch: ComplaintPatch, db: Session = Depends(get_db)):
    """Manual edits to non-AI fields. ai_severity/priority/suggested_action/rationale
    are intentionally not part of ComplaintPatch — those are AI-only writes."""
    complaint = db.get(Complaint, complaint_id)
    if not complaint:
        raise HTTPException(404, "Complaint not found")

    updates = patch.model_dump(exclude_unset=True)
    field_source = dict(complaint.field_source or {})
    for key, value in updates.items():
        setattr(complaint, key, value)
        field_source[key] = "manual"
    complaint.field_source = field_source

    db.commit()
    db.refresh(complaint)
    return complaint


@router.delete("/{complaint_id}")
def delete_complaint(complaint_id: uuid.UUID, db: Session = Depends(get_db)):
    complaint = db.get(Complaint, complaint_id)
    if not complaint:
        raise HTTPException(404, "Complaint not found")
    db.delete(complaint)
    db.commit()
    return {"deleted": True}
