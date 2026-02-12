/**
 * =============================================================================
 * LoginPage — User authentication page (AUTH-02)
 * =============================================================================
 *
 * Provides the login form for existing users:
 *   - Email + password input fields
 *   - Form validation (required fields)
 *   - Error display for invalid credentials
 *   - Loading state during authentication
 *   - Link to signup page for new users
 *   - Redirect to chat page on success
 *
 * Design:
 *   - Centered card layout with dark theme
 *   - Clean, modern form with accessible labels
 *   - Responsive for mobile and desktop
 * =============================================================================
 */

import { useState, FormEvent } from "react";
import { useNavigate, Link } from "react-router-dom";
import { useAuthStore } from "../state/authStore";
import { Bot } from "lucide-react";

/**
 * Login page component.
 *
 * Handles email/password authentication and redirects to /chat on success.
 * Shows error messages for invalid credentials (AUTH-02).
 */
export function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const { login, isLoading, error, clearError } = useAuthStore();
  const navigate = useNavigate();

  /**
   * Handle form submission.
   * Calls the auth store login action and redirects on success.
   */
  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    clearError();

    try {
      await login(email, password);
      // AUTH-02: Valid credentials → redirect to chat
      navigate("/chat");
    } catch {
      // Error is set in the auth store and displayed below
    }
  };

  return (
    <div className="min-h-screen bg-dark-950 flex items-center justify-center px-4">
      <div className="w-full max-w-md">
        {/* -- Logo and title -- */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-primary-600 mb-4">
            <Bot className="w-8 h-8 text-white" />
          </div>
          <h1 className="text-2xl font-bold text-white">Welcome Back</h1>
          <p className="text-dark-400 mt-2">
            Sign in to continue to your AI assistant
          </p>
        </div>

        {/* -- Login form card -- */}
        <div className="bg-dark-900 rounded-2xl border border-dark-800 p-6">
          <form onSubmit={handleSubmit} className="space-y-4">
            {/* Error message display */}
            {error && (
              <div className="bg-red-500/10 border border-red-500/20 rounded-lg px-4 py-3 text-red-400 text-sm">
                {error}
              </div>
            )}

            {/* Email field */}
            <div>
              <label
                htmlFor="email"
                className="block text-sm font-medium text-dark-300 mb-1.5"
              >
                Email
              </label>
              <input
                id="email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                required
                className="
                  w-full px-4 py-2.5 rounded-lg text-sm
                  bg-dark-800 text-white placeholder-dark-500
                  border border-dark-700 focus:border-primary-500 focus:outline-none
                  transition-colors
                "
              />
            </div>

            {/* Password field */}
            <div>
              <label
                htmlFor="password"
                className="block text-sm font-medium text-dark-300 mb-1.5"
              >
                Password
              </label>
              <input
                id="password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
                required
                minLength={6}
                className="
                  w-full px-4 py-2.5 rounded-lg text-sm
                  bg-dark-800 text-white placeholder-dark-500
                  border border-dark-700 focus:border-primary-500 focus:outline-none
                  transition-colors
                "
              />
            </div>

            {/* Submit button */}
            <button
              type="submit"
              disabled={isLoading}
              className="
                w-full py-2.5 rounded-lg text-sm font-medium
                bg-primary-600 hover:bg-primary-500 disabled:bg-primary-800
                text-white disabled:text-dark-400
                transition-colors disabled:cursor-not-allowed
              "
            >
              {isLoading ? "Signing in…" : "Sign In"}
            </button>
          </form>

          {/* Link to signup */}
          <p className="mt-4 text-center text-sm text-dark-400">
            Don&apos;t have an account?{" "}
            <Link
              to="/signup"
              className="text-primary-400 hover:text-primary-300 font-medium"
            >
              Sign up
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
