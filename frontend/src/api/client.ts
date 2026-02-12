/**
 * =============================================================================
 * API Client — Centralized HTTP client for backend communication
 * =============================================================================
 *
 * Provides a configured fetch wrapper that:
 *   1. Automatically adds the Authorization header with JWT token
 *   2. Sets Content-Type to application/json
 *   3. Handles common HTTP errors consistently
 *   4. Points to the correct API base URL
 *
 * All API modules (auth.ts, chat.ts) use this client for HTTP requests.
 * The SSE streaming client (sse.ts) handles its own fetch for streaming.
 *
 * Usage:
 *   import { apiClient } from "./client";
 *   const data = await apiClient.get("/health");
 *   const result = await apiClient.post("/auth/login", { email, password });
 * =============================================================================
 */

import { API_BASE_URL, AUTH_TOKEN_KEY } from "../utils/constants";

/**
 * Get the stored JWT token from localStorage.
 * Returns null if no token is stored (user not authenticated).
 */
function getToken(): string | null {
  return localStorage.getItem(AUTH_TOKEN_KEY);
}

/**
 * Build headers for API requests.
 * Includes Authorization header if a token is available.
 *
 * @param includeAuth - Whether to include the Authorization header
 * @returns Headers object for fetch requests
 */
function buildHeaders(includeAuth = true): HeadersInit {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };

  if (includeAuth) {
    const token = getToken();
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }
  }

  return headers;
}

/**
 * Handle HTTP response errors consistently.
 * Extracts error messages from the response body when possible.
 *
 * @param response - The fetch Response object
 * @throws Error with the server's error message or a generic message
 */
async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let errorMessage = `HTTP ${response.status}`;
    try {
      const errorBody = await response.json();
      errorMessage = errorBody.detail || errorMessage;
    } catch {
      // Use default error message if body parsing fails
    }
    throw new Error(errorMessage);
  }
  return response.json();
}

/**
 * Centralized API client with GET, POST, and DELETE methods.
 * Automatically handles auth headers and error responses.
 */
export const apiClient = {
  /**
   * Send a GET request to the backend API.
   *
   * @param path - API endpoint path (e.g., "/health")
   * @param includeAuth - Whether to include auth header (default: true)
   * @returns Parsed JSON response
   */
  async get<T>(path: string, includeAuth = true): Promise<T> {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      method: "GET",
      headers: buildHeaders(includeAuth),
    });
    return handleResponse<T>(response);
  },

  /**
   * Send a POST request to the backend API.
   *
   * @param path - API endpoint path (e.g., "/auth/login")
   * @param body - Request body (will be JSON-serialized)
   * @param includeAuth - Whether to include auth header (default: true)
   * @returns Parsed JSON response
   */
  async post<T>(
    path: string,
    body: unknown,
    includeAuth = true
  ): Promise<T> {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      method: "POST",
      headers: buildHeaders(includeAuth),
      body: JSON.stringify(body),
    });
    return handleResponse<T>(response);
  },

  /**
   * Send a DELETE request to the backend API.
   *
   * @param path - API endpoint path (e.g., "/chat/conversations/abc-123")
   * @param includeAuth - Whether to include auth header (default: true)
   * @returns Parsed JSON response
   */
  async delete<T>(path: string, includeAuth = true): Promise<T> {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      method: "DELETE",
      headers: buildHeaders(includeAuth),
    });
    return handleResponse<T>(response);
  },
};
