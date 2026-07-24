# AIVOA Complaint Management System — Backend

FastAPI + LangGraph + Groq backend for the AI-powered pharmaceutical (API/FDF) customer complaint module.

## Setup

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

createdb aivoa_complaints        # or use an existing Postgres instance
cp .env.example .env             # fill in DATABASE_URL and GROQ_API_KEY

uvicorn app.main:app --reload --port 8000
```

Tables are auto-created on startup via `Base.metadata.create_all`. For production, swap in Alembic migrations.

## Architecture

```
app/
  main.py                FastAPI app, CORS, router registration
  config.py               Settings (env-driven)
  database.py              SQLAlchemy engine/session
  models/complaint.py      ORM: Complaint, ComplaintChatMessage, AgentRun, ComplaintEmbedding
  schemas.py                Pydantic request/response models
  agents/
    llm.py                 Groq client wrapper (gemma2-9b-it default, llama-3.3-70b-versatile for risk/CAPA reasoning)
    document_parser.py       PDF/DOCX/EML/TXT -> plain text (no OCR)
    state.py                  LangGraph TypedDict state definitions
    graph_extraction.py        Graph A — intake extraction pipeline
    graph_chat.py                Graph B — conversational edit pipeline
  routers/
    complaints.py            CRUD for the left-panel form
    ingest.py                 Document/text upload -> SSE-streamed extraction progress
    chat.py                    Right-panel AI Assistant chat -> conversational edits
    dashboard.py                Complaint trending stats
```

## LangGraph flows

**Graph A (extraction)** — triggered on document upload or pasted text:
`extract_structured_fields -> completeness_check -> [duplicate_check -> classify_risk | END if incomplete]`
Streamed to the frontend via Server-Sent Events so the UI's progress bar and "AI Assistant" chat bubbles
update per node, matching the reference UI's "Analyzing document content..." flow.

**Graph B (conversational edit)** — triggered on every chat message:
`interpret_intent -> [recalculate_risk if a risk-affecting field changed | END]`
Lets the user say things like *"the batch number is actually B4521"* and have the form update, or
*"why is this critical severity?"* and get a grounded answer without touching any field.

## Design decisions

- **AI-locked risk fields**: `ai_severity`, `ai_priority`, `ai_suggested_action`, `ai_risk_rationale` are only
  ever written by the LLM (via extraction or chat-triggered recalculation), never by direct form PATCH — this
  matches GMP data-integrity expectations (all AI risk decisions are traceable to a specific agent run/chat turn).
- **Field provenance (`field_source`)**: every field is tagged `ai` or `manual` so the UI can visually
  distinguish AI-populated vs human-edited data — useful for audit trails during QA review.
- **`gemma2-9b-it`** is used for extraction/intent parsing (fast, cheap, structured JSON); the risk
  classification and CAPA-adjacent reasoning nodes use `llama-3.3-70b-versatile` for stronger judgment on a
  GMP-consequential decision.
- **No vector DB for duplicate detection** — kept intentionally simple per the assessment's non-production
  scope; `complaint_embeddings.embedding_summary` stores normalized text for a lightweight similarity check,
  swappable for pgvector later.
