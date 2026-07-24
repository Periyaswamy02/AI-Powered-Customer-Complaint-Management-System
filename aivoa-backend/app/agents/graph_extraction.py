from langgraph.graph import StateGraph, END

from app.agents.state import ExtractionState
from app.agents.llm import call_llm_json
from app.config import settings

MANDATORY_FIELDS = [
    "customer_name", "product_name", "batch_lot_number",
    "complaint_type", "detailed_description",
]

EXTRACTION_SYSTEM_PROMPT = """You are a pharmaceutical QMS complaint intake assistant for an API & FDF \
(Active Pharmaceutical Ingredient & Finished Dosage Form) manufacturer. Extract structured fields from the \
complaint text below. Respond ONLY with a JSON object with these keys (use null if not present in the text):
complaint_source (email|phone|portal|letter), customer_name, product_name, product_strength_grade,
batch_lot_number, manufacturing_date (YYYY-MM-DD), expiry_date (YYYY-MM-DD), quantity_affected (number),
quantity_unit, complaint_type (quality_defect|packaging|labeling|adverse_event|counterfeit_suspicion|other),
complaint_date (YYYY-MM-DD), detailed_description (a clean 1-3 sentence rewrite of the complaint)."""

RISK_SYSTEM_PROMPT = """You are a QA risk assessment co-pilot for a pharmaceutical (API/FDF) manufacturer's \
complaint management system, following GMP principles (21 CFR 211.198, EU GMP Chapter 8, ICH Q10). Given the \
structured complaint fields, respond ONLY with a JSON object:
{
  "severity": "critical" | "major" | "minor",
  "priority": "high" | "medium" | "low",
  "suggested_action": "<one concrete next step, e.g. 'Initiate CAPA and quarantine remaining batch stock'>",
  "rationale": "<1-2 sentence GMP-grounded justification>",
  "confidence": <0.0-1.0>
}
Guidance: adverse events, sterility/contamination, potency failures, or counterfeit suspicion => critical/high.
Labeling and packaging defects without safety impact => major/medium. Cosmetic or isolated non-safety issues => minor/low."""


def extract_structured_fields(state: ExtractionState) -> ExtractionState:
    fields = call_llm_json(EXTRACTION_SYSTEM_PROMPT, state["raw_text"])
    log = state.get("progress_log", [])
    log.append("Analyzing document content and extracting key details...")
    return {"extracted_fields": fields, "progress_log": log}


def completeness_check(state: ExtractionState) -> ExtractionState:
    fields = state["extracted_fields"]
    missing = [f for f in MANDATORY_FIELDS if not fields.get(f)]
    log = state.get("progress_log", [])
    log.append(
        "Complaint appears complete." if not missing
        else f"Missing mandatory fields: {', '.join(missing)}"
    )
    return {"missing_fields": missing, "is_complete": len(missing) == 0, "progress_log": log}


def duplicate_check(state: ExtractionState) -> ExtractionState:
    # Simplified similarity check — bonus feature. Full implementation compares
    # `extracted_fields` (product + batch + description) against
    # complaint_embeddings via cosine similarity on sentence embeddings.
    # Left as a stub hook here; wired to the DB in app/routers/ingest.py.
    log = state.get("progress_log", [])
    log.append("Checking for similar prior complaints...")
    return {"duplicate_of": None, "duplicate_score": 0.0, "progress_log": log}


def classify_risk(state: ExtractionState) -> ExtractionState:
    risk = call_llm_json(RISK_SYSTEM_PROMPT, str(state["extracted_fields"]), model=settings.groq_model_strong)
    log = state.get("progress_log", [])
    log.append(f"Risk assessment complete: {risk.get('severity', '?')} severity.")
    return {"risk": risk, "progress_log": log}


def route_after_completeness(state: ExtractionState) -> str:
    return "classify_risk" if state["is_complete"] else END


def build_extraction_graph():
    graph = StateGraph(ExtractionState)
    graph.add_node("extract_structured_fields", extract_structured_fields)
    graph.add_node("completeness_check", completeness_check)
    graph.add_node("duplicate_check", duplicate_check)
    graph.add_node("classify_risk", classify_risk)

    graph.set_entry_point("extract_structured_fields")
    graph.add_edge("extract_structured_fields", "completeness_check")
    graph.add_conditional_edges(
        "completeness_check", route_after_completeness,
        {"classify_risk": "duplicate_check", END: END},
    )
    graph.add_edge("duplicate_check", "classify_risk")
    graph.add_edge("classify_risk", END)
    return graph.compile()


extraction_graph = build_extraction_graph()
