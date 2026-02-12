"""
=============================================================================
Health Check Router — Service readiness endpoint (DOCKER-03)
=============================================================================

Provides the /health endpoint used by:
    - Docker Compose healthcheck (ensures backend is ready before starting frontend)
    - Monitoring systems
    - Load balancers

Returns:
    200 OK with {"status": "healthy"} when the service is running
=============================================================================
"""

from fastapi import APIRouter

# -- Create router with metadata for OpenAPI docs --
router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check():
    """
    Health check endpoint (DOCKER-03).
    
    Returns a simple JSON response indicating the service is running.
    This endpoint is public (no authentication required) and is used
    by Docker Compose to verify the backend is ready before starting
    dependent services (e.g., frontend).
    
    Returns:
        dict: {"status": "healthy", "service": "backend"}
    """
    return {
        "status": "healthy",
        "service": "backend"
    }
