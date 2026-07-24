import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // NOTE: API calls now go directly to the backend (see src/config.js /
    // API_BASE) because this proxy was found to buffer streamed SSE
    // responses instead of forwarding chunks live. Left in place in case
    // it's useful for non-streaming calls in future, but currently unused.
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
});