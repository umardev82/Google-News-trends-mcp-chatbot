"""
=============================================================================
Authentication Middleware — Strict Access Control (AUTH-03, AUTH-04)
=============================================================================

This middleware intercepts every incoming request and enforces authentication
on protected routes. It validates the Supabase JWT token and injects the
authenticated user's ID into the request state.

Protected routes: /chat/*
Public routes: /auth/*, /health, /docs, /openapi.json

Flow:
    1. Request arrives at the middleware
    2. Check if the route is public → allow through
    3. Extract Bearer token from Authorization header
    4. Validate JWT using Supabase JWT secret
    5. If valid → set request.state.user_id and continue
    6. If invalid → return 401 Unauthorized

Security guarantees:
    - AUTH-03: Chat API without token → 401 (Access Denied)
    - AUTH-04: Random/invalid tokens → cleanly rejected
    - No stack traces or secrets in error responses (API-02)
    - Request-scoped logging context set for all authenticated requests
=============================================================================
"""

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from app.core.security import verify_token
from app.utils.logger import logger, set_request_context


# -- Routes that do NOT require authentication --
# These paths are accessible without a valid JWT token.
PUBLIC_PATHS = [
    "/auth",         # Login and signup endpoints
    "/health",       # Health check endpoint (DOCKER-03)
    "/docs",         # Swagger UI documentation
    "/openapi.json", # OpenAPI schema
    "/redoc",        # ReDoc documentation
]


class AuthMiddleware(BaseHTTPMiddleware):
    """
    FastAPI middleware that enforces JWT authentication on protected routes.
    
    For every request:
    1. Checks if the path is public (no auth required)
    2. For protected paths, validates the Bearer JWT token
    3. Sets request.state.user_id for downstream handlers
    4. Returns 401 for missing/invalid tokens
    
    This middleware runs BEFORE any route handler, providing a security
    boundary that cannot be bypassed by individual endpoints.
    """

    async def dispatch(self, request: Request, call_next):
        """
        Process each incoming request through the authentication pipeline.

        Args:
            request: The incoming HTTP request
            call_next: The next middleware or route handler in the chain

        Returns:
            Response from the downstream handler, or 401/403 error response
        """
        path = request.url.path

        # -- Allow CORS preflight (OPTIONS) requests through without auth --
        # Browsers send OPTIONS before actual requests to check CORS policy.
        # These NEVER carry Authorization headers, so we must let them pass
        # through to the CORSMiddleware which adds the required CORS headers.
        if request.method == "OPTIONS":
            set_request_context(user_id="anonymous")
            return await call_next(request)

        # -- Allow public paths through without authentication --
        # Check if the request path starts with any public path prefix
        if any(path.startswith(public) for public in PUBLIC_PATHS):
            # Set anonymous context for logging (still useful for debugging)
            set_request_context(user_id="anonymous")
            return await call_next(request)

        # -- Extract the Authorization header --
        auth_header = request.headers.get("Authorization")

        # AUTH-03: No token provided → 401 Unauthorized
        if not auth_header:
            logger.warning(f"Missing Authorization header for {path}")
            return JSONResponse(
                status_code=401,
                content={"detail": "Authorization header required"}
            )

        # -- Validate Bearer token format --
        # Expected format: "Bearer <jwt_token>"
        if not auth_header.startswith("Bearer "):
            logger.warning(f"Invalid Authorization format for {path}")
            return JSONResponse(
                status_code=401,
                content={"detail": "Invalid authorization format. Use: Bearer <token>"}
            )

        # -- Extract and validate the JWT token --
        token = auth_header.split(" ", 1)[1]
        payload = verify_token(token)

        # AUTH-04: Invalid/expired token → 401 Unauthorized
        if payload is None:
            logger.warning(f"Invalid JWT token for {path}")
            return JSONResponse(
                status_code=401,
                content={"detail": "Invalid or expired token"}
            )

        # -- Extract user ID from the validated token --
        user_id = payload.get("sub")
        if not user_id:
            logger.warning(f"JWT token missing 'sub' claim for {path}")
            return JSONResponse(
                status_code=401,
                content={"detail": "Invalid token: missing user identity"}
            )

        # -- Inject authenticated user info into request state --
        # Downstream handlers access this via request.state.user_id
        request.state.user_id = user_id
        request.state.user_email = payload.get("email", "")

        # -- Set request-scoped logging context --
        # All subsequent log messages for this request will include user_id
        set_request_context(user_id=user_id)
        logger.info(f"Authenticated request: {request.method} {path}")

        # -- Continue to the route handler --
        return await call_next(request)
