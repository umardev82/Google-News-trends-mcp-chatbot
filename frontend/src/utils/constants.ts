/**
 * =============================================================================
 * Application Constants — Centralized configuration values
 * =============================================================================
 *
 * All magic strings and configuration values are defined here to:
 *   1. Avoid duplication across components
 *   2. Make configuration changes easy
 *   3. Provide documentation for each value
 * =============================================================================
 */

/**
 * Backend API base URL.
 * Loaded from VITE_API_URL environment variable.
 * Falls back to localhost:8000 for development.
 */
export const API_BASE_URL =
  import.meta.env.VITE_API_URL || "http://localhost:8000";

/**
 * LocalStorage key for storing the auth token.
 * Used by the auth store to persist authentication across page reloads.
 */
export const AUTH_TOKEN_KEY = "auth_token";

/**
 * LocalStorage key for storing user information.
 * Stores JSON with user_id and email.
 */
export const AUTH_USER_KEY = "auth_user";

/**
 * API endpoint paths (relative to API_BASE_URL).
 * Centralized to prevent typos and make endpoint changes easy.
 */
export const API_ENDPOINTS = {
  // Auth endpoints (public, no token required)
  SIGNUP: "/auth/signup",
  LOGIN: "/auth/login",

  // Chat endpoints (protected, token required)
  CHAT_STREAM: "/chat/stream",
  CONVERSATIONS: "/chat/conversations",
  CONVERSATION_HISTORY: (id: string) => `/chat/conversations/${id}`,

  // Health check (public)
  HEALTH: "/health",
} as const;

/**
 * Tool name to user-friendly display message mapping.
 * Used by the ToolIndicator component to show activity messages (STREAM-02).
 */
export const TOOL_DISPLAY_NAMES: Record<string, string> = {
  tavily_search_results: "Searching the web",
  tavily_search_results_json: "Searching the web",
  tavily_search: "Searching the web",
  google_trends: "Fetching Google Trends",
  get_trending_topics: "Fetching trending topics",
  get_interest_over_time: "Analyzing search interest",
  get_related_queries: "Finding related searches",
  get_interest_by_region: "Analyzing regional interest",
};
