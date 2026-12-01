import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Built files are served by Django at /static/ (see STATICFILES_DIRS); dev server proxies the API.
export default defineConfig(({ command }) => ({
  plugins: [react()],
  base: command === "build" ? "/static/" : "/",
  server: {
    port: 5173,
    proxy: { "/api": { target: process.env.API_URL || "http://127.0.0.1:8010", changeOrigin: true } },
  },
}));
