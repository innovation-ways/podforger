"""Authentication API routes.

F070 Update: Added NextAuth.js endpoints for cookie-based authentication,
Google OAuth callback, and password reset functionality.
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi_users.exceptions import UserAlreadyExists
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, get_current_user_nextauth
from app.auth import auth_backend, fastapi_users
from app.auth.dependencies import get_user_manager
from app.auth.user_manager import UserManager
from app.core.config import settings
from app.core.database import get_db
from app.models.email_verification_event import EmailVerificationEvent
from app.models.user import User
from app.schemas.password_reset import (
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    GoogleOAuthRequest,
    GoogleOAuthResponse,
    ResetPasswordRequest,
    ResetPasswordResponse,
    SessionResponse,
)
from app.schemas.user import UserCreate, UserRead
from app.services.brevo_email_service import BrevoEmailService
from app.services.email_verification_rate_limiter import EmailVerificationRateLimiter
from app.services.password_reset_service import PasswordResetService

router = APIRouter(prefix="/auth", tags=["Authentication"])

# Include FastAPI-Users authentication routes
router.include_router(
    fastapi_users.get_auth_router(auth_backend),
    prefix="/jwt"
)

# Custom registration endpoint to handle duplicate email with 400 instead of 422
@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register(
    user_create: UserCreate,
    request: Request,
    user_manager: UserManager = Depends(get_user_manager),
):
    """
    Register a new user.

    Returns 400 if email already exists (instead of FastAPI-Users' default 422).
    """
    try:
        user = await user_manager.create(
            user_create, safe=True, request=request
        )
        return UserRead.model_validate(user)
    except UserAlreadyExists as e:
        # FastAPI-Users raises this when user with email already exists
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists"
        ) from e
    except IntegrityError as e:
        # Database unique constraint violation (duplicate email)
        if "unique constraint" in str(e).lower() or "duplicate key" in str(e).lower():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email already exists"
            ) from e
        # Other integrity errors
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A database constraint was violated"
        ) from e
    except Exception as e:
        # Check if this is a FastAPI-Users "already exists" error
        error_message = str(e).lower()
        if "already exists" in error_message or "register_user_already_exists" in error_message:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email already exists"
            ) from e
        # Re-raise other exceptions
        raise

# Include verification routes
router.include_router(
    fastapi_users.get_verify_router(UserRead),
)

# Include password reset routes
router.include_router(
    fastapi_users.get_reset_password_router(),
)


@router.post("/resend-verification")
async def resend_verification_email(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Resend email verification to the current user.

    Args:
        request: HTTP request (for IP and user agent capture)
        current_user: Current authenticated user
        db: Database session

    Returns:
        Success message with email address

    Raises:
        HTTPException: If user is already verified or rate limit exceeded
    """
    # Capture IP address and user agent
    source_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent") if request.headers else None

    # Check if user is already verified
    if current_user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is already verified",
        )

    # Check rate limit
    rate_limiter = EmailVerificationRateLimiter(db)
    if not await rate_limiter.check_verification_rate_limit(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Verification email rate limit exceeded. Please try again later.",
        )

    # Generate verification token (using UUID since FastAPI-Users handles its own tokens internally)
    verification_token = str(uuid.uuid4())

    # Log verification event
    event = EmailVerificationEvent(
        user_id=current_user.id,
        email_address=current_user.email,
        event_type="verification_resend",
        event_status="success",
        source_ip=source_ip,
        user_agent=user_agent,
    )
    db.add(event)
    await db.commit()

    # Send verification email
    email_service = BrevoEmailService()
    verification_url = f"{settings.FRONTEND_URL}/verify-email?token={verification_token}"
    try:
        await email_service.send_verification_resend_email(
            user_id=current_user.id,
            email=current_user.email,
            verification_url=verification_url,
            db=db,
            source_ip=source_ip,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send verification email: {str(e)}",
        ) from e

    return {
        "message": "Verification email sent",
        "email": current_user.email,
    }


# =============================================================================
# NextAuth.js Integration Endpoints (F070)
# =============================================================================

@router.post("/oauth/google", response_model=GoogleOAuthResponse)
async def google_oauth_callback(
    request_data: GoogleOAuthRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Handle Google OAuth callback from NextAuth.js.

    This endpoint is called by NextAuth.js after successful Google authentication.
    It either:
    1. Returns an existing user if google_id matches
    2. Links Google account to existing user with same email
    3. Creates a new user for new Google accounts

    Args:
        request_data: Google OAuth data (email, name, picture, sub)
        db: Database session

    Returns:
        GoogleOAuthResponse: User data for NextAuth.js session
    """
    # First, try to find user by google_id
    result = await db.execute(
        select(User).where(User.google_id == request_data.sub)
    )
    user = result.scalar_one_or_none()

    if user:
        # User found by google_id - get tier from subscription if exists
        tier = "free"
        if user.subscription:
            tier = user.subscription.tier or "free"

        return GoogleOAuthResponse(
            id=user.id,
            email=user.email,
            name=user.full_name,
            tier=tier,
            is_verified=True,
        )

    # Try to find user by email
    result = await db.execute(
        select(User).where(User.email == request_data.email)
    )
    user = result.scalar_one_or_none()

    if user:
        # Link Google ID to existing user
        user.google_id = request_data.sub
        user.is_verified = True  # Google users are auto-verified
        await db.commit()
        await db.refresh(user)

        # Get tier from subscription if exists
        tier = "free"
        if user.subscription:
            tier = user.subscription.tier or "free"

        return GoogleOAuthResponse(
            id=user.id,
            email=user.email,
            name=user.full_name,
            tier=tier,
            is_verified=True,
        )

    # Create new user
    # Note: User model uses first_name/last_name, not full_name
    first_name = None
    last_name = None
    if request_data.name:
        name_parts = request_data.name.split(" ", 1)
        first_name = name_parts[0]
        last_name = name_parts[1] if len(name_parts) > 1 else None

    new_user = User(
        email=request_data.email,
        first_name=first_name,
        last_name=last_name,
        google_id=request_data.sub,
        hashed_password="",  # No password for OAuth-only users
        is_verified=True,  # Google users are auto-verified
        is_active=True,
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    return GoogleOAuthResponse(
        id=new_user.id,
        email=new_user.email,
        name=new_user.full_name,
        tier="free",  # New users start on free tier
        is_verified=True,
    )


@router.post("/forgot-password", response_model=ForgotPasswordResponse)
async def forgot_password(
    request_data: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Request a password reset email.

    This endpoint always returns success to prevent email enumeration.
    If the email exists, a reset link is sent. If not, nothing happens
    but the response is the same.

    Args:
        request_data: Contains email address
        db: Database session

    Returns:
        ForgotPasswordResponse: Generic success message
    """
    # Find user by email
    result = await db.execute(
        select(User).where(User.email == request_data.email)
    )
    user = result.scalar_one_or_none()

    if user:
        # Create password reset token
        password_reset_service = PasswordResetService(db)
        token = await password_reset_service.create_reset_token(user.id)

        # Send password reset email
        reset_url = f"{settings.FRONTEND_URL}/reset-password?token={token.token}"
        email_service = BrevoEmailService()

        try:
            await email_service.send_password_reset_email(
                user_id=user.id,
                email=user.email,
                reset_url=reset_url,
                db=db,
            )
        except Exception:
            # Log error but don't expose to user (prevent enumeration)
            pass

    # Always return success to prevent email enumeration
    return ForgotPasswordResponse(
        message="If that email exists, a password reset link was sent."
    )


@router.post("/reset-password", response_model=ResetPasswordResponse)
async def reset_password(
    request_data: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Reset password using a valid reset token.

    Args:
        request_data: Contains token and new password
        db: Database session

    Returns:
        ResetPasswordResponse: Success message

    Raises:
        HTTPException: 400 if token is invalid, expired, or already used
    """
    password_reset_service = PasswordResetService(db)
    await password_reset_service.reset_password(
        token=request_data.token,
        new_password=request_data.new_password,
    )

    return ResetPasswordResponse(message="Password reset successful.")


@router.get("/session", response_model=SessionResponse)
async def validate_session(
    user: User = Depends(get_current_user_nextauth),
):
    """
    Validate session and return current user info.

    This endpoint reads the JWT from the httpOnly session cookie
    and returns the current user's information.

    Args:
        user: Current authenticated user from session cookie

    Returns:
        SessionResponse: Current user information
    """
    # Get tier from subscription if exists
    tier = "free"
    if user.subscription:
        tier = user.subscription.tier or "free"

    return SessionResponse(
        user_id=user.id,
        email=user.email,
        name=user.full_name,
        tier=tier,
        is_verified=user.is_verified,
        role="admin" if user.is_superuser else "user",
    )
