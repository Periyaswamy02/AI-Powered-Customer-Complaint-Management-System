import { useRef, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { ingestText, ingestDocument } from "../api/ingest";
import { ingestStarted, ingestProgress, ingestCompleted, ingestFailed } from "../store/ingestSlice";
import { fetchComplaint, applyFieldUpdates } from "../store/complaintSlice";
import { addUserMessage, sendChatMessage } from "../store/chatSlice";

export default function AiAssistantPanel() {
  const dispatch = useDispatch();
  const complaint = useSelector((s) => s.complaint.data);
  const ingest = useSelector((s) => s.ingest);
  const chat = useSelector((s) => s.chat);

  const [dragOver, setDragOver] = useState(false);
  const [showPasteBox, setShowPasteBox] = useState(false);
  const [pastedText, setPastedText] = useState("");
  const [chatInput, setChatInput] = useState("");
  const fileInputRef = useRef(null);

  const runIngest = (kind, payload) => {
    if (!complaint) return;
    const targetId = complaint.id; // pin the id this run is for, at click time
    dispatch(ingestStarted());
    const callbacks = {
      onProgress: (evt) => dispatch(ingestProgress(evt)),
      onComplete: async (evt) => {
        dispatch(ingestCompleted(evt));
        try {
          // full field values weren't in the SSE 'complete' payload — pull the fresh record
          const fresh = await dispatch(fetchComplaint(targetId)).unwrap();
          dispatch(applyFieldUpdates(fresh));
        } catch (err) {
          console.error("Failed to fetch updated complaint after extraction", err);
          dispatch(ingestFailed(`Extraction saved, but refreshing the form failed: ${err.message}`));
        }
      },
      onError: (msg) => dispatch(ingestFailed(msg)),
    };
    if (kind === "text") ingestText(targetId, payload, callbacks);
    else ingestDocument(targetId, payload, callbacks);
  };

  const handleFile = (file) => {
    if (!file) return;
    runIngest("document", file);
  };

  const handlePasteSubmit = () => {
    if (!pastedText.trim()) return;
    runIngest("text", pastedText.trim());
    setShowPasteBox(false);
    setPastedText("");
  };

  const handleChatSend = () => {
    const content = chatInput.trim();
    if (!content || !complaint) return;
    dispatch(addUserMessage(content));
    setChatInput("");
    dispatch(sendChatMessage({ complaintId: complaint.id, content }));
  };

  const isBusy = ingest.status === "extracting";

  return (
    <div className="panel">
      <div className="panel-header">
        <div>
          <h1 className="panel-title">✨ AI Complaint Intake Assistant</h1>
        </div>
        <span className="beta-tag">BETA</span>
      </div>

      <div
        className={`dropzone${dragOver ? " dragover" : ""}`}
        onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          handleFile(e.dataTransfer.files?.[0]);
        }}
        onClick={() => fileInputRef.current?.click()}
      >
        <div className="icon">☁️</div>
        <div>
          Drag &amp; drop complaint document here<br />
          or <a onClick={(e) => e.stopPropagation()}>click to browse</a>
        </div>
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.docx,.txt,.eml"
          style={{ display: "none" }}
          onChange={(e) => handleFile(e.target.files?.[0])}
        />
      </div>

      <div className="divider-or">OR</div>

      {showPasteBox ? (
        <div className="field">
          <textarea
            rows={5}
            autoFocus
            placeholder="Paste complaint text or email content here..."
            value={pastedText}
            onChange={(e) => setPastedText(e.target.value)}
          />
          <div style={{ display: "flex", gap: 8, marginTop: 8 }}>
            <button className="btn btn-primary" onClick={handlePasteSubmit} disabled={isBusy}>
              Extract Details
            </button>
            <button className="btn btn-secondary" onClick={() => setShowPasteBox(false)}>Cancel</button>
          </div>
        </div>
      ) : (
        <button className="paste-text-btn" onClick={() => setShowPasteBox(true)}>
          📄 Paste Complaint Text / Email
        </button>
      )}

      <div className="info-box">
        ⓘ Supported formats: PDF, DOCX, TXT, EML<br />
        Max file size: 10MB
      </div>

      {ingest.status !== "idle" && (
        <div className="progress-section">
          <div className="progress-label">
            <span>Extraction Progress</span>
            <span>{ingest.progress}%</span>
          </div>
          <div className="progress-track">
            <div className="progress-fill" style={{ width: `${ingest.progress}%` }} />
          </div>
          <p className="progress-message">
            {ingest.status === "error" ? `⚠ ${ingest.error}` : ingest.currentMessage}
          </p>
        </div>
      )}

      <div className="section" style={{ marginTop: 24 }}>
        <div className="section-label">AI Assistant</div>
        <div className="chat-thread">
          {chat.messages.length === 0 && (
            <div className="chat-bubble assistant">
              <span>🤖</span>
              <span>Upload a complaint document or paste text above. I will automatically extract the details and populate the form for you.</span>
            </div>
          )}
          {chat.messages.map((m) => (
            <div key={m.id} className={`chat-bubble ${m.role}`}>
              {m.role === "assistant" && <span>🤖 </span>}
              {m.content}
              {m.field_updates && Object.keys(m.field_updates).length > 0 && (
                <div className="field-updates-note">
                  Updated: {Object.keys(m.field_updates).join(", ")}
                </div>
              )}
            </div>
          ))}
          {chat.isThinking && <div className="chat-bubble assistant">🤖 Thinking...</div>}
        </div>

        <div className="chat-input-row">
          <input
            placeholder="Ask me anything about this complaint..."
            value={chatInput}
            onChange={(e) => setChatInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleChatSend()}
            disabled={!complaint}
          />
          <button className="chat-send-btn" onClick={handleChatSend} disabled={!complaint || !chatInput.trim()}>
            ➤
          </button>
        </div>
        <p className="disclaimer">AI responses may contain errors. Please verify information.</p>
      </div>
    </div>
  );
}