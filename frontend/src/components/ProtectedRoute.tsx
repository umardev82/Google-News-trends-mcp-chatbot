/**
 * =============================================================================
 * ProtectedRoute Component — Auth guard for protected pages
 * =============================================================================
 *
 * Wraps routes that require authentication. If the user is not logged in,
 * they are redirected to the login page. This provides client-side route
 * protection (the backend middleware provides server-side protection).
 *
 * Usage:
 *   <Route path="/chat" element={
 *     <ProtectedRoute><ChatPage /></ProtectedRoute>
 *   } />
 * =============================================================================
 */

import { Navigate } from "react-router-dom";
import { useAuthStore } from "../state/authStore";

interface ProtectedRouteProps {
  children: React.ReactNode;
}

/**
 * Route guard that redirects unauthenticated users to /login.
 *
 * Checks the auth store for a logged-in user. If no user is found,
 * redirects to the login page with a replace (no back-button loop).
 */
export function ProtectedRoute({ children }: ProtectedRouteProps) {
  const user = useAuthStore((state) => state.user);

  // If not authenticated, redirect to login
  if (!user) {
    return <Navigate to="/login" replace />;
  }

  // User is authenticated — render the protected content
  return <>{children}</>;
}
