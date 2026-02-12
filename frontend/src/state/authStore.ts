/**
 * =============================================================================
 * Auth Store — Zustand state management for authentication
 * =============================================================================
 *
 * Manages the authentication state across the application:
 *   - User login/signup (AUTH-01, AUTH-02)
 *   - Token persistence in localStorage (survives page refresh)
 *   - Logout and state cleanup
 *   - Loading and error states for UI feedback
 *
 * Why Zustand:
 *   - Minimal boilerplate compared to Redux
 *   - No provider wrapper needed
 *   - TypeScript-friendly
 *   - Easy to use with React hooks
 *
 * Usage:
 *   const { user, login, signup, logout, isLoading } = useAuthStore();
 * =============================================================================
 */

import { create } from "zustand";
import { login as apiLogin, signup as apiSignup } from "../api/auth";
import { AUTH_TOKEN_KEY, AUTH_USER_KEY } from "../utils/constants";
import type { User } from "../types";

/**
 * Auth store state and actions interface.
 */
interface AuthState {
  /** Currently authenticated user (null if not logged in) */
  user: User | null;
  /** Whether an auth operation is in progress */
  isLoading: boolean;
  /** Error message from the last failed auth operation */
  error: string | null;
  /** Success message (e.g., "check your email") */
  successMessage: string | null;

  /**
   * Sign up a new user (AUTH-01).
   * Creates the account, stores the token, and updates state.
   * Returns true if fully authenticated, false if email confirmation needed.
   *
   * @param email - User's email address
   * @param password - User's password (min 6 chars)
   */
  signup: (email: string, password: string) => Promise<boolean>;

  /**
   * Log in an existing user (AUTH-02).
   * Validates credentials, stores the token, and updates state.
   *
   * @param email - Registered email address
   * @param password - Account password
   */
  login: (email: string, password: string) => Promise<void>;

  /**
   * Log out the current user.
   * Clears the token from localStorage and resets state.
   */
  logout: () => void;

  /**
   * Initialize auth state from localStorage.
   * Called on app startup to restore the session if a token exists.
   */
  initialize: () => void;

  /** Clear any error message */
  clearError: () => void;
}

/**
 * Zustand store for authentication state.
 *
 * Persists the JWT token and user info in localStorage so the
 * session survives page refreshes.
 */
export const useAuthStore = create<AuthState>((set) => ({
  // -- Initial state --
  user: null,
  isLoading: false,
  error: null,
  successMessage: null,

  // -- Signup action (AUTH-01) --
  // Returns true if fully authenticated, false if email confirmation needed
  signup: async (email: string, password: string): Promise<boolean> => {
    set({ isLoading: true, error: null, successMessage: null });
    try {
      // Call the backend signup endpoint
      const result = await apiSignup({ email, password });

      // Check if email confirmation is required
      if (!result.authenticated) {
        // Email confirmation needed — show message, don't log in
        set({
          isLoading: false,
          successMessage: result.message || "Please check your email to confirm your account, then log in.",
        });
        return false; // Not authenticated yet
      }

      // Fully authenticated — store token and user info
      const auth = result.auth!;
      const user: User = {
        id: auth.user_id,
        email: auth.email,
        access_token: auth.access_token,
      };

      // Persist token and user info in localStorage
      localStorage.setItem(AUTH_TOKEN_KEY, auth.access_token);
      localStorage.setItem(AUTH_USER_KEY, JSON.stringify(user));

      // Update store state
      set({ user, isLoading: false, error: null });
      return true; // Fully authenticated
    } catch (error) {
      // Set error for UI display (no stack traces — API-02)
      const message =
        error instanceof Error ? error.message : "Signup failed";
      set({ isLoading: false, error: message });
      throw error;
    }
  },

  // -- Login action (AUTH-02) --
  login: async (email: string, password: string) => {
    set({ isLoading: true, error: null });
    try {
      // Call the backend login endpoint
      const response = await apiLogin({ email, password });

      // Create the user object from the response
      const user: User = {
        id: response.user_id,
        email: response.email,
        access_token: response.access_token,
      };

      // Persist token and user info in localStorage
      localStorage.setItem(AUTH_TOKEN_KEY, response.access_token);
      localStorage.setItem(AUTH_USER_KEY, JSON.stringify(user));

      // Update store state
      set({ user, isLoading: false, error: null });
    } catch (error) {
      // Set error for UI display
      const message =
        error instanceof Error ? error.message : "Login failed";
      set({ isLoading: false, error: message });
      throw error;
    }
  },

  // -- Logout action --
  logout: () => {
    // Clear stored credentials
    localStorage.removeItem(AUTH_TOKEN_KEY);
    localStorage.removeItem(AUTH_USER_KEY);
    // Reset store state
    set({ user: null, error: null });
  },

  // -- Initialize from localStorage (called on app startup) --
  initialize: () => {
    try {
      const token = localStorage.getItem(AUTH_TOKEN_KEY);
      const userStr = localStorage.getItem(AUTH_USER_KEY);

      if (token && userStr) {
        const user = JSON.parse(userStr) as User;
        // Ensure the stored user has a valid token
        user.access_token = token;
        set({ user });
      }
    } catch {
      // If localStorage data is corrupted, clear it
      localStorage.removeItem(AUTH_TOKEN_KEY);
      localStorage.removeItem(AUTH_USER_KEY);
    }
  },

  // -- Clear error message --
  clearError: () => set({ error: null }),
}));
