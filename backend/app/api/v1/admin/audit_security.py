"""
Admin API endpoints for Audit & Security management.

Endpoints:
1. GET /admin/audit-logs - List audit logs with filtering
2. GET /admin/audit-logs/{log_id} - Show audit log detail
3. POST /admin/audit-logs/export - Export audit logs (CSV/JSON)
4. GET /admin/security-incidents - List security incidents
5. PATCH /admin/security-incidents/{incident_id}/resolve - Resolve incident
"""

import csv
import io
import json
import time
from datetime import datetime

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import Text, and_, case, cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.permissions import require_admin
from app.core.database import get_db
from app.core.metrics import (
    audit_log_api_duration_seconds,
    audit_log_export_records_total,
    audit_log_export_total,
    audit_log_filter_usage_total,
    audit_log_operations_total,
    security_event_api_duration_seconds,
    security_event_operations_total,
    security_event_resolution_duration_seconds,
    security_events_by_severity,
    security_events_unresolved_total,
)
from app.models.audit import AuditLog, SecurityIncident
from app.models.user import User
from app.services.prompt_injection_validator import PromptInjectionValidator
from app.schemas.admin.audit_security import (
    AuditLogExportRequest,
    AuditLogListResponse,
    AuditLogResponse,
    AuditLogUserInfo,
    SecurityEventListResponse,
    SecurityEventResolveRequest,
    SecurityEventResponse,
)

router = APIRouter(prefix="/api/v1/admin", tags=["admin-audit-security"])
logger = structlog.get_logger()


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================


def format_user_info(user: User | None) -> AuditLogUserInfo | None:
    """Format user information for API response.

    Converts SQLAlchemy User model to Pydantic AuditLogUserInfo schema,
    handling null users for system actions.

    Args:
        user: SQLAlchemy User model instance or None for system actions

    Returns:
        AuditLogUserInfo schema with user details or None if user is None

    Example:
        >>> user = User(user_id=42, email="admin@podforger.com")
        >>> info = format_user_info(user)
        >>> print(info.email)
        "admin@podforger.com"
    """
    if not user:
        return None

    return AuditLogUserInfo(
        id=user.user_id,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
    )


def format_audit_log(log: AuditLog) -> AuditLogResponse:
    """Format audit log for API response.

    Converts SQLAlchemy AuditLog model to Pydantic AuditLogResponse schema,
    including nested user information if available.

    Args:
        log: SQLAlchemy AuditLog model instance with optional user relationship

    Returns:
        AuditLogResponse schema with formatted audit log data

    Example:
        >>> log = AuditLog(log_id=123, action_type="update")
        >>> response = format_audit_log(log)
        >>> print(response.action_type)
        "update"
    """
    user_info = format_user_info(log.user) if hasattr(log, "user") else None

    return AuditLogResponse(
        id=log.log_id,
        user=user_info,
        action_type=log.action_type,
        resource_type=log.resource_type or "",
        resource_id=log.resource_id,
        details=log.action_details or {},
        ip_address=log.ip_address,
        user_agent=log.user_agent,
        created_at=log.created_date,
    )


def format_security_event(incident: SecurityIncident) -> SecurityEventResponse:
    """Format security incident for API response.

    Converts SQLAlchemy SecurityIncident model to Pydantic SecurityEventResponse
    schema, including user information and resolution details.

    Args:
        incident: SQLAlchemy SecurityIncident model with optional user relationships

    Returns:
        SecurityEventResponse schema with formatted security event data

    Example:
        >>> incident = SecurityIncident(
        ...     incident_id=789,
        ...     incident_type="failed_login",
        ...     severity="medium"
        ... )
        >>> response = format_security_event(incident)
        >>> print(response.severity)
        "medium"
    """
    user_info = format_user_info(incident.user) if hasattr(incident, "user") else None
    resolved_by_info = (
        format_user_info(incident.resolved_by_user)
        if hasattr(incident, "resolved_by_user")
        else None
    )

    # Parse resolution notes from details or use resolution_notes field
    details = {}
    if incident.resolution_notes:
        details["resolution_notes"] = incident.resolution_notes

    return SecurityEventResponse(
        id=incident.incident_id,
        event_type=incident.incident_type,
        severity=incident.severity,
        user=user_info,
        ip_address=incident.source_ip,
        user_agent=None,  # Not stored in current schema
        details=details,
        resolved=incident.status == "resolved",
        resolved_by=resolved_by_info,
        resolved_at=incident.resolved_date,
        created_at=incident.detected_date,
    )


# ============================================================================
# ENDPOINT 1: LIST AUDIT LOGS
# ============================================================================


@router.get("/audit-logs", response_model=AuditLogListResponse)
async def list_audit_logs(
    user_id: int | None = Query(None, description="Filter by user ID"),
    email: str | None = Query(None, description="Filter by user email (partial match)"),
    action_type: str | None = Query(None, description="Filter by action type"),
    resource_type: str | None = Query(None, description="Filter by resource type"),
    resource_id: int | None = Query(None, description="Filter by resource ID"),
    date_from: datetime | None = Query(None, description="Start date (ISO 8601)"),
    date_to: datetime | None = Query(None, description="End date (ISO 8601)"),
    search: str | None = Query(None, description="Search in details"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(25, ge=1, le=100, description="Items per page"),
    sort_by: str = Query("created_date", description="Sort field"),
    sort_order: str = Query("desc", description="Sort order (asc/desc)"),
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> AuditLogListResponse:
    """List audit logs with advanced filtering and pagination.

    Retrieves paginated audit logs with comprehensive filtering capabilities
    including user, action type, resource type, date range, and full-text
    search in JSON details field. Tracks filter usage and API performance
    metrics via Prometheus.

    Args:
        user_id: Optional user ID filter
        action_type: Optional action type filter (create, update, delete, etc.)
        resource_type: Optional resource type filter (podcast, episode, user, etc.)
        resource_id: Optional resource ID filter
        date_from: Optional start date filter (ISO 8601 datetime)
        date_to: Optional end date filter (ISO 8601 datetime)
        search: Optional full-text search in details JSON field
        page: Page number (default: 1)
        page_size: Items per page (default: 25, max: 100)
        sort_by: Sort field (default: "created_date")
        sort_order: Sort order - "asc" or "desc" (default: "desc")
        admin: Authenticated admin user (injected by require_admin dependency)
        session: Database session (injected by get_db dependency)

    Returns:
        AuditLogListResponse with paginated audit log data including:
        - data: List of audit log entries
        - total: Total matching records
        - page: Current page number
        - page_size: Records per page
        - total_pages: Total pages available

    Raises:
        HTTPException: 401 if not authenticated, 403 if not admin

    Example:
        GET /admin/audit-logs?action_type=update&page=1&page_size=25
        Response: {"data": [...], "total": 150, "page": 1, ...}
    """
    start_time = time.time()

    # Track filter usage
    if user_id is not None:
        audit_log_filter_usage_total.labels(filter_type="user_id").inc()
    if email:
        audit_log_filter_usage_total.labels(filter_type="email").inc()
    if action_type:
        audit_log_filter_usage_total.labels(filter_type="action_type").inc()
    if resource_type:
        audit_log_filter_usage_total.labels(filter_type="resource_type").inc()
    if resource_id is not None:
        audit_log_filter_usage_total.labels(filter_type="resource_id").inc()
    if date_from or date_to:
        audit_log_filter_usage_total.labels(filter_type="date_range").inc()
    if search:
        audit_log_filter_usage_total.labels(filter_type="search").inc()

    logger.info(
        "audit_logs_list_requested",
        admin_id=admin.user_id,
        user_id_filter=user_id,
        email_filter=email,
        action_type=action_type,
        resource_type=resource_type,
        page=page,
        page_size=page_size,
    )

    # Build base query with user join
    query = select(AuditLog).outerjoin(User, AuditLog.user_id == User.id)

    # Apply filters
    filters = []

    if user_id is not None:
        filters.append(AuditLog.user_id == user_id)

    if email:
        # Filter by email (case-insensitive partial match)
        filters.append(User.email.ilike(f"%{email}%"))

    if action_type:
        filters.append(AuditLog.action_type == action_type)

    if resource_type:
        filters.append(AuditLog.resource_type == resource_type)

    if resource_id is not None:
        filters.append(AuditLog.resource_id == resource_id)

    if date_from:
        filters.append(AuditLog.created_date >= date_from)

    if date_to:
        filters.append(AuditLog.created_date <= date_to)

    if search:
        # Search in action_details JSON field (PostgreSQL specific)
        filters.append(cast(AuditLog.action_details, Text).ilike(f"%{search}%"))

    if filters:
        query = query.where(and_(*filters))

    # Get total count - need to include User join if email filter is used
    if email:
        count_query = (
            select(func.count())
            .select_from(AuditLog)
            .outerjoin(User, AuditLog.user_id == User.id)
        )
    else:
        count_query = select(func.count()).select_from(AuditLog)
    if filters:
        count_query = count_query.where(and_(*filters))

    count_result = await session.execute(count_query)
    total = count_result.scalar() or 0

    # Apply sorting
    if sort_by == "created_date" or sort_by == "created_at":
        sort_column = AuditLog.created_date
    else:
        sort_column = getattr(AuditLog, sort_by, AuditLog.created_date)

    if sort_order.lower() == "asc":
        query = query.order_by(sort_column.asc())
    else:
        query = query.order_by(sort_column.desc())

    # Apply pagination
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    # Execute query
    result = await session.execute(query)
    audit_logs = result.scalars().all()

    # Fetch user info separately for each log (if not already loaded)
    for log in audit_logs:
        if log.user_id and not hasattr(log, "user"):
            user_result = await session.execute(select(User).where(User.id == log.user_id))
            log.user = user_result.scalar_one_or_none()

    # Calculate total pages
    total_pages = (total + page_size - 1) // page_size

    # Format response
    audit_log_responses = [format_audit_log(log) for log in audit_logs]

    logger.info(
        "audit_logs_list_success",
        admin_id=admin.user_id,
        total=total,
        returned=len(audit_log_responses),
    )

    # Track metrics
    duration = time.time() - start_time
    audit_log_api_duration_seconds.labels(endpoint="list").observe(duration)
    audit_log_operations_total.labels(operation="list", status="success").inc()

    return AuditLogListResponse(
        data=audit_log_responses,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


# ============================================================================
# ENDPOINT 2: SHOW AUDIT LOG DETAIL
# ============================================================================


@router.get("/audit-logs/{log_id}", response_model=AuditLogResponse)
async def show_audit_log(
    log_id: int,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> AuditLogResponse:
    """Show detailed information about specific audit log entry.

    Retrieves complete details for a single audit log entry including
    user information, action details, IP address, and user agent.

    Args:
        log_id: Audit log ID to retrieve
        admin: Authenticated admin user (injected by require_admin dependency)
        session: Database session (injected by get_db dependency)

    Returns:
        AuditLogResponse with complete audit log details

    Raises:
        HTTPException: 401 if not authenticated, 403 if not admin,
                      404 if audit log not found

    Example:
        GET /admin/audit-logs/12345
        Response: {"id": 12345, "action_type": "update", ...}
    """
    start_time = time.time()

    logger.info(
        "audit_log_show_requested",
        admin_id=admin.user_id,
        log_id=log_id,
    )

    # Query audit log
    query = select(AuditLog).where(AuditLog.log_id == log_id)

    result = await session.execute(query)
    audit_log = result.scalar_one_or_none()

    if not audit_log:
        logger.warning(
            "audit_log_not_found",
            admin_id=admin.user_id,
            log_id=log_id,
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Audit log {log_id} not found",
        )

    # Fetch user info if user_id exists
    if audit_log.user_id:
        user_result = await session.execute(select(User).where(User.id == audit_log.user_id))
        audit_log.user = user_result.scalar_one_or_none()

    logger.info(
        "audit_log_show_success",
        admin_id=admin.user_id,
        log_id=log_id,
    )

    # Track metrics
    duration = time.time() - start_time
    audit_log_api_duration_seconds.labels(endpoint="get").observe(duration)
    audit_log_operations_total.labels(operation="get", status="success").inc()

    return format_audit_log(audit_log)


# ============================================================================
# ENDPOINT 3: EXPORT AUDIT LOGS
# ============================================================================


@router.post("/audit-logs/export")
async def export_audit_logs(
    request: AuditLogExportRequest,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """Export audit logs in CSV or JSON format.

    Generates downloadable export file with audit logs matching specified
    filters. Supports CSV and JSON formats with automatic filename generation.
    Limited to 10,000 records per export for performance and compliance.

    Args:
        request: AuditLogExportRequest with format and filter parameters
        admin: Authenticated admin user (injected by require_admin dependency)
        session: Database session (injected by get_db dependency)

    Returns:
        StreamingResponse with file download (text/csv or application/json)

    Raises:
        HTTPException: 401 if not authenticated, 403 if not admin
        ValidationError: If format is not 'csv' or 'json'

    Example:
        POST /admin/audit-logs/export
        Body: {"format": "csv", "action_type": "update"}
        Response: StreamingResponse with audit_logs_20251107_103000.csv
    """
    start_time = time.time()

    logger.info(
        "audit_logs_export_requested",
        admin_id=admin.user_id,
        format=request.format,
        filters={
            "user_id": request.user_id,
            "action_type": request.action_type,
            "resource_type": request.resource_type,
            "date_from": request.date_from,
            "date_to": request.date_to,
        },
    )

    # Build query (similar to list endpoint)
    query = select(AuditLog).outerjoin(User, AuditLog.user_id == User.id)

    filters = []
    if request.user_id:
        filters.append(AuditLog.user_id == request.user_id)
    if request.action_type:
        filters.append(AuditLog.action_type == request.action_type)
    if request.resource_type:
        filters.append(AuditLog.resource_type == request.resource_type)
    if request.date_from:
        filters.append(AuditLog.created_date >= request.date_from)
    if request.date_to:
        filters.append(AuditLog.created_date <= request.date_to)

    if filters:
        query = query.where(and_(*filters))

    # Order by created_date descending
    query = query.order_by(AuditLog.created_date.desc())

    # Limit export size (max 10,000 records)
    query = query.limit(10000)

    # Execute query
    result = await session.execute(query)
    audit_logs = result.scalars().all()

    # Fetch user info for each log
    for log in audit_logs:
        if log.user_id:
            user_result = await session.execute(select(User).where(User.id == log.user_id))
            log.user = user_result.scalar_one_or_none()

    # Format data for export
    export_data = []
    for log in audit_logs:
        user_email = log.user.email if hasattr(log, "user") and log.user else None
        user_name = (
            f"{log.user.first_name} {log.user.last_name}"
            if hasattr(log, "user") and log.user
            else None
        )

        export_data.append(
            {
                "id": log.log_id,
                "user_id": log.user_id,
                "user_email": user_email,
                "user_name": user_name,
                "action_type": log.action_type,
                "resource_type": log.resource_type,
                "resource_id": log.resource_id,
                "details": json.dumps(log.action_details) if log.action_details else "",
                "ip_address": log.ip_address,
                "user_agent": log.user_agent,
                "created_at": log.created_date.isoformat() if log.created_date else "",
            }
        )

    # Generate export file
    if request.format == "csv":
        # Generate CSV
        output = io.StringIO()
        if export_data:
            fieldnames = export_data[0].keys()
            writer = csv.DictWriter(output, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(export_data)

        csv_content = output.getvalue()
        output.close()

        logger.info(
            "audit_logs_export_success",
            admin_id=admin.user_id,
            format="csv",
            record_count=len(export_data),
        )

        # Track metrics
        duration = time.time() - start_time
        audit_log_api_duration_seconds.labels(endpoint="export").observe(duration)
        audit_log_export_total.labels(format="csv", status="success").inc()
        audit_log_export_records_total.labels(format="csv").inc(len(export_data))
        audit_log_operations_total.labels(operation="export", status="success").inc()

        return StreamingResponse(
            iter([csv_content]),
            media_type="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename=audit_logs_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
            },
        )
    else:
        # Generate JSON
        json_content = json.dumps(export_data, indent=2, default=str)

        logger.info(
            "audit_logs_export_success",
            admin_id=admin.user_id,
            format="json",
            record_count=len(export_data),
        )

        # Track metrics
        duration = time.time() - start_time
        audit_log_api_duration_seconds.labels(endpoint="export").observe(duration)
        audit_log_export_total.labels(format="json", status="success").inc()
        audit_log_export_records_total.labels(format="json").inc(len(export_data))
        audit_log_operations_total.labels(operation="export", status="success").inc()

        return StreamingResponse(
            iter([json_content]),
            media_type="application/json",
            headers={
                "Content-Disposition": f"attachment; filename=audit_logs_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
            },
        )


# ============================================================================
# ENDPOINT 4: LIST SECURITY INCIDENTS
# ============================================================================


@router.get("/security-incidents", response_model=SecurityEventListResponse)
async def list_security_incidents(
    event_type: str | None = Query(None, description="Filter by event type"),
    severity: str | None = Query(None, description="Filter by severity"),
    resolved: bool | None = Query(None, description="Filter by resolution status"),
    date_from: datetime | None = Query(None, description="Start date"),
    date_to: datetime | None = Query(None, description="End date"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(25, ge=1, le=100, description="Items per page"),
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> SecurityEventListResponse:
    """List security incidents with filtering and pagination.

    Retrieves paginated security incidents (failed logins, unauthorized access,
    suspicious activity) with filtering by event type, severity, resolution
    status, and date range. Results are sorted by severity (critical first)
    and date (newest first). Updates Prometheus metrics for unresolved events
    and severity distribution.

    Args:
        event_type: Optional event type filter (failed_login, unauthorized_access, etc.)
        severity: Optional severity filter (low, medium, high, critical)
        resolved: Optional resolution status filter (True/False)
        date_from: Optional start date filter (ISO 8601 datetime)
        date_to: Optional end date filter (ISO 8601 datetime)
        page: Page number (default: 1)
        page_size: Items per page (default: 25, max: 100)
        admin: Authenticated admin user (injected by require_admin dependency)
        session: Database session (injected by get_db dependency)

    Returns:
        SecurityEventListResponse with paginated security event data

    Raises:
        HTTPException: 401 if not authenticated, 403 if not admin

    Example:
        GET /admin/security-incidents?severity=high&resolved=false
        Response: {"data": [...], "total": 5, ...}
    """
    start_time = time.time()

    logger.info(
        "security_incidents_list_requested",
        admin_id=admin.user_id,
        event_type=event_type,
        severity=severity,
        resolved=resolved,
    )

    # Build query
    query = select(SecurityIncident).outerjoin(User, SecurityIncident.user_id == User.id)

    filters = []

    if event_type:
        filters.append(SecurityIncident.incident_type == event_type)

    if severity:
        filters.append(SecurityIncident.severity == severity)

    if resolved is not None:
        if resolved:
            filters.append(SecurityIncident.status == "resolved")
        else:
            filters.append(SecurityIncident.status != "resolved")

    if date_from:
        filters.append(SecurityIncident.detected_date >= date_from)

    if date_to:
        filters.append(SecurityIncident.detected_date <= date_to)

    if filters:
        query = query.where(and_(*filters))

    # Get total count
    count_query = select(func.count()).select_from(SecurityIncident)
    if filters:
        count_query = count_query.where(and_(*filters))

    count_result = await session.execute(count_query)
    total = count_result.scalar() or 0

    # Order by severity (critical first) and date (newest first)
    severity_order = case(
        (SecurityIncident.severity == "critical", 1),
        (SecurityIncident.severity == "high", 2),
        (SecurityIncident.severity == "medium", 3),
        (SecurityIncident.severity == "low", 4),
        else_=5,
    )
    query = query.order_by(severity_order.asc(), SecurityIncident.detected_date.desc())

    # Apply pagination
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    # Execute query
    result = await session.execute(query)
    incidents = result.scalars().all()

    # Fetch user info for each incident
    for incident in incidents:
        if incident.user_id:
            user_result = await session.execute(
                select(User).where(User.id == incident.user_id)
            )
            incident.user = user_result.scalar_one_or_none()

        if incident.resolved_by:
            resolved_by_result = await session.execute(
                select(User).where(User.id == incident.resolved_by)
            )
            incident.resolved_by_user = resolved_by_result.scalar_one_or_none()

    # Calculate total pages
    total_pages = (total + page_size - 1) // page_size

    # Format response
    incident_responses = [format_security_event(incident) for incident in incidents]

    logger.info(
        "security_incidents_list_success",
        admin_id=admin.user_id,
        total=total,
        returned=len(incident_responses),
    )

    # Track metrics
    duration = time.time() - start_time
    security_event_api_duration_seconds.labels(endpoint="list").observe(duration)
    security_event_operations_total.labels(operation="list", status="success").inc()

    # Update severity gauge (count unresolved events by severity)
    severity_counts = await session.execute(
        select(SecurityIncident.severity, func.count(SecurityIncident.incident_id))
        .where(SecurityIncident.status != "resolved")
        .group_by(SecurityIncident.severity)
    )
    for severity_type, count in severity_counts.all():
        security_events_by_severity.labels(severity=severity_type).set(count)

    # Update unresolved total
    unresolved_count = await session.execute(
        select(func.count(SecurityIncident.incident_id)).where(
            SecurityIncident.status != "resolved"
        )
    )
    security_events_unresolved_total.set(unresolved_count.scalar() or 0)

    return SecurityEventListResponse(
        data=incident_responses,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


# ============================================================================
# ENDPOINT 5: RESOLVE SECURITY INCIDENT
# ============================================================================


@router.patch("/security-incidents/{incident_id}/resolve", response_model=SecurityEventResponse)
async def resolve_security_incident(
    incident_id: int,
    request: SecurityEventResolveRequest,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> SecurityEventResponse:
    """Resolve a security incident with optional resolution notes.

    Marks a security incident as resolved, recording the admin who resolved
    it and optional resolution notes. Tracks resolution duration metric
    (time from detection to resolution) for observability. Operation is
    idempotent - resolving an already-resolved incident is allowed.

    Args:
        incident_id: Security incident ID to resolve
        request: SecurityEventResolveRequest with optional resolution notes
        admin: Authenticated admin user (injected by require_admin dependency)
        session: Database session (injected by get_db dependency)

    Returns:
        SecurityEventResponse with updated incident including resolution details

    Raises:
        HTTPException: 401 if not authenticated, 403 if not admin,
                      404 if security incident not found

    Example:
        PATCH /admin/security-incidents/789/resolve
        Body: {"notes": "Legitimate admin, password reset completed"}
        Response: {"id": 789, "resolved": true, "resolved_by": {...}, ...}
    """
    start_time = time.time()

    logger.info(
        "security_incident_resolve_requested",
        admin_id=admin.user_id,
        incident_id=incident_id,
    )

    # Query incident
    query = select(SecurityIncident).where(SecurityIncident.incident_id == incident_id)

    result = await session.execute(query)
    incident = result.scalar_one_or_none()

    if not incident:
        logger.warning(
            "security_incident_not_found",
            admin_id=admin.user_id,
            incident_id=incident_id,
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Security incident {incident_id} not found",
        )

    # Check if already resolved (optional: allow re-resolution)
    if incident.status == "resolved":
        logger.info(
            "security_incident_already_resolved",
            admin_id=admin.user_id,
            incident_id=incident_id,
        )

    # Update incident
    incident.status = "resolved"
    incident.resolved_by = admin.user_id
    incident.resolved_date = datetime.utcnow()
    if request.notes:
        # Sanitize notes to prevent XSS
        validator = PromptInjectionValidator()
        incident.resolution_notes = validator.sanitize_content(request.notes, max_length=5000)

    await session.commit()
    await session.refresh(incident)

    # Fetch user info
    if incident.user_id:
        user_result = await session.execute(select(User).where(User.id == incident.user_id))
        incident.user = user_result.scalar_one_or_none()

    # Fetch resolved_by user
    resolved_by_result = await session.execute(
        select(User).where(User.id == incident.resolved_by)
    )
    incident.resolved_by_user = resolved_by_result.scalar_one_or_none()

    logger.info(
        "security_incident_resolve_success",
        admin_id=admin.user_id,
        incident_id=incident_id,
    )

    # Track metrics
    duration = time.time() - start_time
    security_event_api_duration_seconds.labels(endpoint="resolve").observe(duration)
    security_event_operations_total.labels(operation="resolve", status="success").inc()

    # Track resolution duration (time from detection to resolution)
    if incident.detected_date and incident.resolved_date:
        resolution_time = (incident.resolved_date - incident.detected_date).total_seconds()
        security_event_resolution_duration_seconds.observe(resolution_time)

    return format_security_event(incident)
