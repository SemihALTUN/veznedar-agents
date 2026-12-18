import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Port 5174 so it can run next to the BankRAG UI (5173). /api/* goes to the Veznedar API on 8001.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5174,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8001",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});
