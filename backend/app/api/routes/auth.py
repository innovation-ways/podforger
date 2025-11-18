"""Authentication API routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import fastapi_users, auth_backend
from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.user import UserRead, UserCreate, UserUpdate
from app.services.brevo_email_service import BrevoEmailService
from app.services.email_verification_rate_limiter import EmailVerificationRateLimiter
import uuid
from datetime import datetime, timezone
from app.models.email_verification_event import EmailVerificationEvent

router = APIRouter(prefix="/auth", tags=["Authentication"])

# Include FastAPI-Users authentication routes
router.include_router(
    fastapi_users.get_auth_router(auth_backend),
    prefix="/jwt"
)

# Include registration routes
router.include_router(
    fastapi_users.get_register_router(UserRead, UserCreate),
)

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
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Resend email verification to the current user.

    Args:
        current_user: Current authenticated user
        db: Database session

    Returns:
        Success message with email address

    Raises:
        HTTPException: If user is already verified or rate limit exceeded
    """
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
        email=current_user.email,
        event_type="verification_resend",
        ip_address=None,  # Would be set from request context in production
        user_agent=None,  # Would be set from request context in production
        metadata={"token": verification_token},
    )
    db.add(event)
    await db.commit()

    # Send verification email
    email_service = BrevoEmailService(db)
    try:
        await email_service.send_verification_resend_email(
            user_id=current_user.id,
            email=current_user.email,
            verification_token=verification_token,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send verification email: {str(e)}",
        )

    return {
        "message": "Verification email sent",
        "email": current_user.email,
    }
