/**
 * =============================================================================
 * Vite Configuration — Build tool for the React frontend
 * =============================================================================
 *
 * Configures:
 *   - React plugin for JSX transformation
 *   - Development server with proxy to backend (avoids CORS during dev)
 *   - Build output for production (served by Nginx in Docker)
 *
 * Environment variables:
 *   VITE_API_URL is accessible in code via import.meta.env.VITE_API_URL
 * =============================================================================
 */

import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    // Development server port
    port: 5173,
    // Proxy API requests to the backend during development
    // This avoids CORS issues when running frontend and backend separately
    proxy: {
      "/auth": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
      "/chat": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
      "/health": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
  build: {
    // Output directory for production build (served by Nginx)
    outDir: "dist",
    sourcemap: false,
  },
});
