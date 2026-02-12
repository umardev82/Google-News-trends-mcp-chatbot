"""
=============================================================================
Supabase Client — Database and auth client initialization
=============================================================================

Provides a configured Supabase client for the application.
Two client types are available:

    1. Service client (service role key): Bypasses RLS for admin operations.
       Used by the backend for saving messages, managing conversations.
       
    2. Auth client (anon key): Respects RLS policies.
       Used for user authentication (signup/login).

Security note:
    - The service role key has FULL database access (bypasses RLS).
    - It must NEVER be exposed to the client or logged (API-02).
    - Application code still filters by user_id for defense in depth.
    - RLS policies provide a second layer of protection at the DB level.

Usage:
    from app.services.db.supabase_client import get_supabase_client, get_service_client
    
    # For auth operations (respects RLS)
    client = get_supabase_client()
    
    # For database operations (bypasses RLS, backend only)
    service_client = get_service_client()
=============================================================================
"""

from supabase import create_client, Client
from app.core.config import settings
from app.utils.logger import logger

# -- Module-level client instances (singleton pattern) --
_supabase_client: Client | None = None
_service_client: Client | None = None


def get_supabase_client() -> Client:
    """
    Get the Supabase client configured with the anonymous key.
    
    This client respects Row Level Security (RLS) policies.
    Used primarily for authentication operations (sign_up, sign_in).
    
    Returns:
        Client: Configured Supabase client instance
    """
    global _supabase_client
    if _supabase_client is None:
        logger.info("Initializing Supabase client (anon key)")
        _supabase_client = create_client(
            settings.SUPABASE_URL,
            settings.SUPABASE_ANON_KEY
        )
    return _supabase_client


def get_service_client() -> Client:
    """
    Get the Supabase client configured with the service role key.
    
    WARNING: This client BYPASSES RLS policies and has full database access.
    Only use in the backend for server-side operations where the user_id
    is explicitly checked in application code.
    
    Returns:
        Client: Configured Supabase service client instance
    """
    global _service_client
    if _service_client is None:
        logger.info("Initializing Supabase service client")
        _service_client = create_client(
            settings.SUPABASE_URL,
            settings.SUPABASE_SERVICE_ROLE_KEY
        )
    return _service_client
