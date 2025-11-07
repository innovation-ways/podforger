"""
Admin API endpoints for Audit & Security management.

Endpoints:
1. GET /admin/audit-logs - List audit logs with filtering
2. GET /admin/audit-logs/{log_id} - Show audit log detail
3. POST /admin/audit-logs/export - Export audit logs (CSV/JSON)
4. GET /admin/security-incidents - List security incidents
5. PATCH /admin/security-incidents/{incident_id}/resolve - Resolve incident
"""

from fastapi import APIRouter, Depends, Query, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, desc
from sqlalchemy.orm import joinedload
from typing import Optional
from datetime import datetime
import structlog
import csv
import io
import json

from app.core.database import get_db
from app.auth.permissions import require_admin
from app.models.user import User
from app.models.audit import AuditLog, SecurityIncident
from app.schemas.admin.audit_security import (
    AuditLogListResponse,
    AuditLogResponse,
    AuditLogUserInfo,
    AuditLogExportRequest,
    SecurityEventListResponse,
    SecurityEventResponse,
    SecurityEventResolveRequest,
)

router = APIRouter(prefix="/admin", tags=["admin-audit-security"])
logger = structlog.get_logger()


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================


def format_user_info(user: Optional[User]) -> Optional[AuditLogUserInfo]:
    """Format user information for response."""
    if not user:
        return None

    return AuditLogUserInfo(
        id=user.user_id,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
    )


def format_audit_log(log: AuditLog) -> AuditLogResponse:
    """Format audit log for response."""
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
    """Format security incident for response."""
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
    user_id: Optional[int] = Query(None, description="Filter by user ID"),
    action_type: Optional[str] = Query(None, description="Filter by action type"),
    resource_type: Optional[str] = Query(None, description="Filter by resource type"),
    resource_id: Optional[int] = Query(None, description="Filter by resource ID"),
    date_from: Optional[datetime] = Query(None, description="Start date (ISO 8601)"),
    date_to: Optional[datetime] = Query(None, description="End date (ISO 8601)"),
    search: Optional[str] = Query(None, description="Search in details"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(25, ge=1, le=100, description="Items per page"),
    sort_by: str = Query("created_date", description="Sort field"),
    sort_order: str = Query("desc", description="Sort order (asc/desc)"),
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> AuditLogListResponse:
    """
    List audit logs with advanced filtering and pagination.

    Supports comprehensive filtering by user, action type, resource type,
    date range, and full-text search in details JSON field.
    """

    logger.info(
        "audit_logs_list_requested",
        admin_id=admin.user_id,
        user_id_filter=user_id,
        action_type=action_type,
        resource_type=resource_type,
        page=page,
        page_size=page_size,
    )

    # Build base query with user join
    query = select(AuditLog).outerjoin(User, AuditLog.user_id == User.user_id)

    # Apply filters
    filters = []

    if user_id is not None:
        filters.append(AuditLog.user_id == user_id)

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
        filters.append(
            func.cast(AuditLog.action_details, func.TEXT).ilike(f"%{search}%")
        )

    if filters:
        query = query.where(and_(*filters))

    # Get total count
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
            user_result = await session.execute(
                select(User).where(User.user_id == log.user_id)
            )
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
    """
    Show detailed information about specific audit log entry.
    """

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
        user_result = await session.execute(
            select(User).where(User.user_id == audit_log.user_id)
        )
        audit_log.user = user_result.scalar_one_or_none()

    logger.info(
        "audit_log_show_success",
        admin_id=admin.user_id,
        log_id=log_id,
    )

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
    """
    Export audit logs in CSV or JSON format.

    Supports same filtering as list endpoint but without pagination.
    Returns file download with appropriate Content-Type.
    """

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
    query = select(AuditLog).outerjoin(User, AuditLog.user_id == User.user_id)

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
            user_result = await session.execute(
                select(User).where(User.user_id == log.user_id)
            )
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
    event_type: Optional[str] = Query(None, description="Filter by event type"),
    severity: Optional[str] = Query(None, description="Filter by severity"),
    resolved: Optional[bool] = Query(None, description="Filter by resolution status"),
    date_from: Optional[datetime] = Query(None, description="Start date"),
    date_to: Optional[datetime] = Query(None, description="End date"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(25, ge=1, le=100, description="Items per page"),
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> SecurityEventListResponse:
    """
    List security incidents with filtering and pagination.
    """

    logger.info(
        "security_incidents_list_requested",
        admin_id=admin.user_id,
        event_type=event_type,
        severity=severity,
        resolved=resolved,
    )

    # Build query
    query = select(SecurityIncident).outerjoin(
        User, SecurityIncident.user_id == User.user_id
    )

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
    severity_order = func.case(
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
                select(User).where(User.user_id == incident.user_id)
            )
            incident.user = user_result.scalar_one_or_none()

        if incident.resolved_by:
            resolved_by_result = await session.execute(
                select(User).where(User.user_id == incident.resolved_by)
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


@router.patch(
    "/security-incidents/{incident_id}/resolve", response_model=SecurityEventResponse
)
async def resolve_security_incident(
    incident_id: int,
    request: SecurityEventResolveRequest,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> SecurityEventResponse:
    """
    Resolve a security incident with optional notes.
    """

    logger.info(
        "security_incident_resolve_requested",
        admin_id=admin.user_id,
        incident_id=incident_id,
    )

    # Query incident
    query = select(SecurityIncident).where(
        SecurityIncident.incident_id == incident_id
    )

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
        incident.resolution_notes = request.notes

    await session.commit()
    await session.refresh(incident)

    # Fetch user info
    if incident.user_id:
        user_result = await session.execute(
            select(User).where(User.user_id == incident.user_id)
        )
        incident.user = user_result.scalar_one_or_none()

    # Fetch resolved_by user
    resolved_by_result = await session.execute(
        select(User).where(User.user_id == incident.resolved_by)
    )
    incident.resolved_by_user = resolved_by_result.scalar_one_or_none()

    logger.info(
        "security_incident_resolve_success",
        admin_id=admin.user_id,
        incident_id=incident_id,
    )

    return format_security_event(incident)
