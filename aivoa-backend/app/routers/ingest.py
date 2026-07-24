import json
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from sse_starlette.sse import EventSourceResponse

from app.database import get_db, SessionLocal
from app.models.complaint import Complaint, AgentRun, ComplaintEmbedding
from app.agents.document_parser import parse_document
from app.agents.graph_extraction import extraction_graph
from app.utils import normalize_date_value, normalize_enum_value, DATE_FIELDS, ENUM_FIELDS

router = APIRouter(prefix="/api/complaints", tags=["ingest"])

AI_WRITTEN_FIELDS = {
    "complaint_source", "customer_name", "product_name", "product_strength_grade",
    "batch_lot_number", "manufacturing_date", "expiry_date", "quantity_affected",
    "quantity_unit", "complaint_type", "complaint_date", "detailed_description",
}


def _apply_extraction_result(complaint: Complaint, final_state: dict):
    """Writes extracted fields + AI risk assessment onto the complaint row.
    Both extracted fields and risk fields are marked source='ai' for audit."""
    field_source = dict(complaint.field_source or {})

    for key, value in (final_state.get("extracted_fields") or {}).items():
        if key in AI_WRITTEN_FIELDS and value not in (None, ""):
            if key in DATE_FIELDS:
                value = normalize_date_value(value)
            elif key in ENUM_FIELDS:
                value = normalize_enum_value(key, value)
            if value is None:
                continue  # unparseable/invalid value — leave field as-is rather than crash or corrupt the UI
            setattr(complaint, key, value)
            field_source[key] = "ai"

    risk = final_state.get("risk") or {}
    if risk:
        complaint.ai_severity = risk.get("severity")
        complaint.ai_priority = risk.get("priority")
        complaint.ai_suggested_action = risk.get("suggested_action")
        complaint.ai_risk_rationale = risk.get("rationale")
        complaint.ai_confidence = risk.get("confidence")

    if final_state.get("is_complete"):
        complaint.status = "under_investigation" if risk else "pending_triage"

    complaint.field_source = field_source


def _run_and_stream(complaint_id: uuid.UUID, raw_text: str, trigger_type: str):
    """Runs the LangGraph extraction graph, yielding an SSE event after every node
    completes (drives the 'Extraction Progress' bar + AI Assistant chat bubbles).

    NOTE: this generator runs *after* the endpoint function returns (EventSourceResponse
    streams it in the background), so it cannot reuse the request-scoped Depends(get_db)
    session — FastAPI closes that session as soon as the endpoint returns. Instead it
    opens and closes its own session for the lifetime of the stream."""

    def event_gen():
        db = SessionLocal()
        try:
            complaint = db.get(Complaint, complaint_id)
            if not complaint:
                yield {"event": "error", "data": json.dumps({"message": "Complaint not found"})}
                return

            started = time.time()
            final_state = {}
            step_count, total_steps = 0, 4  # extract, completeness, duplicate, risk (approx, for % display)

            for step_output in extraction_graph.stream({"raw_text": raw_text, "progress_log": []}):
                node_name, node_state = next(iter(step_output.items()))
                final_state.update(node_state)
                step_count += 1
                progress_pct = min(int(step_count / total_steps * 100), 95)
                message = (node_state.get("progress_log") or ["Processing..."])[-1]
                yield {
                    "event": "progress",
                    "data": json.dumps({"step": node_name, "progress": progress_pct, "message": message}),
                }

            _apply_extraction_result(complaint, final_state)
            db.add(AgentRun(
                complaint_id=complaint_id, trigger_type=trigger_type,
                graph_state=final_state, duration_ms=int((time.time() - started) * 1000),
            ))
            if not final_state.get("duplicate_of"):
                db.add(ComplaintEmbedding(
                    complaint_id=complaint_id,
                    embedding_summary=(final_state.get("extracted_fields") or {}).get("detailed_description", ""),
                ))
            db.commit()
            db.refresh(complaint)

            yield {
                "event": "complete",
                "data": json.dumps({
                    "progress": 100,
                    "missing_fields": final_state.get("missing_fields", []),
                    "complaint_id": str(complaint.id),
                }),
            }
        except Exception as exc:
            db.rollback()
            yield {"event": "error", "data": json.dumps({"message": str(exc)})}
        finally:
            db.close()

    return EventSourceResponse(
        event_gen(),
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/{complaint_id}/ingest/text")
def ingest_text(complaint_id: uuid.UUID, text: str, db: Session = Depends(get_db)):
    if not db.get(Complaint, complaint_id):
        raise HTTPException(404, "Complaint not found")
    return _run_and_stream(complaint_id, text, "text_paste")


@router.post("/{complaint_id}/ingest/document")
async def ingest_document(complaint_id: uuid.UUID, file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not db.get(Complaint, complaint_id):
        raise HTTPException(404, "Complaint not found")
    content = await file.read()
    raw_text = parse_document(file.filename, content)
    return _run_and_stream(complaint_id, raw_text, "document_upload")
