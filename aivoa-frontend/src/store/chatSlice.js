import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import { api } from "../api/client";
import { applyFieldUpdates } from "./complaintSlice";

export const fetchChatHistory = createAsyncThunk(
  "chat/fetchHistory",
  async (complaintId) => {
    const res = await api.get(`/api/complaints/${complaintId}/chat`);
    return res;
  }
);

export const sendChatMessage = createAsyncThunk(
  "chat/send",
  async ({ complaintId, content }, { dispatch }) => {
    const res = await api.post(`/api/complaints/${complaintId}/chat`, { content });
    // response = { message: ChatMessageOut, complaint: ComplaintOut }
    dispatch(applyFieldUpdates(res.complaint));
    return res.message;
  }
);

const initialState = {
  messages: [], // { id, role, content, field_updates, created_at }
  isThinking: false,
};

const chatSlice = createSlice({
  name: "chat",
  initialState,
  reducers: {
    addUserMessage(state, action) {
      state.messages.push({
        id: `local-${Date.now()}`,
        role: "user",
        content: action.payload,
        created_at: new Date().toISOString(),
      });
    },
    addAssistantMessage(state, action) {
      state.messages.push(action.payload);
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchChatHistory.fulfilled, (state, action) => {
        state.messages = action.payload;
      })
      .addCase(sendChatMessage.pending, (state) => {
        state.isThinking = true;
      })
      .addCase(sendChatMessage.fulfilled, (state, action) => {
        state.isThinking = false;
        state.messages.push(action.payload);
      })
      .addCase(sendChatMessage.rejected, (state) => {
        state.isThinking = false;
      });
  },
});

export const { addUserMessage, addAssistantMessage } = chatSlice.actions;
export default chatSlice.reducer;
