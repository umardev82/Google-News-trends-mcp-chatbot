"""
=============================================================================
FastAPI Application Entry Point — Main server configuration
=============================================================================

This is the root of the FastAPI application. It:
    1. Creates the FastAPI app instance with metadata
    2. Configures CORS middleware (API-03)
    3. Adds the custom authentication middleware (AUTH-03, AUTH-04)
    4. Registers all route handlers (auth, chat, health)

Startup flow:
    1. Docker Compose starts the container
    2. Uvicorn loads this module (app.main:app)
    3. Middleware stack is configured (CORS → Auth → Routes)
    4. Server starts listening on 0.0.0.0:8000
    5. Health check passes → frontend container starts

Architecture decisions:
    - SSE over WebSocket: Simpler, auto-reconnect, works through proxies
    - Middleware-based auth: Single security boundary, cannot be bypassed
    - Service-layer pattern: Routers delegate to services for business logic
=============================================================================
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.middleware.auth import AuthMiddleware
from app.routers import auth, chat, health
from app.utils.logger import logger


def create_app() -> FastAPI:
    """
    Application factory — creates and configures the FastAPI app.
    
    Returns:
        FastAPI: Fully configured application instance
    """
    # -- Create FastAPI app with metadata for OpenAPI docs --
    app = FastAPI(
        title="LangChain ReAct Chatbot API",
        description=(
            "A ReAct agent chatbot with Google Trends MCP and Tavily search tools. "
            "Features streaming responses (SSE), Supabase auth, and chat persistence."
        ),
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # =========================================================================
    # Middleware Configuration
    # =========================================================================
    # IMPORTANT: In FastAPI/Starlette, middleware added LAST is the OUTERMOST
    # (runs first). We need CORS to run first so it handles OPTIONS preflight
    # requests and adds CORS headers to all responses (including 401 errors).
    #
    # Execution order: Request → CORSMiddleware → AuthMiddleware → Routes
    # =========================================================================

    # -- Authentication Middleware (AUTH-03, AUTH-04) --
    # Added FIRST = innermost. Runs after CORS has processed the request.
    # Validates JWT tokens on protected routes (/chat/*).
    # Public routes (/auth/*, /health, /docs) and OPTIONS requests bypass this.
    app.add_middleware(AuthMiddleware)

    # -- CORS Middleware (API-03) --
    # Added SECOND = outermost. Runs first on every request.
    # Handles OPTIONS preflight requests and adds CORS headers to all responses.
    # This ensures even 401 auth errors have proper CORS headers.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,  # Allowed frontend origins
        allow_credentials=True,                     # Allow cookies/auth headers
        allow_methods=["*"],                        # Allow all HTTP methods
        allow_headers=["*"],                        # Allow all headers (inc. Authorization)
    )

    # =========================================================================
    # Route Registration
    # =========================================================================

    # -- Health check route (DOCKER-03) --
    # GET /health → {"status": "healthy"}
    app.include_router(health.router)

    # -- Authentication routes (AUTH-01, AUTH-02) --
    # POST /auth/signup, POST /auth/login
    app.include_router(auth.router)

    # -- Chat routes (STREAM-01..03, TOOL-01..04, DB-01..04) --
    # POST /chat/stream (SSE), GET /chat/conversations, etc.
    app.include_router(chat.router)

    # =========================================================================
    # Startup & Shutdown Events
    # =========================================================================

    @app.on_event("startup")
    async def startup_event():
        """
        Runs when the server starts. Logs configuration info.
        Note: API keys are NEVER logged (API-02).
        """
        logger.info("=" * 60)
        logger.info("LangChain ReAct Chatbot API starting up...")
        logger.info(f"CORS origins: {settings.cors_origins_list}")
        logger.info(f"MCP server URL: {settings.MCP_SERVER_URL}")
        logger.info(f"Supabase URL: {settings.SUPABASE_URL}")
        logger.info(f"OpenAI model: {settings.OPENAI_MODEL}")
        logger.info("=" * 60)

    @app.on_event("shutdown")
    async def shutdown_event():
        """Runs when the server shuts down. Cleanup tasks."""
        logger.info("Shutting down LangChain ReAct Chatbot API...")

    return app


# -- Create the application instance --
# Uvicorn loads this: uvicorn app.main:app
app = create_app()
