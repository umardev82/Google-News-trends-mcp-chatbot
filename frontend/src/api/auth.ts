/**
 * =============================================================================
 * Auth API — Authentication service functions
 * =============================================================================
 *
 * Provides functions for user authentication:
 *   - signup: Create a new account (AUTH-01)
 *   - login: Authenticate existing account (AUTH-02)
 *
 * These functions call the backend /auth endpoints and return
 * the authentication response (access token + user info).
 *
 * Token storage is handled by the auth store (authStore.ts),
 * not by these API functions.
 * =============================================================================
 */

import { apiClient } from "./client";
import { API_ENDPOINTS } from "../utils/constants";
import type { AuthResponse, SignupRequest, LoginRequest } from "../types";

/**
 * Signup response — can be either a full auth response (no email confirmation)
 * or a confirmation-required response (email confirmation enabled in Supabase).
 */
export interface SignupResult {
  /** True if the user was fully authenticated (no email confirmation needed) */
  authenticated: boolean;
  /** Auth data (only present if authenticated=true) */
  auth?: AuthResponse;
  /** Message to display (only present if authenticated=false, email confirmation needed) */
  message?: string;
}

/**
 * Create a new user account (AUTH-01).
 *
 * Calls POST /auth/signup with email and password.
 * Handles two possible responses:
 *   1. Direct auth (no email confirmation) → returns auth token
 *   2. Email confirmation required → returns message to display
 *
 * @param data - Email and password for the new account
 * @returns SignupResult indicating whether auth succeeded or email confirmation is needed
 * @throws Error if signup fails (email taken, validation error, etc.)
 */
export async function signup(data: SignupRequest): Promise<SignupResult> {
  const response = await fetch(
    `${import.meta.env.VITE_API_URL || "http://localhost:8000"}${API_ENDPOINTS.SIGNUP}`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    }
  );

  if (!response.ok) {
    let errorMessage = "Signup failed";
    try {
      const errorBody = await response.json();
      errorMessage = errorBody.detail || errorMessage;
    } catch {
      // Use default error
    }
    throw new Error(errorMessage);
  }

  const body = await response.json();

  // Check if email confirmation is required
  if (body.requires_confirmation) {
    return {
      authenticated: false,
      message: body.message || "Please check your email to confirm your account.",
    };
  }

  // Direct authentication (no email confirmation)
  return {
    authenticated: true,
    auth: body as AuthResponse,
  };
}

/**
 * Authenticate an existing user (AUTH-02).
 *
 * Calls POST /auth/login with email and password.
 * On success, returns the access token and user information.
 *
 * @param data - Email and password for authentication
 * @returns AuthResponse with access_token, user_id, email
 * @throws Error if login fails (invalid credentials, etc.)
 */
export async function login(data: LoginRequest): Promise<AuthResponse> {
  return apiClient.post<AuthResponse>(
    API_ENDPOINTS.LOGIN,
    data,
    false // No auth header needed for login
  );
}
