/**
 * =============================================================================
 * App Component — Root component with routing configuration
 * =============================================================================
 *
 * Sets up the React Router routes for the application:
 *   /login  → LoginPage (public)
 *   /signup → SignupPage (public)
 *   /chat   → ChatPage (protected, requires authentication)
 *   /       → Redirects to /chat (or /login if not authenticated)
 *
 * Initializes the auth store on mount to restore the session
 * from localStorage (survives page refresh — STREAM-03).
 *
 * Route protection:
 *   - ProtectedRoute component wraps /chat
 *   - Redirects to /login if no valid token exists
 *   - Backend middleware provides server-side auth as well (AUTH-03)
 * =============================================================================
 */

import { useEffect } from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { useAuthStore } from "./state/authStore";
import { LoginPage } from "./pages/LoginPage";
import { SignupPage } from "./pages/SignupPage";
import { ChatPage } from "./pages/ChatPage";
import { ProtectedRoute } from "./components/ProtectedRoute";

/**
 * Root application component.
 *
 * Initializes auth state and configures client-side routing.
 */
function App() {
  const initialize = useAuthStore((state) => state.initialize);

  /**
   * Initialize auth state from localStorage on app startup.
   * This restores the user session after a page refresh.
   */
  useEffect(() => {
    initialize();
  }, [initialize]);

  return (
    <BrowserRouter>
      <Routes>
        {/* Public routes — no authentication required */}
        <Route path="/login" element={<LoginPage />} />
        <Route path="/signup" element={<SignupPage />} />

        {/* Protected route — requires authentication */}
        <Route
          path="/chat"
          element={
            <ProtectedRoute>
              <ChatPage />
            </ProtectedRoute>
          }
        />

        {/* Default redirect to chat (ProtectedRoute handles auth check) */}
        <Route path="*" element={<Navigate to="/chat" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
