import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import { api } from "../api/client";

export const AI_LOCKED_FIELDS = [
  "ai_severity",
  "ai_priority",
  "ai_suggested_action",
  "ai_risk_rationale",
  "ai_confidence",
];

export const createDraftComplaint = createAsyncThunk(
  "complaint/createDraft",
  async () => {
    const res = await api.post("/api/complaints");
    return res;
  }
);

export const fetchComplaint = createAsyncThunk(
  "complaint/fetch",
  async (id) => {
    const res = await api.get(`/api/complaints/${id}`);
    return res;
  }
);

// Manual edits from the left-panel form — never touches AI_LOCKED_FIELDS
export const patchComplaint = createAsyncThunk(
  "complaint/patch",
  async ({ id, changes }) => {
    const res = await api.patch(`/api/complaints/${id}`, changes);
    return res;
  }
);

const initialState = {
  data: null, // full ComplaintOut shape from the backend
  status: "idle", // idle | loading | ready | error
  error: null,
};

const complaintSlice = createSlice({
  name: "complaint",
  initialState,
  reducers: {
    // Applied when SSE ingest events or chat responses bring back updated fields
    applyFieldUpdates(state, action) {
      if (!state.data) return;
      state.data = { ...state.data, ...action.payload };
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(createDraftComplaint.pending, (state) => {
        state.status = "loading";
      })
      .addCase(createDraftComplaint.fulfilled, (state, action) => {
        state.status = "ready";
        state.data = action.payload;
      })
      .addCase(fetchComplaint.fulfilled, (state, action) => {
        state.status = "ready";
        state.data = action.payload;
      })
      .addCase(patchComplaint.fulfilled, (state, action) => {
        state.data = action.payload;
      })
      .addMatcher(
        (action) => action.type.endsWith("/rejected") && action.type.startsWith("complaint/"),
        (state, action) => {
          state.status = "error";
          state.error = action.error.message;
        }
      );
  },
});

export const { applyFieldUpdates } = complaintSlice.actions;
export default complaintSlice.reducer;
