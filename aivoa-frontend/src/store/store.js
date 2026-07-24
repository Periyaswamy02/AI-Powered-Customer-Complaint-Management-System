import { configureStore } from "@reduxjs/toolkit";
import complaintReducer from "./complaintSlice";
import ingestReducer from "./ingestSlice";
import chatReducer from "./chatSlice";

export const store = configureStore({
  reducer: {
    complaint: complaintReducer,
    ingest: ingestReducer,
    chat: chatReducer,
  },
});
