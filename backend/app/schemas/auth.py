"""
=============================================================================
Auth Schemas — Request/Response models for authentication endpoints
=============================================================================

These Pydantic models define the data contracts for the /auth endpoints.
FastAPI uses them for:
    1. Request validation (API-01: missing fields → 422)
    2. Response serialization (type-safe JSON output)
    3. Auto-generated OpenAPI documentation

Models:
    SignupRequest  — Email + password for account creation (AUTH-01)
    LoginRequest   — Email + password for authentication (AUTH-02)
    AuthResponse   — Success response with token and user info
    ErrorResponse  — Standardized error response format
=============================================================================
"""

from pydantic import BaseModel, EmailStr, Field


class SignupRequest(BaseModel):
    """
    Request body for POST /auth/signup (AUTH-01).
    
    Both fields are required. FastAPI returns 422 Unprocessable Entity
    if either field is missing or invalid (API-01).
    """
    email: EmailStr = Field(
        ...,
        description="User's email address (must be a valid email format)",
        examples=["user@example.com"]
    )
    password: str = Field(
        ...,
        min_length=6,
        description="User's password (minimum 6 characters)",
        examples=["securePassword123"]
    )


class LoginRequest(BaseModel):
    """
    Request body for POST /auth/login (AUTH-02).
    
    Same structure as SignupRequest but semantically different:
    validates credentials against existing Supabase account.
    """
    email: EmailStr = Field(
        ...,
        description="Registered email address",
        examples=["user@example.com"]
    )
    password: str = Field(
        ...,
        description="Account password",
        examples=["securePassword123"]
    )


class AuthResponse(BaseModel):
    """
    Successful authentication response.
    
    Returned after successful signup or login. Contains the JWT access
    token that the frontend must include in subsequent API requests
    as: Authorization: Bearer <access_token>
    """
    access_token: str = Field(
        ...,
        description="Supabase JWT access token for API authentication"
    )
    token_type: str = Field(
        default="bearer",
        description="Token type (always 'bearer')"
    )
    user_id: str = Field(
        ...,
        description="Unique user identifier (UUID)"
    )
    email: str = Field(
        ...,
        description="User's email address"
    )


class ErrorResponse(BaseModel):
    """
    Standardized error response format.
    
    Used for all error responses to maintain a consistent API contract.
    Never includes stack traces or internal details (API-02).
    """
    detail: str = Field(
        ...,
        description="Human-readable error message"
    )
