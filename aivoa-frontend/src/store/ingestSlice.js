import { createSlice } from "@reduxjs/toolkit";

const initialState = {
  status: "idle", // idle | uploading | extracting | done | error
  progress: 0,
  currentMessage: "",
  missingFields: [],
  error: null,
};

const ingestSlice = createSlice({
  name: "ingest",
  initialState,
  reducers: {
    ingestStarted(state) {
      state.status = "extracting";
      state.progress = 0;
      state.currentMessage = "Analyzing document content and extracting key details...";
      state.error = null;
    },
    ingestProgress(state, action) {
      state.progress = action.payload.progress;
      state.currentMessage = action.payload.message;
    },
    ingestCompleted(state, action) {
      state.status = "done";
      state.progress = 100;
      state.missingFields = action.payload.missing_fields || [];
      state.currentMessage =
        state.missingFields.length > 0
          ? `Extraction complete — missing: ${state.missingFields.join(", ")}`
          : "Extraction complete.";
    },
    ingestFailed(state, action) {
      state.status = "error";
      state.error = action.payload;
    },
    ingestReset() {
      return initialState;
    },
  },
});

export const { ingestStarted, ingestProgress, ingestCompleted, ingestFailed, ingestReset } =
  ingestSlice.actions;
export default ingestSlice.reducer;
