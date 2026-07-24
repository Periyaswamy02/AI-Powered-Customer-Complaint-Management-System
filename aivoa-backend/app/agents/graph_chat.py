from langgraph.graph import StateGraph, END

from app.agents.state import ChatEditState
from app.agents.llm import call_llm_json
from app.agents.graph_extraction import RISK_SYSTEM_PROMPT, MANDATORY_FIELDS
from app.agents.llm import call_llm_json as call_llm_json_risk  # same fn, readability alias
from app.config import settings

INTENT_SYSTEM_PROMPT = """You are the AI Complaint Intake Assistant in a pharmaceutical QMS. Given the current \
complaint record and a user's chat message, decide what the user wants and respond ONLY with JSON:
{
  "intent": "field_edit" | "question",
  "field_updates": { "<field_name>": "<new_value>", ... },   // only for field_edit, only fields that changed
  "reply": "<short natural-language confirmation or answer, 1-3 sentences>"
}
Valid field names and constraints:
- complaint_source: one of email | phone | portal | letter
- customer_name, product_name, product_strength_grade, batch_lot_number, quantity_unit, detailed_description: free text
- manufacturing_date, expiry_date, complaint_date: STRICT format YYYY-MM-DD only
- quantity_affected: a plain number
- complaint_type: one of quality_defect | packaging | labeling | adverse_event | counterfeit_suspicion | other
Use ONLY these exact enum values for complaint_source and complaint_type — never a paraphrase or free-text
description (e.g. "labeling", not "labeling issue" or "label smudge"). If information for a field isn't
present or implied anywhere in the record or message, omit that key entirely rather than guessing.
Note: severity/priority/suggested_action/rationale are AI-computed and NOT directly editable by the user —
if asked to change those, explain they will be recalculated automatically after relevant fields (e.g.
description, complaint_type) are edited."""

RISK_AFFECTING_FIELDS = {"detailed_description", "complaint_type", "quantity_affected", "product_name"}


def interpret_intent(state: ChatEditState) -> ChatEditState:
    prompt = f"Current complaint record:\n{state['complaint_snapshot']}\n\nUser message:\n{state['user_message']}"
    result = call_llm_json(INTENT_SYSTEM_PROMPT, prompt)
    return {
        "intent": result.get("intent", "question"),
        "field_updates": result.get("field_updates", {}),
        "assistant_reply": result.get("reply", ""),
    }


def route_by_intent(state: ChatEditState) -> str:
    if state["intent"] == "field_edit" and state["field_updates"]:
        affected = set(state["field_updates"].keys()) & RISK_AFFECTING_FIELDS
        return "recalculate_risk" if affected else END
    return END


def recalculate_risk(state: ChatEditState) -> ChatEditState:
    merged = {**state["complaint_snapshot"], **state["field_updates"]}
    risk = call_llm_json_risk(RISK_SYSTEM_PROMPT, str(merged), model=settings.groq_model_strong)
    updates = dict(state["field_updates"])
    updates["ai_severity"] = risk.get("severity")
    updates["ai_priority"] = risk.get("priority")
    updates["ai_suggested_action"] = risk.get("suggested_action")
    updates["ai_risk_rationale"] = risk.get("rationale")
    updates["ai_confidence"] = risk.get("confidence")
    reply = state["assistant_reply"] + f" Risk re-assessed as {risk.get('severity')} severity."
    return {"field_updates": updates, "assistant_reply": reply, "risk_affected": True}


def build_chat_graph():
    graph = StateGraph(ChatEditState)
    graph.add_node("interpret_intent", interpret_intent)
    graph.add_node("recalculate_risk", recalculate_risk)

    graph.set_entry_point("interpret_intent")
    graph.add_conditional_edges(
        "interpret_intent", route_by_intent,
        {"recalculate_risk": "recalculate_risk", END: END},
    )
    graph.add_edge("recalculate_risk", END)
    return graph.compile()


chat_graph = build_chat_graph()
