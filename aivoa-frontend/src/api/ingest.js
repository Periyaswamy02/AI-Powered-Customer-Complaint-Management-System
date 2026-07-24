/**
 * The backend ingest endpoints are POST (they need a body/query text or a file),
 * but the browser's native EventSource only supports GET. This reads the
 * text/event-stream response from a POST fetch() manually instead.
 *
 * NOTE: these hit the backend directly via API_BASE rather than the Vite dev
 * proxy — the proxy was observed buffering the streamed response instead of
 * forwarding chunks live, which made the progress bar appear stuck at 0%.
 *
 * callbacks: { onProgress({step, progress, message}), onComplete({...}), onError(message) }
 */
import { API_BASE } from "../config";

export function parseSSEFrame(rawFrame) {
  const lines = rawFrame.split(/\r?\n/);
  let eventType = "message";
  const dataLines = [];

  for (const line of lines) {
    if (!line || line.startsWith(":")) continue;
    if (line.startsWith("event:")) {
      eventType = line.slice(6).trim();
    } else if (line.startsWith("data:")) {
      dataLines.push(line.slice(5).trimStart());
    }
  }

  if (dataLines.length === 0) return null;

  const data = dataLines.join("\n");
  try {
    return { eventType, payload: JSON.parse(data) };
  } catch (err) {
    console.error("SSE: failed to parse event data", data, err);
    return null;
  }
}

function flushBufferedEvents(buffer, callbacks) {
  const parts = buffer.split(/\r?\n\r?\n/);
  const remaining = parts.pop() || "";
  const events = parts.filter(Boolean);

  for (const rawEvent of events) {
    const parsed = parseSSEFrame(rawEvent);
    if (!parsed) continue;

    if (parsed.eventType === "progress") callbacks.onProgress(parsed.payload);
    else if (parsed.eventType === "complete") callbacks.onComplete(parsed.payload);
    else if (parsed.eventType === "error") callbacks.onError(parsed.payload.message || parsed.payload);
  }

  return remaining;
}

async function streamSSE(url, options, callbacks) {
  let res;
  try {
    res = await fetch(url, options);
  } catch (err) {
    callbacks.onError(`Network error: ${err.message}`);
    return;
  }

  if (!res.ok || !res.body) {
    let detail = "";
    try { detail = await res.text(); } catch { /* ignore */ }
    callbacks.onError(`Request failed: ${res.status} ${res.statusText}${detail ? ` — ${detail}` : ""}`);
    return;
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      buffer = flushBufferedEvents(buffer, callbacks);
    }

    if (buffer.trim()) {
      const parsed = parseSSEFrame(buffer);
      if (parsed) {
        if (parsed.eventType === "progress") callbacks.onProgress(parsed.payload);
        else if (parsed.eventType === "complete") callbacks.onComplete(parsed.payload);
        else if (parsed.eventType === "error") callbacks.onError(parsed.payload.message || parsed.payload);
      }
    }
  } catch (err) {
    console.error("SSE stream reading failed", err);
    callbacks.onError(`Stream interrupted: ${err.message}`);
  }
}

export function ingestText(complaintId, text, callbacks) {
  const params = new URLSearchParams({ text });
  const url = `${API_BASE}/api/complaints/${complaintId}/ingest/text?${params.toString()}`;
  return streamSSE(
    url,
    {
      method: "POST",
      headers: {
        Accept: "text/event-stream",
      },
    },
    callbacks
  );
}

export function ingestDocument(complaintId, file, callbacks) {
  const formData = new FormData();
  formData.append("file", file);
  const url = `${API_BASE}/api/complaints/${complaintId}/ingest/document`;
  return streamSSE(url, { method: "POST", headers: { Accept: "text/event-stream" }, body: formData }, callbacks);
}