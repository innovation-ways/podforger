"""Authentication API routes."""
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from fastapi_users.exceptions import UserAlreadyExists

from app.api.dependencies import get_current_user
from app.auth import auth_backend, fastapi_users
from app.auth.dependencies import get_user_manager
from app.auth.user_manager import UserManager
from app.core.config import settings
from app.core.database import get_db
from app.models.email_verification_event import EmailVerificationEvent
from app.models.user import User
from app.schemas.user import UserCreate, UserRead
from app.services.brevo_email_service import BrevoEmailService
from app.services.email_verification_rate_limiter import EmailVerificationRateLimiter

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
    except UserAlreadyExists:
        # FastAPI-Users raises this when user with email already exists
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists"
        )
    except IntegrityError as e:
        # Database unique constraint violation (duplicate email)
        if "unique constraint" in str(e).lower() or "duplicate key" in str(e).lower():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email already exists"
            )
        # Other integrity errors
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A database constraint was violated"
        )
    except Exception as e:
        # Check if this is a FastAPI-Users "already exists" error
        error_message = str(e).lower()
        if "already exists" in error_message or "register_user_already_exists" in error_message:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email already exists"
            )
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
