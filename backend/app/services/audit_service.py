"""
Audit Service

Provides database audit trail functionality for compliance and forensics.
Logs user actions, system events, and resource operations.
"""

import json
from datetime import datetime
from typing import Any, cast

import structlog
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

logger = structlog.get_logger(__name__)


class AuditService:
    """
    Service for logging and retrieving audit trail entries.

    Provides audit logging capabilities for user actions and system events
    with support for filtering by user, resource, action type, and date range.
    """

    def __init__(self, session: AsyncSession):
        """
        Initialize Audit Service.

        Args:
            session: AsyncSession for database operations
        """
        self.session = session

    async def log_action(
        self,
        action_type: str,
        success: bool,
        user_id: int | None = None,
        resource_type: str | None = None,
        resource_id: int | None = None,
        action_details: dict[str, Any] | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
        error_message: str | None = None,
    ) -> int:
        """
        Log an audit entry for user or system action.

        Args:
            action_type: Type of action performed (e.g., "user_login", "episode_created")
            success: Whether the action succeeded (True) or failed (False)
            user_id: Optional user ID who performed the action
            resource_type: Optional type of resource affected (e.g., "episode", "podcast")
            resource_id: Optional ID of the affected resource
            action_details: Optional JSON-serializable dict with additional details
            ip_address: Optional IP address of the requester
            user_agent: Optional user agent string
            error_message: Optional error message if success=False

        Returns:
            int: The log_id of the created audit entry

        Example:
            >>> audit_service = AuditService(session)
            >>> log_id = await audit_service.log_action(
            ...     user_id=123,
            ...     action_type="episode_created",
            ...     resource_type="episode",
            ...     resource_id=456,
            ...     action_details={"podcast_id": 1, "title": "Episode 1"},
            ...     ip_address="192.168.1.1",
            ...     user_agent="Mozilla/5.0",
            ...     success=True
            ... )
        """
        # Convert success boolean to integer (0 or 1)
        success_int = 1 if success else 0

        # Convert action_details dict to JSON string for PostgreSQL json column
        action_details_json = json.dumps(action_details) if action_details is not None else None

        # Insert audit log entry
        # Note: Using CAST(:param AS json) syntax instead of :param::json for proper parameter binding
        result = await self.session.execute(
            text("""
                INSERT INTO audit_logs (
                    user_id, action_type, resource_type, resource_id,
                    action_details, ip_address, user_agent, success, error_message
                )
                VALUES (
                    :user_id, :action_type, :resource_type, :resource_id,
                    CAST(:action_details AS json), :ip_address, :user_agent, :success, :error_message
                )
                RETURNING log_id
            """),
            {
                "user_id": user_id,
                "action_type": action_type,
                "resource_type": resource_type,
                "resource_id": resource_id,
                "action_details": action_details_json,
                "ip_address": ip_address,
                "user_agent": user_agent,
                "success": success_int,
                "error_message": error_message,
            },
        )

        await self.session.commit()

        log_id = cast(int, result.scalar())

        logger.info(
            "audit_log_created",
            log_id=log_id,
            action_type=action_type,
            success=success,
            user_id=user_id,
            resource_type=resource_type,
            resource_id=resource_id,
        )

        return log_id

    async def get_audit_logs(
        self,
        user_id: int | None = None,
        resource_type: str | None = None,
        resource_id: int | None = None,
        action_type: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        """
        Retrieve audit logs with optional filtering.

        Args:
            user_id: Optional filter by user ID
            resource_type: Optional filter by resource type
            resource_id: Optional filter by resource ID
            action_type: Optional filter by action type
            start_date: Optional filter for logs after this date
            end_date: Optional filter for logs before this date
            limit: Maximum number of logs to return (default: 100)
            offset: Number of logs to skip for pagination (default: 0)

        Returns:
            List[Dict]: List of audit log entries as dictionaries

        Example:
            >>> logs = await audit_service.get_audit_logs(
            ...     user_id=123,
            ...     resource_type="episode",
            ...     action_type="episode_created"
            ... )
            >>> print(f"Found {len(logs)} audit entries")
        """
        # Build dynamic query based on filters
        conditions: list[str] = []
        params: dict[str, Any] = {"limit": limit, "offset": offset}

        if user_id is not None:
            conditions.append("user_id = :user_id")
            params["user_id"] = user_id

        if resource_type is not None:
            conditions.append("resource_type = :resource_type")
            params["resource_type"] = resource_type

        if resource_id is not None:
            conditions.append("resource_id = :resource_id")
            params["resource_id"] = resource_id

        if action_type is not None:
            conditions.append("action_type = :action_type")
            params["action_type"] = action_type

        if start_date is not None:
            conditions.append("created_date >= :start_date")
            params["start_date"] = start_date

        if end_date is not None:
            conditions.append("created_date <= :end_date")
            params["end_date"] = end_date

        # Construct WHERE clause
        where_clause = ""
        if conditions:
            where_clause = "WHERE " + " AND ".join(conditions)

        # Execute query
        query = f"""
            SELECT
                log_id,
                user_id,
                action_type,
                resource_type,
                resource_id,
                action_details,
                ip_address,
                user_agent,
                success,
                error_message,
                created_date
            FROM audit_logs
            {where_clause}
            ORDER BY created_date DESC
            LIMIT :limit OFFSET :offset
        """

        result = await self.session.execute(text(query), params)
        rows = result.fetchall()

        # Convert rows to dictionaries
        logs = []
        for row in rows:
            logs.append(
                {
                    "log_id": row.log_id,
                    "user_id": row.user_id,
                    "action_type": row.action_type,
                    "resource_type": row.resource_type,
                    "resource_id": row.resource_id,
                    "action_details": row.action_details,
                    "ip_address": row.ip_address,
                    "user_agent": row.user_agent,
                    "success": bool(row.success),
                    "error_message": row.error_message,
                    "created_date": row.created_date,
                }
            )

        logger.info(
            "audit_logs_retrieved",
            count=len(logs),
            filters={
                "user_id": user_id,
                "resource_type": resource_type,
                "resource_id": resource_id,
                "action_type": action_type,
            },
        )

        return logs
