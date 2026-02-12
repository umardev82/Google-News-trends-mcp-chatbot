/**
 * =============================================================================
 * SignupPage — New user registration page (AUTH-01)
 * =============================================================================
 *
 * Provides the signup form for new users:
 *   - Email + password + confirm password input fields
 *   - Form validation (matching passwords, min length)
 *   - Error display for registration failures
 *   - Loading state during account creation
 *   - Link to login page for existing users
 *   - Redirect to chat page on success (AUTH-01)
 *
 * Design:
 *   - Same card layout as LoginPage for consistency
 *   - Password confirmation for error prevention
 * =============================================================================
 */

import { useState, FormEvent } from "react";
import { useNavigate, Link } from "react-router-dom";
import { useAuthStore } from "../state/authStore";
import { Bot } from "lucide-react";

/**
 * Signup page component.
 *
 * Handles new user registration and redirects to /chat on success.
 * Stores credentials in Supabase via the backend API (AUTH-01).
 */
export function SignupPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [localError, setLocalError] = useState<string | null>(null);
  const { signup, isLoading, error, successMessage, clearError } = useAuthStore();
  const navigate = useNavigate();

  /**
   * Handle form submission.
   * Validates passwords match, then calls the auth store signup action.
   * If email confirmation is needed, shows a success message instead of redirecting.
   */
  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    clearError();
    setLocalError(null);

    // -- Client-side validation: passwords must match --
    if (password !== confirmPassword) {
      setLocalError("Passwords do not match");
      return;
    }

    try {
      const authenticated = await signup(email, password);
      if (authenticated) {
        // AUTH-01: Fully authenticated → redirect to chat
        navigate("/chat");
      }
      // If not authenticated, successMessage is shown below (email confirmation needed)
    } catch {
      // Error is set in the auth store and displayed below
    }
  };

  // Display either local validation error or API error
  const displayError = localError || error;

  return (
    <div className="min-h-screen bg-dark-950 flex items-center justify-center px-4">
      <div className="w-full max-w-md">
        {/* -- Logo and title -- */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-primary-600 mb-4">
            <Bot className="w-8 h-8 text-white" />
          </div>
          <h1 className="text-2xl font-bold text-white">Create Account</h1>
          <p className="text-dark-400 mt-2">
            Sign up to start chatting with your AI assistant
          </p>
        </div>

        {/* -- Signup form card -- */}
        <div className="bg-dark-900 rounded-2xl border border-dark-800 p-6">
          <form onSubmit={handleSubmit} className="space-y-4">
            {/* Success message (email confirmation needed) */}
            {successMessage && (
              <div className="bg-green-500/10 border border-green-500/20 rounded-lg px-4 py-3 text-green-400 text-sm">
                {successMessage}
                <p className="mt-2 text-green-300">
                  After confirming, <Link to="/login" className="underline font-medium">click here to log in</Link>.
                </p>
              </div>
            )}

            {/* Error message display */}
            {displayError && (
              <div className="bg-red-500/10 border border-red-500/20 rounded-lg px-4 py-3 text-red-400 text-sm">
                {displayError}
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
                placeholder="Minimum 6 characters"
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

            {/* Confirm password field */}
            <div>
              <label
                htmlFor="confirmPassword"
                className="block text-sm font-medium text-dark-300 mb-1.5"
              >
                Confirm Password
              </label>
              <input
                id="confirmPassword"
                type="password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Re-enter your password"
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
              {isLoading ? "Creating account…" : "Create Account"}
            </button>
          </form>

          {/* Link to login */}
          <p className="mt-4 text-center text-sm text-dark-400">
            Already have an account?{" "}
            <Link
              to="/login"
              className="text-primary-400 hover:text-primary-300 font-medium"
            >
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
