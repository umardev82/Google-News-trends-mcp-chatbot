/// <reference types="vite/client" />

/**
 * Type declarations for Vite environment variables.
 * All VITE_* variables from .env are accessible via import.meta.env
 */
interface ImportMetaEnv {
  /** Backend API URL (e.g., http://localhost:8000) */
  readonly VITE_API_URL: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
