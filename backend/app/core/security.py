"""
=============================================================================
Security Utilities — JWT Token Validation (ES256 + HS256 support)
=============================================================================

Provides helpers for validating Supabase JWT tokens. The middleware and
route handlers use these functions to authenticate incoming requests.

How JWT validation works:
    1. Client sends access_token in the Authorization header (Bearer scheme)
    2. Backend determines the signing algorithm from the token header
    3. For ES256 (newer Supabase): Fetches public key from JWKS endpoint
    4. For HS256 (older Supabase): Uses the JWT secret directly
    5. If the token is valid and not expired, the user_id (sub claim) is extracted
    6. If the token is invalid or expired, the request is rejected with 401

Note on Supabase JWT algorithms:
    - Newer Supabase projects use ES256 (ECDSA with P-256 curve)
    - Older Supabase projects use HS256 (HMAC with SHA-256)
    - This module supports BOTH automatically by checking the token header

Security considerations:
    - JWKS public keys are cached to avoid hitting Supabase on every request
    - Expired tokens are automatically rejected
    - No API keys or secrets are ever logged (API-02 requirement)
=============================================================================
"""

import jwt
from jwt import PyJWKClient
from app.core.config import settings
from app.utils.logger import logger

# -- JWKS Client for ES256 tokens (newer Supabase projects) --
# Fetches public keys from Supabase's well-known JWKS endpoint.
# Keys are cached internally by PyJWKClient.
_jwks_client: PyJWKClient | None = None


def _get_jwks_client() -> PyJWKClient:
    """
    Get or create the JWKS client for fetching Supabase public keys.
    
    The JWKS endpoint is at: {SUPABASE_URL}/auth/v1/.well-known/jwks.json
    PyJWKClient caches the keys, so this doesn't make a network call
    on every token verification.
    
    Returns:
        PyJWKClient: Configured JWKS client
    """
    global _jwks_client
    if _jwks_client is None:
        jwks_url = f"{settings.SUPABASE_URL}/auth/v1/.well-known/jwks.json"
        logger.info(f"Initializing JWKS client: {jwks_url}")
        _jwks_client = PyJWKClient(jwks_url)
    return _jwks_client


def verify_token(token: str) -> dict | None:
    """
    Verify and decode a Supabase JWT access token.
    
    Supports both ES256 (newer Supabase) and HS256 (older Supabase)
    by checking the token header's 'alg' field.

    Args:
        token: The JWT access token string (without 'Bearer ' prefix)

    Returns:
        dict: The decoded JWT payload containing user claims (sub, email, etc.)
        None: If the token is invalid, expired, or cannot be decoded

    Token payload structure (Supabase):
        {
            "sub": "user-uuid",        # User ID
            "email": "user@example.com",
            "role": "authenticated",
            "iat": 1234567890,          # Issued at
            "exp": 1234567890,          # Expiration
            ...
        }
    """
    try:
        # -- Check the token header to determine the algorithm --
        header = jwt.get_unverified_header(token)
        alg = header.get("alg", "HS256")

        if alg == "ES256":
            # -- ES256: Use JWKS public key from Supabase --
            # Newer Supabase projects sign JWTs with ES256 (ECDSA).
            # We fetch the matching public key from the JWKS endpoint.
            jwks_client = _get_jwks_client()
            signing_key = jwks_client.get_signing_key_from_jwt(token)
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=["ES256"],
                options={"verify_aud": False}
            )
        else:
            # -- HS256: Use JWT secret directly --
            # Older Supabase projects sign JWTs with HS256 (HMAC).
            payload = jwt.decode(
                token,
                settings.SUPABASE_JWT_SECRET,
                algorithms=["HS256"],
                options={"verify_aud": False}
            )

        return payload

    except jwt.ExpiredSignatureError:
        logger.warning("JWT validation failed: Token expired")
        return None
    except jwt.InvalidTokenError as e:
        # Log the error type but NEVER log the token itself (API-02)
        logger.warning(f"JWT validation failed: {type(e).__name__}")
        return None
    except Exception as e:
        # Catch-all for JWKS fetch errors, network issues, etc.
        logger.warning(f"JWT validation failed: {type(e).__name__}: {str(e)}")
        return None


def extract_user_id(token: str) -> str | None:
    """
    Extract the user ID (sub claim) from a valid JWT token.

    Args:
        token: The JWT access token string

    Returns:
        str: The user's UUID from the token's 'sub' claim
        None: If the token is invalid or missing the 'sub' claim
    """
    payload = verify_token(token)
    if payload is None:
        return None
    # The 'sub' claim contains the Supabase user UUID
    return payload.get("sub")
