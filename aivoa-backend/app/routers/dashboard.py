from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.complaint import Complaint

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    by_severity = dict(
        db.query(Complaint.ai_severity, func.count(Complaint.id)).group_by(Complaint.ai_severity).all()
    )
    by_type = dict(
        db.query(Complaint.complaint_type, func.count(Complaint.id)).group_by(Complaint.complaint_type).all()
    )
    by_status = dict(
        db.query(Complaint.status, func.count(Complaint.id)).group_by(Complaint.status).all()
    )
    return {"bySeverity": by_severity, "byType": by_type, "byStatus": by_status}
