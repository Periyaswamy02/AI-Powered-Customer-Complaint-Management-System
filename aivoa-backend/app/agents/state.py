from typing import TypedDict, Optional, List


class ExtractionState(TypedDict, total=False):
    raw_text: str
    extracted_fields: dict
    missing_fields: List[str]
    is_complete: bool
    duplicate_of: Optional[str]
    duplicate_score: float
    risk: dict          # {severity, priority, suggested_action, rationale, confidence}
    progress_log: List[str]   # human-readable steps, streamed to the UI as SSE events


class ChatEditState(TypedDict, total=False):
    complaint_snapshot: dict
    user_message: str
    intent: str                # "field_edit" | "question"
    field_updates: dict
    assistant_reply: str
    risk_affected: bool
