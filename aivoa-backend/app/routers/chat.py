import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.complaint import Complaint, ComplaintChatMessage
from app.schemas import ChatMessageIn, ChatMessageOut, ComplaintOut
from app.agents.graph_chat import chat_graph
from app.utils import normalize_date_value, DATE_FIELDS

router = APIRouter(prefix="/api/complaints", tags=["chat"])


@router.get("/{complaint_id}/chat", response_model=list[ChatMessageOut])
def get_history(complaint_id: uuid.UUID, db: Session = Depends(get_db)):
    return (
        db.query(ComplaintChatMessage)
        .filter_by(complaint_id=complaint_id)
        .order_by(ComplaintChatMessage.created_at)
        .all()
    )


@router.post("/{complaint_id}/chat")
def send_message(complaint_id: uuid.UUID, msg: ChatMessageIn, db: Session = Depends(get_db)):
    complaint = db.get(Complaint, complaint_id)
    if not complaint:
        raise HTTPException(404, "Complaint not found")

    db.add(ComplaintChatMessage(complaint_id=complaint_id, role="user", content=msg.content))

    snapshot = ComplaintOut.model_validate(complaint).model_dump(mode="json")
    result = chat_graph.invoke({"complaint_snapshot": snapshot, "user_message": msg.content})

    field_source = dict(complaint.field_source or {})
    for key, value in (result.get("field_updates") or {}).items():
        if key in DATE_FIELDS:
            value = normalize_date_value(value)
            if value is None:
                continue  # unparseable date from the LLM — skip rather than crash the commit
        setattr(complaint, key, value)
        field_source[key] = "ai" if key.startswith("ai_") else "manual"  # chat-driven edits are user-directed
    complaint.field_source = field_source

    assistant_msg = ComplaintChatMessage(
        complaint_id=complaint_id, role="assistant",
        content=result.get("assistant_reply", ""),
        field_updates=result.get("field_updates", {}),
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(complaint)
    db.refresh(assistant_msg)

    return {
        "message": ChatMessageOut.model_validate(assistant_msg),
        "complaint": ComplaintOut.model_validate(complaint),
    }
