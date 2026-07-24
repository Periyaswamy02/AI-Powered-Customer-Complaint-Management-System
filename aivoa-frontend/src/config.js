// Hitting the backend directly (not through Vite's dev proxy) — the proxy was
// found to buffer the streamed SSE response instead of forwarding chunks as
// they arrive, which made the extraction progress bar appear stuck at 0%.
// Direct calls work because the backend already has CORS enabled for this origin.
export const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";