"""
=============================================================================
Application Configuration — Centralized settings management
=============================================================================

Uses pydantic-settings to load configuration from environment variables.
All secrets and configuration values are loaded once at startup and
validated by Pydantic. This prevents typos and missing config from
causing runtime errors later.

Usage:
    from app.core.config import settings
    print(settings.SUPABASE_URL)

Environment Variables:
    See backend/.env.example for the full list of required variables.
=============================================================================
"""

from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    Attributes:
        OPENAI_API_KEY: API key for OpenAI (LLM provider for the ReAct agent)
        OPENAI_MODEL: Model name to use (default: gpt-4o)
        TAVILY_API_KEY: API key for Tavily web search tool
        SUPABASE_URL: Supabase project URL
        SUPABASE_ANON_KEY: Supabase anonymous/public key (for client-side auth)
        SUPABASE_SERVICE_ROLE_KEY: Supabase service role key (bypasses RLS)
        SUPABASE_JWT_SECRET: Secret used to validate Supabase JWT tokens
        MCP_SERVER_URL: URL of the Google Trends MCP server (SSE endpoint)
        BACKEND_HOST: Host to bind the server to
        BACKEND_PORT: Port to run the server on
        CORS_ORIGINS: Comma-separated list of allowed CORS origins
    """

    # -- OpenAI (LLM) --
    OPENAI_API_KEY: str
    OPENAI_MODEL: str = "gpt-4o"

    # -- Tavily (Web Search) --
    TAVILY_API_KEY: str

    # -- Supabase (Auth + Database) --
    SUPABASE_URL: str
    SUPABASE_ANON_KEY: str
    SUPABASE_SERVICE_ROLE_KEY: str
    SUPABASE_JWT_SECRET: str

    # -- Google Trends MCP Server --
    MCP_SERVER_URL: str = "http://google-trends-mcp:8080/sse"

    # -- Server --
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000

    # -- CORS --
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"

    @property
    def cors_origins_list(self) -> List[str]:
        """Parse comma-separated CORS origins into a list."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]

    class Config:
        # Load from .env file if present (Docker sets env vars directly)
        env_file = ".env"
        env_file_encoding = "utf-8"
        # Allow extra fields from environment without raising errors
        extra = "ignore"


# -- Singleton settings instance, imported throughout the application --
settings = Settings()
