"""
NextAuth.js token validation for FastAPI backend.

Provides functions for decoding and validating NextAuth.js JWT tokens
stored in httpOnly cookies. Part of F070: NextAuth.js Migration.

Security: Tokens are validated using the shared NEXTAUTH_SECRET which
must be identical between the Next.js frontend and FastAPI backend.
"""

from datetime import UTC, datetime, timedelta

import jwt
from fastapi import HTTPException, Request

from app.core.config import settings


def decode_nextauth_token(token: str) -> dict:
    """
    Decode and validate NextAuth.js JWT token.

    NextAuth.js uses HS256 algorithm with NEXTAUTH_SECRET.
    This function verifies the signature and expiration.

    Args:
        token: JWT token string from podforger-session cookie

    Returns:
        dict: Decoded token payload with user info

    Raises:
        HTTPException: If token is invalid, expired, or missing required claims
    """
    try:
        payload = jwt.decode(
            token,
            settings.NEXTAUTH_SECRET,
            algorithms=["HS256"],
            options={
                "verify_signature": True,
                "verify_exp": True,
                "verify_iat": True,
            }
        )

        # Verify required 'sub' claim (user ID)
        if "sub" not in payload:
            raise HTTPException(
                status_code=401,
                detail="Invalid session token: missing user identifier (sub claim)"
            )

        return payload

    except jwt.ExpiredSignatureError as e:
        raise HTTPException(
            status_code=401,
            detail="Session expired. Please log in again."
        ) from e
    except jwt.InvalidSignatureError as e:
        raise HTTPException(
            status_code=401,
            detail="Invalid session token: signature verification failed"
        ) from e
    except jwt.InvalidTokenError as e:
        raise HTTPException(
            status_code=401,
            detail=f"Invalid session token: {str(e)}"
        ) from e


def get_session_cookie(request: Request) -> str | None:
    """
    Extract NextAuth.js session cookie from request.

    NextAuth.js uses different cookie names based on environment:
    - Development (HTTP): 'next-auth.session-token'
    - Production (HTTPS): '__Secure-next-auth.session-token'

    Args:
        request: FastAPI request object

    Returns:
        Session cookie value or None if not present
    """
    # Try production cookie name first (HTTPS)
    cookie = request.cookies.get("__Secure-next-auth.session-token")
    if cookie:
        return cookie

    # Fall back to development cookie name (HTTP)
    cookie = request.cookies.get("next-auth.session-token")
    if cookie:
        return cookie

    # Legacy: Try old custom cookie name for backward compatibility
    return request.cookies.get("podforger-session")


def validate_session_cookie(cookie: str | None) -> dict:
    """
    Validate session cookie and return decoded payload.

    Args:
        cookie: Session cookie value

    Returns:
        dict: Validated token payload with user info

    Raises:
        HTTPException: If cookie missing or invalid
    """
    if not cookie:
        raise HTTPException(
            status_code=401,
            detail="Not authenticated. No session cookie found."
        )

    return decode_nextauth_token(cookie)


def generate_test_token(
    user_id: str,
    email: str = "test@example.com",
    name: str = "Test User",
    expires_in_seconds: int = 3600
) -> str:
    """
    Generate a test JWT token for testing purposes.

    This utility function creates a NextAuth.js-compatible JWT token
    for use in unit and integration tests.

    Args:
        user_id: User ID to encode in 'sub' claim
        email: User email to encode
        name: User display name to encode
        expires_in_seconds: Token validity duration (use negative for expired tokens)

    Returns:
        str: Encoded JWT token
    """
    now = datetime.now(UTC)

    payload = {
        "sub": user_id,
        "email": email,
        "name": name,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=expires_in_seconds)).timestamp()),
    }

    return jwt.encode(payload, settings.NEXTAUTH_SECRET, algorithm="HS256")
