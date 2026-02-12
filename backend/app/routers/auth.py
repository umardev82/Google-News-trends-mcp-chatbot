"""
=============================================================================
Auth Router — User authentication endpoints (AUTH-01, AUTH-02)
=============================================================================

Provides signup and login endpoints that proxy to Supabase Auth.
All auth routes are public (no JWT required) since users need to
obtain a token first.

Endpoints:
    POST /auth/signup  — Create a new account (AUTH-01)
    POST /auth/login   — Authenticate existing account (AUTH-02)

Flow:
    1. Frontend sends email + password to /auth/signup or /auth/login
    2. Backend calls Supabase Auth API
    3. Supabase creates/validates the user and returns a session
    4. Backend returns the access_token to the frontend
    5. Frontend stores token and includes it in subsequent requests

Error handling:
    - Missing fields → 422 (FastAPI/Pydantic validation, API-01)
    - Invalid credentials → 401 (AUTH-02)
    - Duplicate email → 400
    - No stack traces in responses (API-02)
=============================================================================
"""

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from app.schemas.auth import SignupRequest, LoginRequest, AuthResponse
from app.services.db.supabase_client import get_supabase_client
from app.core.config import settings
from app.utils.logger import logger

# -- Create router with /auth prefix --
router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/signup", response_model=AuthResponse)
async def signup(request: SignupRequest):
    """
    Create a new user account (AUTH-01).
    
    Registers the user in Supabase Auth and returns an access token.
    After successful signup, the frontend should redirect to the chat page.
    
    Args:
        request: SignupRequest with email and password
        
    Returns:
        AuthResponse: access_token, user_id, email
        
    Raises:
        400: Email already registered
        500: Supabase error (generic message, no stack trace)
    """
    try:
        # -- Build the redirect URL for email confirmation --
        # Uses the first CORS origin as the frontend URL (localhost:5173 in dev)
        frontend_url = settings.cors_origins_list[0] if settings.cors_origins_list else "http://localhost:5173"
        redirect_url = f"{frontend_url}/chat"

        # -- Call Supabase Auth to create the user --
        supabase = get_supabase_client()
        response = supabase.auth.sign_up({
            "email": request.email,
            "password": request.password,
            "options": {
                "email_redirect_to": redirect_url  # Redirect here after email confirm
            }
        })

        # -- Validate the response --
        if response.user is None:
            logger.warning(f"Signup failed: no user returned for {request.email}")
            raise HTTPException(
                status_code=400,
                detail="Signup failed. The email may already be registered."
            )

        # -- Check if session was created (email confirmation may be required) --
        if response.session is None:
            # Supabase has email confirmation enabled.
            # Return a proper JSON response (NOT an HTTPException) so the
            # frontend can display a "check your email" message.
            logger.info(f"Signup successful (email confirmation pending): {request.email}")
            return JSONResponse(
                status_code=200,
                content={
                    "message": "Account created! Please check your email to confirm your account, then log in.",
                    "requires_confirmation": True,
                    "email": request.email
                }
            )

        # -- Return the authentication response --
        logger.info(f"Signup successful: {request.email}")
        return AuthResponse(
            access_token=response.session.access_token,
            token_type="bearer",
            user_id=response.user.id,
            email=response.user.email
        )

    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise
    except Exception as e:
        # Log the actual error but return a generic message (API-02)
        logger.error(f"Signup error: {type(e).__name__}")
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred during signup"
        )


@router.post("/login", response_model=AuthResponse)
async def login(request: LoginRequest):
    """
    Authenticate an existing user (AUTH-02).
    
    Validates credentials against Supabase Auth and returns an access token.
    
    Args:
        request: LoginRequest with email and password
        
    Returns:
        AuthResponse: access_token, user_id, email
        
    Raises:
        401: Invalid email or password (AUTH-02)
        500: Supabase error (generic message, no stack trace)
    """
    try:
        # -- Call Supabase Auth to validate credentials --
        supabase = get_supabase_client()
        response = supabase.auth.sign_in_with_password({
            "email": request.email,
            "password": request.password
        })

        # -- Validate the response --
        if response.user is None or response.session is None:
            logger.warning(f"Login failed: invalid credentials for {request.email}")
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )

        # -- Return the authentication response --
        logger.info(f"Login successful: {request.email}")
        return AuthResponse(
            access_token=response.session.access_token,
            token_type="bearer",
            user_id=response.user.id,
            email=response.user.email
        )

    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise
    except Exception as e:
        # Log the actual error but return a generic message (API-02)
        logger.error(f"Login error: {type(e).__name__}")
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )
