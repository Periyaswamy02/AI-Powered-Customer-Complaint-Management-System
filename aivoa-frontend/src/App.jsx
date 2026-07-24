import { useEffect, useRef } from "react";
import { useDispatch, useSelector } from "react-redux";
import { createDraftComplaint } from "./store/complaintSlice";
import { fetchChatHistory } from "./store/chatSlice";
import ComplaintForm from "./components/ComplaintForm";
import AiAssistantPanel from "./components/AiAssistantPanel";

export default function App() {
  const dispatch = useDispatch();
  const { data: complaint, status } = useSelector((s) => s.complaint);
  // React 18 StrictMode intentionally double-invokes effects in development,
  // which was silently creating TWO draft complaints on load — Redux would
  // end up holding whichever one's response resolved last, so the form could
  // swap to a fresh empty draft mid-ingest even though the original complaint
  // extracted and saved correctly. This ref ensures the draft is only ever
  // requested once per real mount.
  const draftRequested = useRef(false);

  useEffect(() => {
    if (draftRequested.current) return;
    draftRequested.current = true;
    dispatch(createDraftComplaint());
  }, [dispatch]);

  useEffect(() => {
    if (complaint?.id) dispatch(fetchChatHistory(complaint.id));
  }, [complaint?.id, dispatch]);

  if (status === "loading" || !complaint) {
    return (
      <div style={{ padding: 40, textAlign: "center", color: "#64748b" }}>
        Setting up a new complaint record...
      </div>
    );
  }

  return (
    <div className="app-shell">
      <ComplaintForm />
      <AiAssistantPanel />
    </div>
  );
}