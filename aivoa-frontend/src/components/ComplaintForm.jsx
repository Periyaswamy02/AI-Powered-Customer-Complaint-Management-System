import { useDispatch, useSelector } from "react-redux";
import { patchComplaint, AI_LOCKED_FIELDS } from "../store/complaintSlice";

const STATUS_BADGE = {
  pending_triage: { label: "Pending Triage", cls: "badge-pending" },
  under_investigation: { label: "Under Investigation", cls: "badge-investigation" },
  capa_open: { label: "CAPA Open", cls: "badge-investigation" },
  closed: { label: "Closed", cls: "badge-minor" },
};

const SEVERITY_BADGE = {
  critical: "badge-critical",
  major: "badge-major",
  minor: "badge-minor",
};

function Field({ id, label, complaint, source, type = "text", options, full, onCommit }) {
  const value = complaint?.[id] ?? "";
  const isAiSource = source?.[id] === "ai";
  const placeholder = "Awaiting AI extraction...";

  const commonProps = {
    id,
    "data-source": isAiSource ? "ai" : undefined,
    value,
    placeholder,
    disabled: true,
    readOnly: true,
  };

  return (
    <div className={`field${full ? " full" : ""}`}>
      <label htmlFor={id}>{label}</label>
      {type === "textarea" ? (
        <textarea rows={3} {...commonProps} />
      ) : type === "select" ? (
        <select {...commonProps}>
          <option value="">{placeholder}</option>
          {options.map((o) => (
            <option key={o} value={o}>{o}</option>
          ))}
        </select>
      ) : (
        <input type={type} {...commonProps} />
      )}
    </div>
  );
}

export default function ComplaintForm() {
  const dispatch = useDispatch();
  const complaint = useSelector((s) => s.complaint.data);

  if (!complaint) return null;

  const source = complaint.field_source || {};
  const statusBadge = STATUS_BADGE[complaint.status] || STATUS_BADGE.pending_triage;

  const commit = (field, value) => {
    if (AI_LOCKED_FIELDS.includes(field)) return; // safety net — these never come from this form
    if (value === (complaint[field] ?? "")) return; // no-op if unchanged
    dispatch(patchComplaint({ id: complaint.id, changes: { [field]: value || null } }));
  };

  return (
    <div className="panel">
      <div className="panel-header">
        <div>
          <h1 className="panel-title">Log Customer Complaint</h1>
          <p className="panel-subtitle">API &amp; FDF Quality Assurance Module</p>
        </div>
        <span className={`badge ${statusBadge.cls}`}>{statusBadge.label}</span>
      </div>

      <div className="section">
        <div className="section-label">1. Origin &amp; Customer Details</div>
        <div className="field-grid">
          <Field id="complaint_source" label="Complaint Source" complaint={complaint} source={source}
            type="select" options={["email", "phone", "portal", "letter"]} onCommit={commit} />
          <Field id="customer_name" label="Customer Name" complaint={complaint} source={source} onCommit={commit} />
        </div>
      </div>

      <div className="section">
        <div className="section-label">2. Product &amp; Batch Identification</div>
        <div className="field-grid">
          <Field id="product_name" label="Product Name" complaint={complaint} source={source} onCommit={commit} />
          <Field id="product_strength_grade" label="Product Strength/Grade" complaint={complaint} source={source} onCommit={commit} />
          <Field id="batch_lot_number" label="Batch/Lot Number" complaint={complaint} source={source} onCommit={commit} />
          <Field id="manufacturing_date" label="Manufacturing Date" complaint={complaint} source={source} type="date" onCommit={commit} />
          <Field id="expiry_date" label="Expiry Date" complaint={complaint} source={source} type="date" onCommit={commit} />
          <Field id="quantity_affected" label="Quantity Affected" complaint={complaint} source={source} type="number" onCommit={commit} />
        </div>
      </div>

      <div className="section">
        <div className="section-label">3. Complaint Details</div>
        <div className="field-grid">
          <Field id="complaint_type" label="Complaint Type" complaint={complaint} source={source}
            type="select"
            options={["quality_defect", "packaging", "labeling", "adverse_event", "counterfeit_suspicion", "other"]}
            onCommit={commit} />
          <Field id="complaint_date" label="Complaint Date" complaint={complaint} source={source} type="date" onCommit={commit} />
          <Field id="detailed_description" label="Detailed Complaint Description" complaint={complaint} source={source}
            type="textarea" full onCommit={commit} />
        </div>
      </div>

      <div className="section">
        <div className="section-label">4. AI Co-Pilot Risk Assessment</div>
        {complaint.ai_severity ? (
          <div className="risk-panel">
            <div className="risk-panel-header">⚡ AI Risk Assessment</div>
            <div className="risk-row">
              <span className="risk-row-label">Severity</span>
              <span className={`badge ${SEVERITY_BADGE[complaint.ai_severity] || ""}`}>{complaint.ai_severity}</span>
            </div>
            <div className="risk-row">
              <span className="risk-row-label">Priority</span>
              <span className="risk-row-value">{complaint.ai_priority}</span>
            </div>
            <div className="risk-row">
              <span className="risk-row-label">Suggested Next Action</span>
              <span className="risk-row-value" style={{ textAlign: "right", maxWidth: "60%" }}>
                {complaint.ai_suggested_action}
              </span>
            </div>
            <div className="risk-rationale">{complaint.ai_risk_rationale}</div>
          </div>
        ) : (
          <div className="field-grid">
            <div className="field locked">
              <label>Initial Severity</label>
              <input disabled placeholder="Awaiting AI extraction..." />
            </div>
            <div className="field locked">
              <label>Priority</label>
              <input disabled placeholder="Awaiting AI extraction..." />
            </div>
          </div>
        )}
        <p className="field-hint" style={{ marginTop: 8 }}>
          Risk fields are computed by the AI Co-Pilot and update automatically when complaint details change via the assistant.
        </p>
      </div>

      <div className="form-actions">
        <button className="btn btn-secondary" onClick={() => window.location.reload()}>↺ Reset Form</button>
        <button className="btn btn-primary" disabled={complaint.status === "pending_triage" && !complaint.customer_name}>
          💾 Save Complaint
        </button>
      </div>
    </div>
  );
}
