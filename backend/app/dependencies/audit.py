"""
Audit Logging Dependencies

Provides FastAPI dependencies for automatic audit trail logging in API endpoints.
"""

from typing import Optional, Callable, Any
from fastapi import Request, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.audit_service import AuditService
import structlog

logger = structlog.get_logger(__name__)


class AuditLogger:
    """
    Dependency class for audit logging in FastAPI endpoints.

    Captures request context (IP, user agent) and provides methods
    to log actions with minimal boilerplate.

    Example:
        @router.post("/episodes/generate")
        async def generate_episode(
            request: EpisodeGenerationRequest,
            audit: AuditLogger = Depends(get_audit_logger),
            user_id: int = Depends(get_current_user_id),
        ):
            # ... business logic ...

            await audit.log_success(
                user_id=user_id,
                action_type="episode_generation_started",
                resource_type="episode",
                resource_id=episode_id,
                action_details={"podcast_id": request.podcast_id}
            )
    """

    def __init__(
        self,
        request: Request,
        db: AsyncSession,
    ):
        """
        Initialize audit logger with request context.

        Args:
            request: FastAPI Request object with client info
            db: Database session for audit log writes
        """
        self.request = request
        self.db = db
        self.audit_service = AuditService(db)

        # Extract request context
        self.ip_address = self._get_client_ip()
        self.user_agent = request.headers.get("user-agent")

    def _get_client_ip(self) -> Optional[str]:
        """
        Extract client IP address from request.

        Checks X-Forwarded-For header first (proxy/load balancer),
        then falls back to direct client IP.

        Returns:
            str: Client IP address or None
        """
        # Check X-Forwarded-For header (proxy/load balancer)
        forwarded_for = self.request.headers.get("x-forwarded-for")
        if forwarded_for:
            # X-Forwarded-For can contain multiple IPs, take the first one
            return forwarded_for.split(",")[0].strip()

        # Fall back to direct client IP
        if self.request.client:
            return self.request.client.host

        return None

    async def log_success(
        self,
        action_type: str,
        user_id: Optional[int] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[int] = None,
        action_details: Optional[dict] = None,
    ) -> int:
        """
        Log successful action to audit trail.

        Args:
            action_type: Action performed (e.g., "episode_created", "user_login")
            user_id: Optional user ID who performed action
            resource_type: Optional resource type (e.g., "episode", "podcast")
            resource_id: Optional resource ID affected
            action_details: Optional additional JSON details

        Returns:
            int: Audit log entry ID
        """
        return await self.audit_service.log_action(
            user_id=user_id,
            action_type=action_type,
            resource_type=resource_type,
            resource_id=resource_id,
            action_details=action_details,
            ip_address=self.ip_address,
            user_agent=self.user_agent,
            success=True,
            error_message=None,
        )

    async def log_failure(
        self,
        action_type: str,
        error_message: str,
        user_id: Optional[int] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[int] = None,
        action_details: Optional[dict] = None,
    ) -> int:
        """
        Log failed action to audit trail.

        Args:
            action_type: Action attempted (e.g., "episode_generation", "user_login")
            error_message: Error message describing failure
            user_id: Optional user ID who attempted action
            resource_type: Optional resource type (e.g., "episode", "podcast")
            resource_id: Optional resource ID affected
            action_details: Optional additional JSON details

        Returns:
            int: Audit log entry ID
        """
        return await self.audit_service.log_action(
            user_id=user_id,
            action_type=action_type,
            resource_type=resource_type,
            resource_id=resource_id,
            action_details=action_details,
            ip_address=self.ip_address,
            user_agent=self.user_agent,
            success=False,
            error_message=error_message,
        )

    async def log_access_denied(
        self,
        action_type: str,
        user_id: Optional[int] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[int] = None,
        reason: str = "Insufficient permissions",
    ) -> int:
        """
        Log access denied event to audit trail.

        Specialized method for logging authorization failures.

        Args:
            action_type: Action attempted (e.g., "episode_access", "podcast_edit")
            user_id: Optional user ID who was denied
            resource_type: Optional resource type (e.g., "episode", "podcast")
            resource_id: Optional resource ID that was inaccessible
            reason: Reason for denial (default: "Insufficient permissions")

        Returns:
            int: Audit log entry ID
        """
        return await self.log_failure(
            action_type=f"{action_type}_access_denied",
            error_message=reason,
            user_id=user_id,
            resource_type=resource_type,
            resource_id=resource_id,
            action_details={"access_denied": True, "reason": reason},
        )


async def get_audit_logger(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> AuditLogger:
    """
    FastAPI dependency for audit logging.

    Provides AuditLogger instance with request context.

    Usage:
        @router.post("/resource")
        async def create_resource(
            audit: AuditLogger = Depends(get_audit_logger),
            user_id: int = Depends(get_current_user_id),
        ):
            # ... create resource ...
            await audit.log_success(
                user_id=user_id,
                action_type="resource_created",
                resource_type="resource",
                resource_id=resource_id,
            )

    Returns:
        AuditLogger: Configured audit logger instance
    """
    return AuditLogger(request=request, db=db)
