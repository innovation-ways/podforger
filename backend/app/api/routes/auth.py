"""Authentication API routes.

F070 Update: Added NextAuth.js endpoints for cookie-based authentication,
Google OAuth callback, and password reset functionality.

Brute force protection applied per SECURITY_AUDIT_REPORT.md Section 2.3:
- 5 failed attempts: 15-minute lockout
- 10 failed attempts: 1-hour lockout
- 20 failed attempts: 24-hour lockout
"""

import uuid

from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.middleware.rate_limiting import limiter
from app.models.billing import Subscription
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
from app.services.login_attempt_service import LoginAttemptService
from app.services.password_reset_service import PasswordResetService

router = APIRouter(prefix="/auth", tags=["Authentication"])


# =============================================================================
# Authentication Endpoints (for NextAuth)
# =============================================================================


@router.post("/jwt/login")
@limiter.limit(settings.RATE_LIMIT_AUTH)
async def login_for_nextauth(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: AsyncSession = Depends(get_db),
) -> JSONResponse:
    """
    Login endpoint for NextAuth.js CredentialsProvider.

    Called by NextAuth during signin to validate email/password
    and return user data + access token for API authentication.

    Note: NextAuth manages session cookies, but we also need to return
    an access_token for the frontend to authenticate with backend API endpoints.
    Uses OAuth2 password flow format (username field contains email).

    Includes brute force protection with progressive lockouts:
    - 5 failed attempts: 15-minute lockout
    - 10 failed attempts: 1-hour lockout
    - 20 failed attempts: 24-hour lockout

    Args:
        request: HTTP request (for IP address extraction)
        username: User email address (OAuth2 standard field name)
        password: User password
        db: Database session

    Returns:
        User data dict with id, email, role, is_superuser, and access_token

    Raises:
        HTTPException: 401 if credentials are invalid
        HTTPException: 429 if too many failed attempts (lockout active)
    """
    import structlog

    from app.auth.jwt_manager import JWTManager
    from app.auth.password import verify_password

    logger = structlog.get_logger(__name__)

    # Get client IP for tracking
    client_ip = request.client.host if request.client else "unknown"
    ip_identifier = f"ip:{client_ip}"
    email_identifier = f"email:{username}"

    # Check IP lockout BEFORE any credential validation
    ip_lockout = LoginAttemptService.is_locked_out(ip_identifier)
    if ip_lockout.is_locked:
        logger.warning(
            "login_blocked_ip_lockout",
            source_ip=client_ip,
            attempt_count=ip_lockout.attempt_count,
            seconds_remaining=ip_lockout.seconds_remaining,
        )
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many login attempts. Try again in {ip_lockout.seconds_remaining} seconds.",
            headers={"Retry-After": str(ip_lockout.seconds_remaining)},
        )

    # Check email lockout (don't reveal if email exists - use generic message)
    email_lockout = LoginAttemptService.is_locked_out(email_identifier)
    if email_lockout.is_locked:
        logger.warning(
            "login_blocked_email_lockout",
            email_hash=hash(username) % 10000,  # Log hash, not email
            attempt_count=email_lockout.attempt_count,
            seconds_remaining=email_lockout.seconds_remaining,
        )
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many login attempts. Try again in {email_lockout.seconds_remaining} seconds.",
            headers={"Retry-After": str(email_lockout.seconds_remaining)},
        )

    # Find user by email (username field contains email per OAuth2 standard)
    result = await db.execute(select(User).where(User.email == username))
    user = result.scalar_one_or_none()

    if not user:
        # Record failed attempt for both IP and email
        LoginAttemptService.record_failed_attempt(ip_identifier, source_ip=client_ip)
        LoginAttemptService.record_failed_attempt(email_identifier, source_ip=client_ip)
        logger.info("login_failed_user_not_found", source_ip=client_ip)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    # Verify password
    if not verify_password(password, user.hashed_password):
        # Record failed attempt for both IP and email
        LoginAttemptService.record_failed_attempt(ip_identifier, source_ip=client_ip)
        LoginAttemptService.record_failed_attempt(email_identifier, source_ip=client_ip)
        logger.info("login_failed_invalid_password", user_id=user.id, source_ip=client_ip)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    # Check if user is active
    if not user.is_active:
        # Don't record as failed attempt (user exists, password correct)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="User account is inactive"
        )

    # Successful login - clear all attempt tracking for this email and IP
    LoginAttemptService.clear_attempts(ip_identifier)
    LoginAttemptService.clear_attempts(email_identifier)
    logger.info("login_successful", user_id=user.id, source_ip=client_ip)

    # F071 FIX: Generate access token for backend API authentication
    # NextAuth session cookie handles Next.js auth, but we need JWT for FastAPI
    jwt_manager = JWTManager()
    access_token = jwt_manager.create_access_token(user_id=user.id)

    # Return user data + access token for NextAuth to store in session
    return JSONResponse(
        content={
            "id": user.id,
            "email": user.email,
            "role": user.role,
            "is_superuser": user.is_superuser,
            "is_verified": user.is_verified,
            "access_token": access_token,
        }
    )


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
@limiter.limit(settings.RATE_LIMIT_AUTH)
async def register(
    request: Request,
    user_create: UserCreate,
    db: AsyncSession = Depends(get_db),
) -> JSONResponse:
    """
    Register a new user and send verification email.

    Returns 400 if email already exists.
    Used by NextAuth.js for email/password registration.
    Automatically sends verification email upon successful registration.
    """
    import structlog

    from app.auth.password import hash_password

    logger = structlog.get_logger(__name__)

    # Check if user already exists
    result = await db.execute(select(User).where(User.email == user_create.email))
    existing_user = result.scalar_one_or_none()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="User with this email already exists"
        )

    # Get first_name/last_name from input (supports both snake_case and camelCase via alias)
    first_name = user_create.first_name
    last_name = user_create.last_name

    # Generate verification token
    verification_token = str(uuid.uuid4())

    # Create new user
    try:
        new_user = User(
            email=user_create.email,
            first_name=first_name,
            last_name=last_name,
            hashed_password=hash_password(user_create.password),
            is_verified=False,
            is_active=True,
            verification_token=verification_token,
        )
        db.add(new_user)
        await db.commit()
        await db.refresh(new_user)

        # Capture request metadata for logging
        source_ip = request.client.host if request.client else None
        user_agent = request.headers.get("user-agent") if request.headers else None

        # Send verification email (non-blocking - don't fail registration if email fails)
        # The BrevoEmailService handles event logging internally with success/failure status
        try:
            email_service = BrevoEmailService()
            verification_url = f"{settings.FRONTEND_URL}/auth/verify?token={verification_token}"
            await email_service.send_verification_email(
                user_id=new_user.id,
                email=new_user.email,
                verification_url=verification_url,
                db=db,
                source_ip=source_ip,
                user_agent=user_agent,
            )
            logger.info(
                "verification_email_sent_on_registration",
                user_id=new_user.id,
                email=new_user.email,
            )
        except Exception as email_error:
            # Log error but don't fail registration
            logger.error(
                "verification_email_failed_on_registration",
                user_id=new_user.id,
                email=new_user.email,
                error=str(email_error),
            )

        # Build response dict explicitly to avoid lazy-loading preferences relationship
        # New users don't have preferences yet, so we set it to None
        user_data = UserRead(
            user_id=new_user.id,
            email=new_user.email,
            first_name=new_user.first_name,
            last_name=new_user.last_name,
            role=new_user.role,
            is_active=new_user.is_active,
            is_verified=new_user.is_verified,
            is_superuser=new_user.is_superuser,
            timezone=new_user.timezone or "UTC",
            country=new_user.country,
            preferred_language=new_user.preferred_language or "en",
            has_avatar=False,  # New users don't have avatars
            preferences=None,  # New users don't have preferences yet
            created_date=new_user.created_date,
            updated_date=new_user.updated_date,
        )
        return JSONResponse(
            status_code=status.HTTP_201_CREATED,
            content=user_data.model_dump(mode="json", by_alias=True),
        )

    except IntegrityError as e:
        await db.rollback()
        # Database unique constraint violation (duplicate email)
        if "unique constraint" in str(e).lower() or "duplicate key" in str(e).lower():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email already exists",
            ) from e
        # Other integrity errors
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="A database constraint was violated"
        ) from e


@router.post("/resend-verification")
async def resend_verification_email(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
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

    # Save verification token to user
    current_user.verification_token = verification_token

    # Log verification event
    event = EmailVerificationEvent(
        user_id=current_user.id,
        email_address=current_user.email,
        event_type="verification_email_resent",
        event_status="success",
        source_ip=source_ip,
        user_agent=user_agent,
    )
    db.add(event)
    await db.commit()

    # Send verification email
    email_service = BrevoEmailService()
    verification_url = f"{settings.FRONTEND_URL}/auth/verify?token={verification_token}"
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


@router.get("/verify-email")
async def verify_email(
    token: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Verify user email with verification token.

    Args:
        token: Email verification token
        request: FastAPI request for IP tracking
        db: Database session

    Returns:
        Success message if verified

    Raises:
        HTTPException: If token is invalid or expired
    """
    # Capture IP address
    source_ip = request.client.host if request.client else None

    # Find user with this verification token
    result = await db.execute(select(User).where(User.verification_token == token))
    user = result.scalar_one_or_none()

    if not user:
        # Log failed verification attempt
        event = EmailVerificationEvent(
            user_id=None,
            email_address="unknown",
            event_type="verification_completed",
            event_status="failure",
            source_ip=source_ip,
            error_message="Invalid or expired verification token",
        )
        db.add(event)
        await db.commit()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification token",
        )

    # Check if already verified
    if user.is_verified:
        return {
            "message": "Email already verified",
            "email": user.email,
        }

    # Mark user as verified
    user.is_verified = True
    # Keep the token (don't clear it) so the link can be clicked multiple times

    # Log successful verification
    event = EmailVerificationEvent(
        user_id=user.id,
        email_address=user.email,
        event_type="verification_completed",
        event_status="success",
        source_ip=source_ip,
    )
    db.add(event)
    await db.commit()

    return {
        "message": "Email verified successfully",
        "email": user.email,
    }


# =============================================================================
# NextAuth.js Integration Endpoints (F070)
# =============================================================================


@router.post("/oauth/google", response_model=GoogleOAuthResponse)
@limiter.limit(settings.RATE_LIMIT_AUTH)
async def google_oauth_callback(
    request: Request,
    request_data: GoogleOAuthRequest,
    db: AsyncSession = Depends(get_db),
) -> JSONResponse:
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
        GoogleOAuthResponse: User data + access_token for NextAuth.js session
    """
    from app.auth.jwt_manager import JWTManager

    # First, try to find user by google_id
    result = await db.execute(select(User).where(User.google_id == request_data.sub))
    user = result.scalar_one_or_none()

    if user:
        # User found by google_id - get tier from subscription if exists
        # Query subscription separately to avoid lazy-loading issues
        result_sub = await db.execute(select(Subscription).where(Subscription.user_id == user.id))
        subscription = result_sub.scalar_one_or_none()
        tier = subscription.tier if subscription else "free"

        # Generate access token for backend API authentication
        jwt_manager = JWTManager()
        access_token = jwt_manager.create_access_token(user_id=user.id)

        return JSONResponse(
            content=GoogleOAuthResponse(
                id=user.id,
                email=user.email,
                name=user.full_name,
                tier=tier,
                is_verified=True,
                role="admin" if user.is_superuser else user.role,
                is_superuser=user.is_superuser,
                access_token=access_token,
            ).model_dump(mode="json", by_alias=True)
        )

    # Try to find user by email
    result = await db.execute(select(User).where(User.email == request_data.email))
    user = result.scalar_one_or_none()

    if user:
        # Link Google ID to existing user
        user.google_id = request_data.sub
        user.is_verified = True  # Google users are auto-verified
        await db.commit()
        await db.refresh(user)

        # Get tier from subscription if exists
        # Query subscription separately to avoid lazy-loading issues
        result_sub = await db.execute(select(Subscription).where(Subscription.user_id == user.id))
        subscription = result_sub.scalar_one_or_none()
        tier = subscription.tier if subscription else "free"

        # Generate access token for backend API authentication
        jwt_manager = JWTManager()
        access_token = jwt_manager.create_access_token(user_id=user.id)

        return JSONResponse(
            content=GoogleOAuthResponse(
                id=user.id,
                email=user.email,
                name=user.full_name,
                tier=tier,
                is_verified=True,
                role="admin" if user.is_superuser else user.role,
                is_superuser=user.is_superuser,
                access_token=access_token,
            ).model_dump(mode="json", by_alias=True)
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

    # Generate access token for backend API authentication
    jwt_manager = JWTManager()
    access_token = jwt_manager.create_access_token(user_id=new_user.id)

    return JSONResponse(
        content=GoogleOAuthResponse(
            id=new_user.id,
            email=new_user.email,
            name=new_user.full_name,
            tier="free",  # New users start on free tier
            is_verified=True,
            role=new_user.role,
            is_superuser=new_user.is_superuser,
            access_token=access_token,
        ).model_dump(mode="json", by_alias=True)
    )


@router.post("/forgot-password", response_model=ForgotPasswordResponse)
@limiter.limit(settings.RATE_LIMIT_AUTH)
async def forgot_password(
    request: Request,
    request_data: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db),
) -> JSONResponse:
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
    result = await db.execute(select(User).where(User.email == request_data.email))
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
    return JSONResponse(
        content=ForgotPasswordResponse(
            message="If that email exists, a password reset link was sent."
        ).model_dump(mode="json", by_alias=True)
    )


@router.post("/reset-password", response_model=ResetPasswordResponse)
@limiter.limit(settings.RATE_LIMIT_AUTH)
async def reset_password(
    request: Request,
    request_data: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
) -> JSONResponse:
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

    return JSONResponse(
        content=ResetPasswordResponse(message="Password reset successful.").model_dump(
            mode="json", by_alias=True
        )
    )


@router.get("/session", response_model=SessionResponse)
async def validate_session(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SessionResponse:
    """
    Validate session and return current user info.

    This endpoint reads the JWT from the httpOnly session cookie
    and returns the current user's information.

    Args:
        user: Current authenticated user from session cookie
        db: Database session

    Returns:
        SessionResponse: Current user information
    """
    # Get tier from subscription if exists
    # Query subscription separately to avoid lazy-loading issues
    result = await db.execute(select(Subscription).where(Subscription.user_id == user.id))
    subscription = result.scalar_one_or_none()
    tier = subscription.tier if subscription else "free"

    return SessionResponse(
        user_id=user.id,
        email=user.email,
        name=user.full_name,
        first_name=user.first_name,
        last_name=user.last_name,
        tier=tier,
        is_verified=user.is_verified,
        role=user.role,
        is_active=user.is_active,
    )
