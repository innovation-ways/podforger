# DD-F005 Admin Enhancement - Technical Specifications Summary

**Document ID**: `DD-F005-Admin-Technical-Specifications-Summary`
**Project**: PodForger Admin Panel Enhancement
**Created**: 2025-11-07
**Last Updated**: 2025-11-07
**Status**: REFERENCE DOCUMENT

---

## Document Purpose

This summary provides **concise technical specifications** for all 6 developer modules (DEV01-DEV06). Each developer should:

1. **Read this summary** for quick reference and shared standards
2. **Read their detailed design documents** for complete implementation specifications
3. **Read the implementation prompt** (e.g., `DD-F005-Admin-DEV06-Implementation-Prompt.md`) for execution workflow

### Document Structure

**Main Documents**:
- `DD-F005-Admin-Technical-Specifications-Summary.md` ← **THIS DOCUMENT** (high-level overview)
- `DD-F005-Admin-Detailed-Specifications.md` ← **COMPREHENSIVE SPECS** (all phases, 10,000+ lines)

**Phase-Specific Detailed Documents**:
- `DD-F005-Admin-Phase2-Step1-Podcasts-Backend.md` (3,835 lines)
- `DD-F005-Admin-Phase2-Step2-Podcasts-Frontend.md` (2,648 lines)
- `DD-F005-Admin-Phase2-Step3-Episodes-Backend.md` (3,312 lines)
- `DD-F005-Admin-Phase2-Step4-Episodes-Frontend.md` (2,835 lines)
- `DD-F005-Admin-Phase3-Step1-TaskQueue-Backend.md` (3,186 lines)
- `DD-F005-Admin-Phase3-Step2-TaskQueue-Frontend.md` (2,903 lines)
- `DD-F005-Admin-Phase4-Step1-AuditSecurity-Backend.md` (3,518 lines)
- `DD-F005-Admin-Phase4-Step2-AuditSecurity-Frontend.md` (3,094 lines)
- `DD-F005-Admin-Phase5-Step1-Analytics-Backend.md` (2,674 lines)
- `DD-F005-Admin-Phase5-Step2-Analytics-Frontend.md` (3,035 lines)

**Implementation Prompts**:
- `DD-F005-Admin-DEV02-Implementation-Prompt.md`
- `DD-F005-Admin-DEV03-Implementation-Prompt.md`
- `DD-F005-Admin-DEV04-Implementation-Prompt.md`
- `DD-F005-Admin-DEV05-Implementation-Prompt.md`
- `DD-F005-Admin-DEV06-Implementation-Prompt.md`

---

## Quick Reference by Developer

| Developer | Module | Endpoints | Components | Backend Tests | Frontend Tests | Lines of Specs |
|-----------|--------|-----------|------------|---------------|----------------|----------------|
| **DEV02** | Podcasts CRUD | 6 | 4 | 20 | 15 | 6,483 |
| **DEV03** | Episodes CRUD | 7 | 4 | 25 | 15 | 6,147 |
| **DEV04** | Task Queue | 10 | 6 | 30 | 20 | 6,089 |
| **DEV05** | Audit/Security | 5 | 5 | 25 | 20 | 6,612 |
| **DEV06** | Analytics | 12 | 9 | 60 | 38 | 5,709 |
| **TOTAL** | - | **40** | **28** | **160** | **108** | **31,040** |

---

## Phase 2: Podcasts CRUD (DEV02)

### Quick Overview

**Backend** (`DD-F005-Admin-Phase2-Step1-Podcasts-Backend.md` - 3,835 lines):
- 6 API endpoints (CRUD + duplicate + bulk operations)
- 18 Pydantic schemas with full validation
- Manages relations: casters, content areas, RSS sources
- Updates scheduled tasks via `EpisodeSchedulingService`
- Soft delete pattern (sets `archived_at`)
- 20 unit tests with TDD plan

**Frontend** (`DD-F005-Admin-Phase2-Step2-Podcasts-Frontend.md` - 2,648 lines):
- 4 React-Admin components (List, Edit, Create, Show)
- Reuses DD-F004 wizard components
- Bulk selection and actions
- Duplicate functionality
- 15 unit tests with TDD plan

### Key Endpoints

1. **POST** `/api/v1/admin/podcasts` - Create podcast
2. **PUT** `/api/v1/admin/podcasts/{id}` - Update podcast
3. **DELETE** `/api/v1/admin/podcasts/{id}` - Archive podcast
4. **POST** `/api/v1/admin/podcasts/{id}/duplicate` - Duplicate podcast
5. **DELETE** `/api/v1/admin/podcasts?ids=1,2,3` - Bulk archive
6. **PUT** `/api/v1/admin/podcasts?ids=1,2,3` - Bulk update status

### Critical Implementation Details

- **Validation**: Enforce DD-F004 segment mix 4 rules
- **Scheduling**: Update `scheduled_tasks` when `episode_frequency` changes
- **Relations**: Handle `podcast_casters`, `podcast_content_areas`, `podcast_rss_sources` junction tables
- **Soft Delete**: Set `archived_at`, delete scheduled tasks, optionally archive episodes
- **Duplicate**: Clone all relations, append " (Copy)" to title, create new scheduled tasks
- **Audit**: Log ALL operations in `audit_logs` table

**See detailed specs for**:
- Complete Pydantic schemas (18 schemas, 400+ lines)
- Service layer implementation (PodcastAdminService, 600+ lines)
- Endpoint implementations with error handling (1,000+ lines)
- Test specifications (20 tests with test data)

---

## Phase 2: Episodes CRUD (DEV03)

### Quick Overview

**Backend** (`DD-F005-Admin-Phase2-Step3-Episodes-Backend.md` - 3,312 lines):
- 7 API endpoints (CRUD + state management + retry + bulk)
- 16 Pydantic schemas with validation
- State machine: 11 states with transition rules
- Retry logic for failed episodes
- Manual state transitions for admin override
- 25 unit tests with TDD plan

**Frontend** (`DD-F005-Admin-Phase2-Step4-Episodes-Frontend.md` - 2,835 lines):
- 4 React-Admin components (List, Edit, Create, Show)
- State transition controls
- Audio player integration
- Segment and topic displays
- 15 unit tests with TDD plan

### Episode State Machine (11 States)

1. `pending` - Initial state
2. `generating_content` - Fetching RSS articles
3. `generating_topics` - LLM topic generation
4. `writing_script` - Script generation
5. `generating_audio` - TTS synthesis
6. `processing_audio` - Audio post-processing
7. `concatenating_audio` - Final assembly
8. `completed` - Ready for publication
9. `failed` - Generation error
10. `cancelled` - Admin cancelled
11. `archived` - Soft deleted

### Key Endpoints

1. **POST** `/api/v1/admin/episodes` - Create episode
2. **PUT** `/api/v1/admin/episodes/{id}` - Update episode
3. **PUT** `/api/v1/admin/episodes/{id}/state` - Manual state transition
4. **POST** `/api/v1/admin/episodes/{id}/retry` - Retry failed episode
5. **DELETE** `/api/v1/admin/episodes/{id}` - Delete episode
6. **DELETE** `/api/v1/admin/episodes?ids=1,2,3` - Bulk delete
7. **PUT** `/api/v1/admin/episodes/bulk-state` - Bulk state update

### Critical Implementation Details

- **State Validation**: Enforce valid state transitions (e.g., can't go from `completed` to `pending`)
- **Manual Transitions**: Admin can force any state (useful for stuck episodes)
- **Retry Logic**: Reset to `pending`, clear `error_message`, re-enqueue task
- **Relations**: Episodes have segments, topics, casters
- **Cascade Actions**: When podcast archived, optionally archive episodes
- **Audit**: Log all state transitions and administrative actions

**See detailed specs for**:
- State machine transition matrix (11×11 matrix with validation rules)
- Complete Pydantic schemas (16 schemas, 450+ lines)
- EpisodeAdminService implementation (700+ lines)
- Endpoint implementations (1,200+ lines)
- Test specifications (25 tests with state machine coverage)

---

## Phase 3: Task Queue Monitoring (DEV04)

### Quick Overview

**Backend** (`DD-F005-Admin-Phase3-Step1-TaskQueue-Backend.md` - 3,186 lines):
- 10 API endpoints (task queue: 4, scheduled tasks: 6)
- 20 Pydantic schemas with validation
- Task cancellation and retry logic
- Cron expression validation
- Test execution (run scheduled task immediately)
- 30 unit tests with TDD plan

**Frontend** (`DD-F005-Admin-Phase3-Step2-TaskQueue-Frontend.md` - 2,903 lines):
- 6 React-Admin components
- Real-time polling (every 5 seconds)
- Progress bars for running tasks
- Cron expression builder/validator
- 20 unit tests with TDD plan

### Key Endpoints

**Task Queue**:
1. **GET** `/api/v1/admin/task-queue` - List tasks with filters
2. **GET** `/api/v1/admin/task-queue/{id}` - Task details
3. **POST** `/api/v1/admin/task-queue/{id}/cancel` - Cancel running task
4. **POST** `/api/v1/admin/task-queue/{id}/retry` - Retry failed task

**Scheduled Tasks**:
5. **GET** `/api/v1/admin/scheduled-tasks` - List scheduled tasks
6. **POST** `/api/v1/admin/scheduled-tasks` - Create scheduled task
7. **GET** `/api/v1/admin/scheduled-tasks/{id}` - Get scheduled task
8. **PUT** `/api/v1/admin/scheduled-tasks/{id}` - Update scheduled task
9. **DELETE** `/api/v1/admin/scheduled-tasks/{id}` - Delete scheduled task
10. **POST** `/api/v1/admin/scheduled-tasks/{id}/test` - Execute task immediately

### Critical Implementation Details

- **Polling**: Frontend polls every 5 seconds when viewing task queue
- **Progress Tracking**: Display `progress_percent` from task payload
- **Filters**: Status (pending/running/completed/failed), type, date range
- **Cancel Logic**: Set status to `cancelled`, signal worker if running
- **Test Execution**: Enqueue with high priority for immediate execution
- **Cron Validation**: Validate syntax before saving (support standard cron format)

### Task Types

- `rss_fetch` - Fetch RSS feeds
- `classification` - Classify articles
- `episode_generation` - Generate episode
- `audio_generation` - Generate audio segments
- `audio_processing` - Process and concatenate audio

**See detailed specs for**:
- Complete Pydantic schemas (20 schemas, 500+ lines)
- TaskQueueService with cancellation (400+ lines)
- ScheduledTaskService with cron validation (500+ lines)
- Endpoint implementations (1,200+ lines)
- Test specifications (30 tests covering all operations)

---

## Phase 4: Audit & Security (DEV05)

### Quick Overview

**Backend** (`DD-F005-Admin-Phase4-Step1-AuditSecurity-Backend.md` - 3,518 lines):
- 5 API endpoints (audit logs: 2, security incidents: 3)
- 16 Pydantic schemas with validation
- CSV export functionality
- Security incident management
- User security profiles
- 25 unit tests with TDD plan

**Frontend** (`DD-F005-Admin-Phase4-Step2-AuditSecurity-Frontend.md` - 3,094 lines):
- 5 React-Admin components
- CSV export with date range filters
- Severity badges and color coding
- JSON details formatter
- 20 unit tests with TDD plan

### Key Endpoints

**Audit Logs**:
1. **GET** `/api/v1/admin/audit-logs` - List with filters
2. **GET** `/api/v1/admin/audit-logs/export` - CSV export

**Security Incidents**:
3. **GET** `/api/v1/admin/security-incidents` - List incidents
4. **PUT** `/api/v1/admin/security-incidents/{id}` - Update incident
5. **GET** `/api/v1/admin/users/{id}/security-profile` - User security summary

### Critical Implementation Details

- **CSV Export**: Utility function in `CSVExportService`
  - Columns: id, user_email, action_type, resource_type, resource_id, created_at, ip_address, details
  - Filename: `audit-logs-YYYY-MM-DD.csv`
  - Respects filters (user, action_type, resource_type, date range)
- **Severity Colors**: Critical (red), High (orange), Medium (yellow), Low (blue)
- **Filters**: User dropdown, action_type dropdown, date range picker (last 7/30/90 days, custom)
- **Security Profile**: User's audit log summary, failed login attempts, suspicious activity
- **Pagination**: Default 50 items per page for audit logs

### Action Types Tracked

- `create_podcast`, `update_podcast`, `delete_podcast`, `duplicate_podcast`
- `create_episode`, `update_episode`, `delete_episode`, `retry_episode`, `transition_episode_state`
- `cancel_task`, `retry_task`
- `create_scheduled_task`, `update_scheduled_task`, `delete_scheduled_task`
- `update_security_incident`
- `login_success`, `login_failed`, `logout`, `password_change`
- `export_audit_logs`

**See detailed specs for**:
- Complete Pydantic schemas (16 schemas, 400+ lines)
- AuditLogService with filtering (500+ lines)
- CSVExportService implementation (300+ lines)
- SecurityIncidentService (400+ lines)
- Endpoint implementations (1,000+ lines)
- Test specifications (25 tests with CSV export coverage)

---

## Phase 5: Analytics (DEV06)

### Quick Overview

**Backend** (`DD-F005-Admin-Phase5-Step1-Analytics-Backend.md` - 2,674 lines):
- 12 API endpoints (overview + 11 specialized analytics)
- 25+ Pydantic schemas with validation
- Time series analysis with day/week/month grouping
- Redis caching (5-60 minute TTLs)
- Custom report generation
- 60 unit tests with TDD plan

**Frontend** (`DD-F005-Admin-Phase5-Step2-Analytics-Frontend.md` - 3,035 lines):
- 5 main dashboard views
- 7 chart components using Recharts
- 8 custom utility components
- 6 custom hooks for API integration
- Export functionality (CSV/JSON)
- 38 unit tests with TDD plan

### Key Endpoints

**Overview**:
1. **GET** `/api/v1/admin/analytics/overview` - System-wide dashboard

**User Analytics**:
2. **GET** `/api/v1/admin/analytics/user-growth` - User registration trends
3. **GET** `/api/v1/admin/analytics/user-engagement` - DAU/WAU/MAU metrics
4. **GET** `/api/v1/admin/analytics/top-users` - Most active users

**Content Analytics**:
5. **GET** `/api/v1/admin/analytics/podcast-trends` - Podcast creation trends
6. **GET** `/api/v1/admin/analytics/episode-statistics` - Episode success rates
7. **GET** `/api/v1/admin/analytics/popular-podcasts` - Top performing podcasts
8. **GET** `/api/v1/admin/analytics/episode-status-breakdown` - Status distribution

**Resource Analytics**:
9. **GET** `/api/v1/admin/analytics/rss-source-analytics` - RSS feed health
10. **GET** `/api/v1/admin/analytics/caster-analytics` - Caster usage statistics
11. **GET** `/api/v1/admin/analytics/content-area-analytics` - Content area trends

**Custom Reports**:
12. **POST** `/api/v1/admin/analytics/custom-report` - Generate custom report

### Critical Implementation Details

- **Time Series Analysis**: AnalyticsService computes day/week/month aggregations
- **Redis Caching**: CacheService with 5-60 minute TTLs based on data volatility
  - Overview: 5 minutes
  - Growth metrics: 10 minutes
  - Historical data: 60 minutes
- **No New Tables**: Uses existing database tables with optimized queries
- **Custom Reports**: Flexible parameters (metric_type, date_range, group_by)
- **Export Formats**: CSV and JSON for all endpoints

### Cache Strategy

```python
# Cache keys
"analytics:overview"                  # 5 min TTL
"analytics:user_growth:{days}"        # 10 min TTL
"analytics:podcast_trends:{days}"     # 10 min TTL
"analytics:custom:{hash}"             # 30 min TTL
```

### Metrics Calculated

**System Metrics**:
- Total users, podcasts, episodes
- Active users (today, week, month)
- System health indicators

**Growth Metrics**:
- Users added (day/week/month)
- Growth percentages
- Cumulative totals

**Health Metrics**:
- Episode success rate
- Average generation time
- Pending task count

**User Engagement**:
- DAU, WAU, MAU
- Retention rates
- Top users by activity

**Content Performance**:
- Episode completion rates
- Popular podcasts
- Status breakdowns

**Resource Utilization**:
- RSS feed success rates
- Caster usage frequency
- Content area distribution

**See detailed specs for**:
- Complete Pydantic schemas (25+ schemas, 500+ lines)
- AnalyticsService with time series computation (800+ lines)
- CacheService with Redis (200+ lines)
- ReportService for custom reports (300+ lines)
- Endpoint implementations (1,500+ lines)
- Test specifications (60 tests covering all metrics)
- Frontend chart components (7 components, 1,000+ lines)
- Custom hooks (6 hooks, 600+ lines)

---

## Shared Implementation Standards

### All Developers Must Follow

**TDD Discipline**:
1. ✅ Write ALL tests FIRST (RED phase)
2. ✅ Implement to pass tests (GREEN phase)
3. ✅ Refactor for quality (REFACTOR phase)
4. ❌ No skipped tests
5. ❌ No TODO comments in implementation code
6. ❌ No placeholder functions

**Security Requirements**:
- ✅ All admin endpoints use `require_admin` dependency
- ✅ JWT authentication enforced
- ✅ Input validation with Pydantic v2
- ✅ No SQL injection (SQLAlchemy ORM only)
- ✅ No sensitive data in logs (mask passwords, tokens, API keys)
- ✅ Audit logging for ALL operations

**Code Quality**:
- ✅ Type hints on all functions
- ✅ Docstrings on all public methods (Google style)
- ✅ Structured logging with structlog
- ✅ Prometheus metrics where applicable
- ✅ Pass linting: ruff, black, mypy
- ✅ 80%+ test coverage

**Observability Standards**:

```python
# Structured logging pattern
import structlog
logger = structlog.get_logger()

# Success logging
logger.info(
    "operation_success",
    operation="create_podcast",
    resource_id=podcast.id,
    admin_id=admin.id,
    duration_ms=duration
)

# Error logging
logger.error(
    "operation_error",
    operation="update_episode",
    resource_id=episode_id,
    error=str(e),
    error_type=type(e).__name__,
    admin_id=admin.id
)
```

**Prometheus Metrics Pattern**:

```python
from prometheus_client import Counter, Histogram

# Define metrics
admin_operations = Counter(
    "admin_operations_total",
    "Total admin operations",
    ["operation_type", "success"]
)

admin_response_time = Histogram(
    "admin_response_seconds",
    "Admin endpoint response time",
    ["endpoint"]
)

# Use metrics
@admin_response_time.labels(endpoint="create_podcast").time()
async def create_podcast(...):
    try:
        # Implementation
        admin_operations.labels(operation_type="create_podcast", success="true").inc()
        return result
    except Exception as e:
        admin_operations.labels(operation_type="create_podcast", success="false").inc()
        raise
```

---

## Database Indexes Summary

**Phase 1 Indexes** (Dashboard - already implemented):
```sql
CREATE INDEX idx_audit_logs_created_at_desc
    ON audit_logs(created_at DESC);

CREATE INDEX idx_task_queue_status_created_at
    ON task_queue(status, created_at DESC);

CREATE INDEX idx_episodes_status_created_at
    ON episodes(status, created_at DESC);

CREATE INDEX idx_podcasts_status_archived
    ON podcasts(status, archived_at)
    WHERE archived_at IS NULL;
```

**No Additional Indexes Required for Phases 2-5**:
- Existing indexes on primary keys, foreign keys, and status fields are sufficient
- Analytics queries use these indexes effectively
- If performance issues arise, add indexes based on actual query patterns

---

## Common Implementation Patterns

### 1. Audit Logging Pattern

**Every admin operation MUST create an audit log entry:**

```python
from app.models.audit_log import AuditLog
from datetime import datetime

# After successful operation
session.add(AuditLog(
    user_id=admin.id,
    action_type="create_podcast",     # Action identifier
    resource_type="podcast",           # Resource type
    resource_id=podcast.id,            # Resource ID
    details={                          # Optional context
        "title": podcast.title,
        "status": podcast.status
    },
    ip_address=request.client.host,   # From FastAPI request
    created_at=datetime.utcnow()
))
await session.commit()
```

**Standard Action Types**:
- `create_{resource}`, `update_{resource}`, `delete_{resource}`
- `duplicate_{resource}`, `archive_{resource}`
- `transition_{resource}_state`, `retry_{resource}`
- `export_audit_logs`, `update_security_incident`

### 2. Soft Delete Pattern

**Use `archived_at` instead of hard deletes:**

```python
from datetime import datetime

# Soft delete
resource.archived_at = datetime.utcnow()

# Query non-archived only
query = select(Podcast).where(Podcast.archived_at.is_(None))

# Include archived
query = select(Podcast)  # No filter

# Cascade soft delete (optional)
if cascade:
    episodes = await session.execute(
        select(Episode).where(Episode.podcast_id == podcast.id)
    )
    for episode in episodes.scalars():
        episode.archived_at = datetime.utcnow()
```

### 3. Bulk Operations Pattern

**Handle multiple resources efficiently:**

```python
from sqlalchemy import update

# Bulk update
result = await session.execute(
    update(Podcast)
    .where(Podcast.id.in_(podcast_ids))
    .values(status="archived", archived_at=datetime.utcnow())
)

# Return count
return {
    "success": True,
    "updated": result.rowcount,
    "ids": podcast_ids
}

# Audit log for bulk operations
session.add(AuditLog(
    user_id=admin.id,
    action_type="bulk_archive_podcasts",
    resource_type="podcast",
    resource_id=None,  # Bulk operation
    details={"ids": podcast_ids, "count": result.rowcount}
))
```

### 4. CSV Export Pattern

**All list endpoints should support CSV export:**

```python
from app.services.admin.csv_export_service import CSVExportService
from fastapi.responses import Response

@router.get("/admin/audit-logs/export")
async def export_audit_logs(
    format: str = Query("csv", regex="^(csv)$"),
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):
    csv_service = CSVExportService()
    csv_content = await csv_service.export_audit_logs(
        filters=filters,
        session=session
    )

    filename = f"audit-logs-{datetime.now().strftime('%Y-%m-%d')}.csv"

    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        }
    )
```

### 5. Error Handling Pattern

**Consistent error responses:**

```python
from fastapi import HTTPException, status

# Not found
if not podcast:
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Podcast with id {podcast_id} not found"
    )

# Forbidden
if not admin.is_superuser:
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Superuser access required"
    )

# Validation error
if not validate_segment_mix(podcast.segment_mix):
    raise HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        detail="Invalid segment mix configuration"
    )

# Generic error
try:
    # Operation
except Exception as e:
    logger.error("operation_failed", error=str(e))
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Internal server error"
    )
```

### 6. Pagination Pattern

**Consistent pagination for list endpoints:**

```python
from app.schemas.pagination import PaginatedResponse

@router.get("/admin/podcasts", response_model=PaginatedResponse[PodcastResponse])
async def list_podcasts(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_db)
):
    # Calculate offset
    offset = (page - 1) * page_size

    # Get total count
    count_query = select(func.count(Podcast.id))
    total_result = await session.execute(count_query)
    total = total_result.scalar()

    # Get page data
    query = select(Podcast).offset(offset).limit(page_size)
    result = await session.execute(query)
    items = result.scalars().all()

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        pages=(total + page_size - 1) // page_size
    )
```

### 7. Filter Pattern

**Flexible filtering for list endpoints:**

```python
from sqlalchemy import and_, or_

@router.get("/admin/episodes")
async def list_episodes(
    podcast_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    session: AsyncSession = Depends(get_db)
):
    # Build filters
    filters = []

    if podcast_id:
        filters.append(Episode.podcast_id == podcast_id)

    if status:
        filters.append(Episode.status == status)

    if date_from:
        filters.append(Episode.episode_date >= date_from)

    if date_to:
        filters.append(Episode.episode_date <= date_to)

    # Apply filters
    query = select(Episode)
    if filters:
        query = query.where(and_(*filters))

    result = await session.execute(query)
    return result.scalars().all()
```

---

## Testing Patterns

### Unit Test Structure

**Comprehensive test coverage with AAA pattern:**

```python
import pytest
from httpx import AsyncClient
from app.models.user import User
from app.models.podcast import Podcast

class TestPodcastAdmin:
    """Unit tests for podcast admin operations"""

    @pytest.mark.asyncio
    async def test_create_podcast_success(
        self,
        client: AsyncClient,
        admin_user: User,
        admin_token: str,
        db_session
    ):
        """Should create podcast with valid data"""
        # Arrange
        payload = {
            "title": "Test Podcast",
            "description": "Test description",
            "language": "en",
            "status": "active"
        }

        # Act
        response = await client.post(
            "/api/v1/admin/podcasts",
            json=payload,
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        # Assert
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Test Podcast"
        assert data["status"] == "active"

        # Verify database
        podcast = await db_session.get(Podcast, data["id"])
        assert podcast is not None
        assert podcast.title == "Test Podcast"

    @pytest.mark.asyncio
    async def test_create_podcast_requires_admin(
        self,
        client: AsyncClient,
        regular_user: User,
        regular_token: str
    ):
        """Should reject non-admin users"""
        # Arrange
        payload = {"title": "Test", "description": "Test", "language": "en"}

        # Act
        response = await client.post(
            "/api/v1/admin/podcasts",
            json=payload,
            headers={"Authorization": f"Bearer {regular_token}"}
        )

        # Assert
        assert response.status_code == 403
        assert "admin" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_create_podcast_validation_error(
        self,
        client: AsyncClient,
        admin_token: str
    ):
        """Should reject invalid segment mix"""
        # Arrange
        payload = {
            "title": "Test",
            "description": "Test",
            "language": "en",
            "segment_mix": {
                "total_duration_minutes": 15,
                "segments": {
                    # Missing required intro
                    "outro": {"included": True, "estimated_minutes": 1}
                }
            }
        }

        # Act
        response = await client.post(
            "/api/v1/admin/podcasts",
            json=payload,
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        # Assert
        assert response.status_code == 422
        assert "intro" in response.json()["detail"].lower()
```

### Integration Test Structure

**Test complete workflows:**

```python
@pytest.mark.asyncio
async def test_podcast_lifecycle_workflow(
    client: AsyncClient,
    admin_token: str,
    db_session
):
    """Test complete podcast CRUD lifecycle"""

    # Step 1: Create podcast
    create_response = await client.post(
        "/api/v1/admin/podcasts",
        json={
            "title": "Lifecycle Test",
            "description": "Test",
            "language": "en"
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert create_response.status_code == 201
    podcast_id = create_response.json()["id"]

    # Step 2: Update podcast
    update_response = await client.put(
        f"/api/v1/admin/podcasts/{podcast_id}",
        json={"title": "Updated Title"},
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert update_response.status_code == 200
    assert update_response.json()["title"] == "Updated Title"

    # Step 3: Duplicate podcast
    duplicate_response = await client.post(
        f"/api/v1/admin/podcasts/{podcast_id}/duplicate",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert duplicate_response.status_code == 201
    assert " (Copy)" in duplicate_response.json()["title"]

    # Step 4: Archive original
    delete_response = await client.delete(
        f"/api/v1/admin/podcasts/{podcast_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert delete_response.status_code == 200

    # Step 5: Verify audit logs
    audit_response = await client.get(
        "/api/v1/admin/audit-logs",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    audit_logs = audit_response.json()["items"]
    assert any(log["action_type"] == "create_podcast" for log in audit_logs)
    assert any(log["action_type"] == "update_podcast" for log in audit_logs)
    assert any(log["action_type"] == "duplicate_podcast" for log in audit_logs)
    assert any(log["action_type"] == "delete_podcast" for log in audit_logs)
```

### Frontend Test Structure

**React component testing with React Testing Library:**

```typescript
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { PodcastList } from './PodcastList';

describe('PodcastList', () => {
  it('renders podcast list', async () => {
    // Arrange
    const mockDataProvider = {
      getList: jest.fn().mockResolvedValue({
        data: [
          { id: 1, title: 'Podcast 1', status: 'active' },
          { id: 2, title: 'Podcast 2', status: 'archived' }
        ],
        total: 2
      })
    };

    // Act
    render(<PodcastList dataProvider={mockDataProvider} />);

    // Assert
    await waitFor(() => {
      expect(screen.getByText('Podcast 1')).toBeInTheDocument();
      expect(screen.getByText('Podcast 2')).toBeInTheDocument();
    });
  });

  it('handles duplicate action', async () => {
    // Arrange
    const mockDataProvider = {
      getList: jest.fn().mockResolvedValue({
        data: [{ id: 1, title: 'Test Podcast', status: 'active' }],
        total: 1
      }),
      create: jest.fn().mockResolvedValue({
        data: { id: 2, title: 'Test Podcast (Copy)', status: 'active' }
      })
    };

    render(<PodcastList dataProvider={mockDataProvider} />);

    // Act
    await waitFor(() => {
      expect(screen.getByText('Test Podcast')).toBeInTheDocument();
    });

    const duplicateButton = screen.getByLabelText('Duplicate');
    await userEvent.click(duplicateButton);

    // Assert
    await waitFor(() => {
      expect(mockDataProvider.create).toHaveBeenCalledWith(
        'podcasts/1/duplicate',
        expect.any(Object)
      );
    });
  });
});
```

---

## React-Admin Frontend Patterns

### List Component Pattern

**Standard list with filters and bulk actions:**

```typescript
import {
  List,
  Datagrid,
  TextField,
  DateField,
  EditButton,
  DeleteButton,
  BulkDeleteButton,
  BulkActionButtons
} from 'react-admin';

const podcastFilters = [
  <TextInput source="title" label="Search" alwaysOn />,
  <SelectInput source="status" choices={[
    { id: 'active', name: 'Active' },
    { id: 'archived', name: 'Archived' }
  ]} />
];

const PodcastBulkActions = () => (
  <BulkActionButtons>
    <BulkDeleteButton label="Archive Selected" />
  </BulkActionButtons>
);

export const PodcastList: React.FC = () => {
  return (
    <List filters={podcastFilters}>
      <Datagrid
        rowClick="show"
        bulkActionButtons={<PodcastBulkActions />}
      >
        <TextField source="id" />
        <TextField source="title" />
        <TextField source="status" />
        <DateField source="created_at" />
        <EditButton />
        <DeleteButton />
      </Datagrid>
    </List>
  );
};
```

### Edit Component Pattern

**Edit form with validation:**

```typescript
import {
  Edit,
  SimpleForm,
  TextInput,
  SelectInput,
  required,
  SaveButton
} from 'react-admin';

export const PodcastEdit: React.FC = () => {
  return (
    <Edit>
      <SimpleForm>
        <TextInput source="title" validate={required()} />
        <TextInput source="description" multiline rows={4} />
        <SelectInput
          source="status"
          choices={[
            { id: 'active', name: 'Active' },
            { id: 'archived', name: 'Archived' }
          ]}
          validate={required()}
        />
        <SaveButton />
      </SimpleForm>
    </Edit>
  );
};
```

### Custom Action Button Pattern

**Button for custom actions:**

```typescript
import { Button, useDataProvider, useNotify, useRefresh } from 'react-admin';
import { useState } from 'react';

interface DuplicateButtonProps {
  record: any;
}

export const DuplicateButton: React.FC<DuplicateButtonProps> = ({ record }) => {
  const dataProvider = useDataProvider();
  const notify = useNotify();
  const refresh = useRefresh();
  const [loading, setLoading] = useState(false);

  const handleDuplicate = async () => {
    try {
      setLoading(true);
      await dataProvider.create(`podcasts/${record.id}/duplicate`, {
        data: {}
      });
      notify('Podcast duplicated successfully', { type: 'success' });
      refresh();
    } catch (error: any) {
      notify(`Error: ${error.message}`, { type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  return (
    <Button
      label="Duplicate"
      onClick={handleDuplicate}
      disabled={loading}
    />
  );
};
```

### Real-Time Polling Pattern

**Poll for updates (Task Queue):**

```typescript
import { useEffect, useState } from 'react';
import { useDataProvider } from 'react-admin';

export const TaskQueueList: React.FC = () => {
  const dataProvider = useDataProvider();
  const [tasks, setTasks] = useState([]);

  useEffect(() => {
    const fetchTasks = async () => {
      const { data } = await dataProvider.getList('task-queue', {
        pagination: { page: 1, perPage: 20 },
        sort: { field: 'created_at', order: 'DESC' },
        filter: {}
      });
      setTasks(data);
    };

    // Initial fetch
    fetchTasks();

    // Poll every 5 seconds
    const interval = setInterval(fetchTasks, 5000);

    return () => clearInterval(interval);
  }, [dataProvider]);

  return (
    <List>
      <Datagrid data={tasks}>
        <TextField source="id" />
        <TextField source="task_type" />
        <TextField source="status" />
        <ProgressField source="progress_percent" />
      </Datagrid>
    </List>
  );
};
```

---

## File Organization

### Backend Structure

```
backend/app/
├── api/v1/admin/
│   ├── __init__.py
│   ├── dashboard.py              # DEV01 - Dashboard
│   ├── podcasts.py               # DEV02 - Podcasts CRUD
│   ├── episodes.py               # DEV03 - Episodes CRUD
│   ├── task_queue.py             # DEV04 - Task Queue
│   ├── scheduled_tasks.py        # DEV04 - Scheduled Tasks
│   ├── audit_logs.py             # DEV05 - Audit Logs
│   ├── security_incidents.py     # DEV05 - Security Incidents
│   └── analytics.py              # DEV06 - Analytics
│
├── schemas/admin/
│   ├── __init__.py
│   ├── dashboard.py              # DEV01 schemas
│   ├── podcast_admin.py          # DEV02 schemas
│   ├── episode_admin.py          # DEV03 schemas
│   ├── task_queue.py             # DEV04 schemas
│   ├── audit.py                  # DEV05 schemas
│   └── analytics.py              # DEV06 schemas
│
├── services/admin/
│   ├── __init__.py
│   ├── dashboard_service.py      # DEV01 service
│   ├── podcast_admin_service.py  # DEV02 service
│   ├── episode_admin_service.py  # DEV03 service
│   ├── task_queue_service.py     # DEV04 service
│   ├── csv_export_service.py     # DEV05 service
│   ├── analytics_service.py      # DEV06 service
│   ├── cache_service.py          # DEV06 Redis caching
│   └── report_service.py         # DEV06 custom reports
│
└── tests/
    ├── unit/api/admin/
    │   ├── test_dashboard.py         # DEV01 tests
    │   ├── test_podcasts.py          # DEV02 tests (20)
    │   ├── test_episodes.py          # DEV03 tests (25)
    │   ├── test_task_queue.py        # DEV04 tests (30)
    │   ├── test_audit_logs.py        # DEV05 tests (25)
    │   └── test_analytics.py         # DEV06 tests (60)
    │
    └── integration/admin/
        ├── test_podcast_workflows.py # DEV02 integration
        ├── test_episode_workflows.py # DEV03 integration
        ├── test_task_workflows.py    # DEV04 integration
        ├── test_audit_workflows.py   # DEV05 integration
        └── test_analytics_workflows.py # DEV06 integration
```

### Frontend Structure

```
frontend/src/admin/
├── App.tsx                       # Main admin app
├── dataProvider.ts               # API client
├── authProvider.ts               # Authentication
│
├── resources/
│   ├── dashboard/                # DEV01
│   │   ├── Dashboard.tsx
│   │   └── index.ts
│   │
│   ├── podcasts/                 # DEV02
│   │   ├── PodcastList.tsx
│   │   ├── PodcastEdit.tsx
│   │   ├── PodcastCreate.tsx
│   │   ├── PodcastShow.tsx
│   │   ├── DuplicateButton.tsx
│   │   └── index.ts
│   │
│   ├── episodes/                 # DEV03
│   │   ├── EpisodeList.tsx
│   │   ├── EpisodeEdit.tsx
│   │   ├── EpisodeCreate.tsx
│   │   ├── EpisodeShow.tsx
│   │   ├── StateTransitionButton.tsx
│   │   ├── RetryButton.tsx
│   │   └── index.ts
│   │
│   ├── taskQueue/                # DEV04
│   │   ├── TaskQueueList.tsx
│   │   ├── TaskQueueShow.tsx
│   │   ├── TaskProgressBar.tsx
│   │   └── index.ts
│   │
│   ├── scheduledTasks/           # DEV04
│   │   ├── ScheduledTaskList.tsx
│   │   ├── ScheduledTaskEdit.tsx
│   │   ├── ScheduledTaskCreate.tsx
│   │   ├── CronValidator.tsx
│   │   ├── TestButton.tsx
│   │   └── index.ts
│   │
│   ├── auditLogs/                # DEV05
│   │   ├── AuditLogList.tsx
│   │   ├── AuditLogShow.tsx
│   │   ├── ExportButton.tsx
│   │   └── index.ts
│   │
│   ├── securityIncidents/        # DEV05
│   │   ├── SecurityIncidentList.tsx
│   │   ├── SecurityIncidentShow.tsx
│   │   ├── SecurityIncidentEdit.tsx
│   │   └── index.ts
│   │
│   └── analytics/                # DEV06
│       ├── OverviewDashboard.tsx
│       ├── UserGrowthView.tsx
│       ├── EngagementMetricsView.tsx
│       ├── EpisodeStatisticsView.tsx
│       ├── CustomReportsView.tsx
│       ├── charts/
│       │   ├── UserGrowthChart.tsx
│       │   ├── PodcastTrendChart.tsx
│       │   ├── EpisodeTrendChart.tsx
│       │   ├── StatusBreakdownChart.tsx
│       │   ├── CasterUsageChart.tsx
│       │   └── ContentAreaChart.tsx
│       ├── components/
│       │   ├── MetricCard.tsx
│       │   ├── HealthMetricCard.tsx
│       │   ├── TimeRangeSelector.tsx
│       │   ├── ChartWrapper.tsx
│       │   ├── ExportButton.tsx
│       │   ├── RecentActivityFeed.tsx
│       │   ├── TopUsersTable.tsx
│       │   └── PopularPodcastsTable.tsx
│       ├── hooks/
│       │   ├── useAnalyticsOverview.ts
│       │   ├── useUserGrowth.ts
│       │   ├── useUserEngagement.ts
│       │   ├── usePodcastTrends.ts
│       │   ├── useEpisodeStatistics.ts
│       │   └── useCustomReport.ts
│       └── index.ts
│
└── tests/
    ├── resources/
    │   ├── podcasts/
    │   │   ├── PodcastList.test.tsx
    │   │   ├── PodcastEdit.test.tsx
    │   │   └── DuplicateButton.test.tsx
    │   │
    │   ├── episodes/
    │   │   ├── EpisodeList.test.tsx
    │   │   └── StateTransitionButton.test.tsx
    │   │
    │   ├── taskQueue/
    │   │   ├── TaskQueueList.test.tsx
    │   │   └── TaskProgressBar.test.tsx
    │   │
    │   ├── auditLogs/
    │   │   ├── AuditLogList.test.tsx
    │   │   └── ExportButton.test.tsx
    │   │
    │   └── analytics/
    │       ├── OverviewDashboard.test.tsx
    │       ├── UserGrowthChart.test.tsx
    │       └── MetricCard.test.tsx
    │
    └── integration/
        ├── podcast-workflows.test.tsx
        ├── episode-workflows.test.tsx
        ├── task-workflows.test.tsx
        └── analytics-workflows.test.tsx
```

---

## Timeline & Milestones

### Week 1-2: Parallel Implementation (All Developers)

**All 6 developers work simultaneously on their assigned modules:**

| Developer | Module | Duration | Deliverables |
|-----------|--------|----------|--------------|
| DEV02 | Podcasts CRUD | 2 weeks | 6 endpoints, 4 components, 35 tests |
| DEV03 | Episodes CRUD | 2 weeks | 7 endpoints, 4 components, 40 tests |
| DEV04 | Task Queue | 2 weeks | 10 endpoints, 6 components, 50 tests |
| DEV05 | Audit/Security | 2 weeks | 5 endpoints, 5 components, 45 tests |
| DEV06 | Analytics | 2 weeks | 12 endpoints, 9 components, 98 tests |

**Daily Activities**:
- Run own tests, fix issues
- Commit to feature branches
- Communicate via shared channel
- Minimal cross-team dependencies

**End of Week 2 Checkpoint**:
- ✅ All tests passing (80%+ coverage)
- ✅ Linting passes (ruff, black, mypy, eslint)
- ✅ Manual testing successful
- ✅ No TODOs in implementation
- ✅ Ready for code review

### Week 3: Code Reviews (All Developers)

**Self-Review Process**:
1. Each developer runs their code review prompt
2. Generate comprehensive review report
3. Fix identified issues (critical → high → medium)
4. Re-test after all fixes
5. Update documentation if needed

**Code Review Prompts**:
- `DD-F005-Admin-DEV02-Code-Review-Prompt.md`
- `DD-F005-Admin-DEV03-Code-Review-Prompt.md`
- `DD-F005-Admin-DEV04-Code-Review-Prompt.md`
- `DD-F005-Admin-DEV05-Code-Review-Prompt.md`
- `DD-F005-Admin-DEV06-Code-Review-Prompt.md`

**Review Focus Areas**:
- Security vulnerabilities
- Performance bottlenecks
- Code quality issues
- Test coverage gaps
- Documentation completeness

**End of Week 3 Checkpoint**:
- ✅ All code review issues resolved
- ✅ Tests still passing after fixes
- ✅ Documentation updated
- ✅ Ready for integration

### Week 4: Integration (DD-F006)

**Integration Agent Activities**:
1. Merge all feature branches
2. Resolve conflicts (if any)
3. Run full test suite (268+ tests)
4. End-to-end testing across modules
5. Performance testing with realistic data
6. Security scanning
7. Final deployment preparation

**Integration Testing**:
- Cross-module workflows (e.g., create podcast → generate episode → view analytics)
- Concurrent user scenarios
- Load testing (100+ concurrent admins)
- Data integrity verification
- Audit log completeness

**End of Week 4 Checkpoint**:
- ✅ All 268+ tests passing
- ✅ End-to-end workflows validated
- ✅ Performance benchmarks met
- ✅ Security scan passed
- ✅ Ready for deployment

---

## Success Criteria Summary

### Per Developer (Weeks 1-3)

**Implementation Quality**:
- ✅ All assigned endpoints implemented and working
- ✅ All assigned components implemented and rendering
- ✅ All tests passing with 80%+ coverage
- ✅ Linting passes (ruff, black, mypy, eslint, prettier)
- ✅ Manual testing successful for all features

**Code Quality**:
- ✅ No TODO comments in implementation code
- ✅ No placeholder implementations or stub functions
- ✅ Type hints on all Python functions
- ✅ Docstrings on all public methods
- ✅ Consistent naming conventions

**Security**:
- ✅ All endpoints use `require_admin` dependency
- ✅ Input validation with Pydantic
- ✅ No SQL injection vulnerabilities
- ✅ No sensitive data in logs
- ✅ Audit logging on ALL operations

**Observability**:
- ✅ Structured logging with structlog
- ✅ Prometheus metrics implemented
- ✅ Error logs include context
- ✅ All operations tracked

**Documentation**:
- ✅ Code well-documented
- ✅ API endpoints documented
- ✅ Component usage documented
- ✅ Tests documented

### Overall Project (Week 4)

**Integration Success**:
- ✅ All 40 backend endpoints working
- ✅ All 28 frontend components rendering
- ✅ 160 backend tests passing
- ✅ 108 frontend tests passing
- ✅ Total: 268+ tests passing

**Quality Metrics**:
- ✅ Backend coverage: 80%+
- ✅ Frontend coverage: 80%+
- ✅ No critical security issues
- ✅ Performance benchmarks met:
  - API response time: <500ms (p95)
  - Dashboard load time: <2s
  - Analytics queries: <3s (cached)

**Deployment Readiness**:
- ✅ All feature flags configured
- ✅ Database migrations tested
- ✅ Rollback procedures documented
- ✅ Monitoring configured
- ✅ Documentation complete

---

## Risk Mitigation

### Common Risks and Solutions

**Risk 1: Developer Delays**
- **Mitigation**: Parallel development with minimal dependencies
- **Fallback**: Other developers can assist with blocked modules

**Risk 2: Integration Conflicts**
- **Mitigation**: Shared standards, common patterns, frequent communication
- **Fallback**: Integration agent resolves conflicts in Week 4

**Risk 3: Test Coverage Gaps**
- **Mitigation**: TDD enforcement, coverage checks in CI
- **Fallback**: Add missing tests during code review phase

**Risk 4: Performance Issues**
- **Mitigation**: Redis caching, database indexes, pagination
- **Fallback**: Performance tuning in Week 4 integration phase

**Risk 5: Security Vulnerabilities**
- **Mitigation**: Security requirements in all phases, code review focus
- **Fallback**: Security audit and fixes in Week 3

---

## References

### Design Documents

**Phase-Specific Detailed Documents**:
- `DD-F005-Admin-Phase2-Step1-Podcasts-Backend.md` (3,835 lines)
- `DD-F005-Admin-Phase2-Step2-Podcasts-Frontend.md` (2,648 lines)
- `DD-F005-Admin-Phase2-Step3-Episodes-Backend.md` (3,312 lines)
- `DD-F005-Admin-Phase2-Step4-Episodes-Frontend.md` (2,835 lines)
- `DD-F005-Admin-Phase3-Step1-TaskQueue-Backend.md` (3,186 lines)
- `DD-F005-Admin-Phase3-Step2-TaskQueue-Frontend.md` (2,903 lines)
- `DD-F005-Admin-Phase4-Step1-AuditSecurity-Backend.md` (3,518 lines)
- `DD-F005-Admin-Phase4-Step2-AuditSecurity-Frontend.md` (3,094 lines)
- `DD-F005-Admin-Phase5-Step1-Analytics-Backend.md` (2,674 lines)
- `DD-F005-Admin-Phase5-Step2-Analytics-Frontend.md` (3,035 lines)

**Implementation Prompts**:
- `DD-F005-Admin-DEV02-Implementation-Prompt.md`
- `DD-F005-Admin-DEV03-Implementation-Prompt.md`
- `DD-F005-Admin-DEV04-Implementation-Prompt.md`
- `DD-F005-Admin-DEV05-Implementation-Prompt.md`
- `DD-F005-Admin-DEV06-Implementation-Prompt.md`

**Guidelines and Standards**:
- `DD-F005-Admin-AI-DEV-Guidelines.md` - AI developer roles and responsibilities
- `CLAUDE.md` - TDD requirements, quality standards, project conventions
- `docs/db_datamodel.md` - Database schema reference

---

**End of Technical Specifications Summary**

**Next Steps**:
1. Developers read this summary for quick reference
2. Developers read their detailed design documents for complete specifications
3. Developers read their implementation prompts for execution workflow
4. Developers begin implementation following TDD discipline
5. Communication via shared channel for questions and coordination

**Total Documentation**: 31,040+ lines of comprehensive specifications ready for implementation.
