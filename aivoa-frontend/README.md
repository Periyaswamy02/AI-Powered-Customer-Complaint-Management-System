# AIVOA Complaint Management System — Frontend

React + Redux Toolkit frontend matching the reference two-pane UI: complaint log form on the left,
AI Complaint Intake Assistant on the right.

## Setup

```bash
npm install
npm run dev
```

Runs on **http://localhost:5173**. The Vite dev server proxies `/api/*` to the backend at
`http://localhost:8000` (see `vite.config.js`) — make sure the backend is running first.

## Architecture

```
src/
  main.jsx                  Entry point, wraps <App /> in the Redux <Provider>
  App.jsx                     Creates a draft complaint on load, renders both panels
  store/
    store.js                   configureStore with three slices
    complaintSlice.js           The complaint record (left panel form state)
    ingestSlice.js                Extraction progress state (drives the progress bar)
    chatSlice.js                   AI Assistant chat thread
  api/
    client.js                    Thin fetch wrapper for standard JSON endpoints
    ingest.js                     Manual SSE parser for the ingest endpoints (see below)
  components/
    ComplaintForm.jsx             Left panel — sections 1-4 + AI Co-Pilot Risk panel
    AiAssistantPanel.jsx            Right panel — upload/paste, progress, chat
  styles/global.css                 Inter font, blue accent, clinical QA look
```

## Key design decisions

- **SSE via manual fetch parsing, not `EventSource`**: the backend's ingest endpoints are POST
  (they carry a file or pasted text), but the browser's native `EventSource` API only supports GET.
  `src/api/ingest.js` reads the streamed response body directly and parses `event:`/`data:` frames itself.
- **AI-locked risk fields**: severity/priority/suggested action are rendered read-only and are never
  submitted via the form's `PATCH` calls — they only ever change via the extraction pipeline or a chat
  edit that triggers server-side recalculation, matching the backend's `ComplaintPatch` schema which
  excludes them entirely.
- **Field provenance highlighting**: any field populated by AI extraction gets a light blue background
  (`data-source="ai"`) so a QA reviewer can see at a glance what came from the AI vs. was typed manually.
- **Chat drives both conversation and data**: `sendChatMessage` dispatches `applyFieldUpdates` with the
  full updated complaint returned by the backend, so a message like "the batch number is actually B4521"
  updates the form fields live, not just the chat transcript.
- **On-blur commit, not on-every-keystroke**: manual form edits are sent to the backend when a field loses
  focus, avoiding a PATCH request per keystroke.

## Known simplifications (documented for the assessment)

- No auth/session — a new draft complaint is created every time the app loads. A real deployment would
  route through a complaint list/dashboard first.
- No client-side field validation beyond browser defaults — the assistant is expected to guide the user
  to complete missing mandatory fields via chat.
