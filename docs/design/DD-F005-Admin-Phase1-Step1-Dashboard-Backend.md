# DD-F005 Admin Phase 1 Step 1: Dashboard Backend

**Document ID**: `DD-F005-Admin-Phase1-Step1-Dashboard-Backend`
**Feature**: Admin Dashboard Backend API
**Phase**: 1 (Dashboard)
**Step**: 1 (Backend)
**Developer**: DEV01
**Created**: 2025-11-07
**Status**: APPROVED

---

## 1. Overview

### Purpose
Provide backend API endpoints for the Admin Dashboard homepage, enabling administrators to monitor system health, view recent activity, execute quick actions, and analyze trends through structured data endpoints.

### Scope
- Dashboard statistics API (active podcasts, task queue, users, episodes)
- Recent activity feed (last 20 audit log entries)
- Quick actions API (launch RSS fetch, classification, view failed tasks, security alerts)
- Analytics endpoints for charts (episode trends, task breakdown, user growth)
- Database indexes for performance optimization

### Out of Scope
- Frontend implementation (covered in Phase1-Step2-Dashboard-Frontend)
- Real-time WebSocket/SSE (using polling instead)
- Redis caching layer (out of scope)
- Advanced filtering beyond basic date ranges

---

## 2. Goals

### Primary Goals
1. **System Overview**: Single API endpoint returning all dashboard stats
2. **Activity Monitoring**: Recent activity feed with pagination
3. **Quick Actions**: Administrative task triggers via API
4. **Trend Analysis**: Time-series data for charts
5. **Performance**: Sub-200ms response time for dashboard stats

### Success Criteria
- ✅ Dashboard stats endpoint returns data in <200ms
- ✅ Recent activity feed supports pagination (20 items per page)
- ✅ Quick actions execute and return within 3 seconds
- ✅ Chart data endpoints support date range filtering
- ✅ 25+ backend tests passing with 80%+ coverage
- ✅ All queries optimized with proper indexes

---

## 3. Database Schema Validation

### Existing Tables (No Changes Required)

**podcasts**:
```sql
-- Already exists with columns:
id, user_id, title, description, language, status, created_at, updated_at, archived_at
-- No migrations needed
```

**users**:
```sql
-- Already exists with columns:
id, email, first_name, last_name, is_active, is_superuser, created_at
-- No migrations needed
```

**episodes**:
```sql
-- Already exists with columns:
id, podcast_id, status, episode_date, created_at, updated_at
-- Status values: pending, generating_content, generating_topics, writing_script,
--                generating_audio, processing_audio, concatenating_audio, completed, failed
-- No migrations needed
```

**task_queue**:
```sql
-- Already exists with columns:
id, task_type, status, priority, payload, error_message, created_at, updated_at
-- Status values: pending, running, completed, failed, cancelled
-- No migrations needed
```

**audit_logs**:
```sql
-- Already exists with columns:
id, user_id, action_type, resource_type, resource_id, details, ip_address, created_at
-- No migrations needed
```

### New Indexes Required

**Performance Optimization Indexes**:

```sql
-- Index for recent activity feed (Phase 1)
CREATE INDEX IF NOT EXISTS idx_audit_logs_created_at_desc
ON audit_logs(created_at DESC);

-- Index for task queue status filtering
CREATE INDEX IF NOT EXISTS idx_task_queue_status_created_at
ON task_queue(status, created_at DESC);

-- Index for episode status filtering
CREATE INDEX IF NOT EXISTS idx_episodes_status_created_at
ON episodes(status, created_at DESC);

-- Index for podcast active status
CREATE INDEX IF NOT EXISTS idx_podcasts_status_archived
ON podcasts(status, archived_at)
WHERE archived_at IS NULL;
```

**Migration File**: `alembic/versions/2025_11_07_xxxx_add_dashboard_indexes.py`

---

## 4. Test-Driven Development (TDD)

### Test File Structure

**Unit Tests**: `tests/unit/api/admin/test_dashboard.py`
**Integration Tests**: `tests/integration/admin/test_dashboard_api.py`

### Test Plan (25 Tests Total)

#### Dashboard Stats Endpoint (8 tests)
```python
# tests/unit/api/admin/test_dashboard.py

class TestDashboardStats:
    """Unit tests for GET /admin/dashboard/stats"""

    @pytest.mark.asyncio
    async def test_get_dashboard_stats_success(self, admin_user, db_session):
        """Should return all dashboard statistics"""

    @pytest.mark.asyncio
    async def test_get_dashboard_stats_active_podcasts_count(self, admin_user, db_session):
        """Should count only non-archived podcasts"""

    @pytest.mark.asyncio
    async def test_get_dashboard_stats_task_queue_breakdown(self, admin_user, db_session):
        """Should return task counts by status"""

    @pytest.mark.asyncio
    async def test_get_dashboard_stats_user_counts(self, admin_user, db_session):
        """Should return total and active user counts"""

    @pytest.mark.asyncio
    async def test_get_dashboard_stats_episode_counts(self, admin_user, db_session):
        """Should return episodes by status"""

    @pytest.mark.asyncio
    async def test_get_dashboard_stats_requires_admin(self, regular_user, db_session):
        """Should reject non-admin users with 403"""

    @pytest.mark.asyncio
    async def test_get_dashboard_stats_unauthenticated(self, db_session):
        """Should reject unauthenticated requests with 401"""

    @pytest.mark.asyncio
    async def test_get_dashboard_stats_performance(self, admin_user, db_session):
        """Should return within 200ms with 1000 records"""
```

#### Recent Activity Feed (6 tests)
```python
class TestRecentActivityFeed:
    """Unit tests for GET /admin/dashboard/activity"""

    @pytest.mark.asyncio
    async def test_get_recent_activity_success(self, admin_user, db_session):
        """Should return last 20 audit log entries"""

    @pytest.mark.asyncio
    async def test_get_recent_activity_pagination(self, admin_user, db_session):
        """Should support limit and offset parameters"""

    @pytest.mark.asyncio
    async def test_get_recent_activity_ordering(self, admin_user, db_session):
        """Should order by created_at DESC"""

    @pytest.mark.asyncio
    async def test_get_recent_activity_includes_user_info(self, admin_user, db_session):
        """Should include user email and name"""

    @pytest.mark.asyncio
    async def test_get_recent_activity_requires_admin(self, regular_user, db_session):
        """Should reject non-admin users with 403"""

    @pytest.mark.asyncio
    async def test_get_recent_activity_empty_list(self, admin_user, db_session):
        """Should return empty list when no audit logs exist"""
```

#### Quick Actions (7 tests)
```python
class TestQuickActions:
    """Unit tests for POST /admin/dashboard/actions/*"""

    @pytest.mark.asyncio
    async def test_launch_rss_fetch_success(self, admin_user, db_session):
        """Should enqueue RSS fetch task"""

    @pytest.mark.asyncio
    async def test_launch_classification_success(self, admin_user, db_session):
        """Should enqueue classification task"""

    @pytest.mark.asyncio
    async def test_quick_action_creates_audit_log(self, admin_user, db_session):
        """Should log action in audit_logs table"""

    @pytest.mark.asyncio
    async def test_quick_action_returns_task_id(self, admin_user, db_session):
        """Should return task_queue ID for tracking"""

    @pytest.mark.asyncio
    async def test_quick_action_requires_admin(self, regular_user, db_session):
        """Should reject non-admin users with 403"""

    @pytest.mark.asyncio
    async def test_quick_action_duplicate_prevention(self, admin_user, db_session):
        """Should prevent duplicate running tasks"""

    @pytest.mark.asyncio
    async def test_quick_action_error_handling(self, admin_user, db_session):
        """Should handle task creation failures gracefully"""
```

#### Chart Data Endpoints (4 tests)
```python
class TestChartData:
    """Unit tests for chart data endpoints"""

    @pytest.mark.asyncio
    async def test_get_episode_trends_success(self, admin_user, db_session):
        """Should return episode counts by date"""

    @pytest.mark.asyncio
    async def test_get_task_breakdown_success(self, admin_user, db_session):
        """Should return task counts by status"""

    @pytest.mark.asyncio
    async def test_get_user_growth_success(self, admin_user, db_session):
        """Should return user registration trends"""

    @pytest.mark.asyncio
    async def test_chart_data_date_range_filtering(self, admin_user, db_session):
        """Should filter data by date range parameters"""
```

---

## 5. Implementation Design

### API Endpoints

#### 5.1 Dashboard Stats
```python
@router.get("/admin/dashboard/stats")
async def get_dashboard_stats(
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> DashboardStatsResponse:
    """
    Get dashboard statistics overview.

    Returns:
        - active_podcasts: Count of non-archived podcasts
        - total_users: Total user count
        - active_users: Users with is_active=true
        - task_queue_stats: {pending, running, completed, failed}
        - episode_stats: {pending, running, completed, failed}
        - recent_activity_count: Last 24h audit log entries

    Performance Target: <200ms
    """
```

**Response Schema**:
```python
class DashboardStatsResponse(BaseModel):
    active_podcasts: int
    total_users: int
    active_users: int
    task_queue_stats: TaskQueueStats
    episode_stats: EpisodeStats
    recent_activity_count: int

class TaskQueueStats(BaseModel):
    pending: int
    running: int
    completed: int
    failed: int

class EpisodeStats(BaseModel):
    pending: int
    generating: int  # Sum of all generating_* states
    completed: int
    failed: int
```

**Implementation**:
```python
async def get_dashboard_stats(
    admin: User,
    session: AsyncSession
) -> DashboardStatsResponse:
    # Parallel queries for performance
    active_podcasts_query = select(func.count(Podcast.id)).where(
        Podcast.archived_at.is_(None)
    )

    total_users_query = select(func.count(User.id))

    active_users_query = select(func.count(User.id)).where(
        User.is_active == True
    )

    task_queue_query = select(
        TaskQueue.status,
        func.count(TaskQueue.id)
    ).group_by(TaskQueue.status)

    episode_query = select(
        Episode.status,
        func.count(Episode.id)
    ).group_by(Episode.status)

    recent_activity_query = select(func.count(AuditLog.id)).where(
        AuditLog.created_at >= datetime.utcnow() - timedelta(days=1)
    )

    # Execute all queries in parallel
    results = await asyncio.gather(
        session.scalar(active_podcasts_query),
        session.scalar(total_users_query),
        session.scalar(active_users_query),
        session.execute(task_queue_query),
        session.execute(episode_query),
        session.scalar(recent_activity_query)
    )

    # Process task queue stats
    task_stats = {row.status: row.count for row in results[3]}

    # Process episode stats
    episode_stats_raw = {row.status: row.count for row in results[4]}

    # Aggregate generating states
    generating_count = sum(
        count for status, count in episode_stats_raw.items()
        if status.startswith("generating_")
    )

    return DashboardStatsResponse(
        active_podcasts=results[0],
        total_users=results[1],
        active_users=results[2],
        task_queue_stats=TaskQueueStats(
            pending=task_stats.get("pending", 0),
            running=task_stats.get("running", 0),
            completed=task_stats.get("completed", 0),
            failed=task_stats.get("failed", 0)
        ),
        episode_stats=EpisodeStats(
            pending=episode_stats_raw.get("pending", 0),
            generating=generating_count,
            completed=episode_stats_raw.get("completed", 0),
            failed=episode_stats_raw.get("failed", 0)
        ),
        recent_activity_count=results[5]
    )
```

#### 5.2 Recent Activity Feed
```python
@router.get("/admin/dashboard/activity")
async def get_recent_activity(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> RecentActivityResponse:
    """
    Get recent audit log entries with pagination.

    Args:
        limit: Number of entries to return (1-100, default 20)
        offset: Number of entries to skip (default 0)

    Returns:
        List of audit log entries with user information
    """
```

**Response Schema**:
```python
class ActivityEntry(BaseModel):
    id: int
    user_email: str
    user_name: str
    action_type: str
    resource_type: str
    resource_id: Optional[int]
    details: Optional[dict]
    ip_address: Optional[str]
    created_at: datetime

class RecentActivityResponse(BaseModel):
    activities: list[ActivityEntry]
    total: int
    limit: int
    offset: int
```

**Implementation**:
```python
async def get_recent_activity(
    limit: int,
    offset: int,
    admin: User,
    session: AsyncSession
) -> RecentActivityResponse:
    # Query with JOIN to get user information
    query = (
        select(
            AuditLog.id,
            AuditLog.action_type,
            AuditLog.resource_type,
            AuditLog.resource_id,
            AuditLog.details,
            AuditLog.ip_address,
            AuditLog.created_at,
            User.email,
            User.first_name,
            User.last_name
        )
        .join(User, AuditLog.user_id == User.id)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
        .offset(offset)
    )

    result = await session.execute(query)
    rows = result.all()

    # Get total count
    count_query = select(func.count(AuditLog.id))
    total = await session.scalar(count_query)

    activities = [
        ActivityEntry(
            id=row.id,
            user_email=row.email,
            user_name=f"{row.first_name} {row.last_name}",
            action_type=row.action_type,
            resource_type=row.resource_type,
            resource_id=row.resource_id,
            details=row.details,
            ip_address=row.ip_address,
            created_at=row.created_at
        )
        for row in rows
    ]

    return RecentActivityResponse(
        activities=activities,
        total=total,
        limit=limit,
        offset=offset
    )
```

#### 5.3 Quick Actions
```python
@router.post("/admin/dashboard/actions/launch-rss-fetch")
async def launch_rss_fetch(
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> QuickActionResponse:
    """Launch RSS fetch task for all sources."""

@router.post("/admin/dashboard/actions/launch-classification")
async def launch_classification(
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> QuickActionResponse:
    """Launch article classification task."""
```

**Response Schema**:
```python
class QuickActionResponse(BaseModel):
    success: bool
    task_id: Optional[int]
    message: str
```

**Implementation**:
```python
async def launch_rss_fetch(
    admin: User,
    session: AsyncSession
) -> QuickActionResponse:
    # Check for existing running task
    existing_query = select(TaskQueue).where(
        TaskQueue.task_type == "rss_fetch",
        TaskQueue.status.in_(["pending", "running"])
    )
    existing_task = await session.scalar(existing_query)

    if existing_task:
        return QuickActionResponse(
            success=False,
            task_id=existing_task.id,
            message="RSS fetch task already running"
        )

    # Create new task
    task = TaskQueue(
        task_type="rss_fetch",
        status="pending",
        priority=5,  # High priority for manual triggers
        payload={"triggered_by": "admin", "admin_id": admin.id}
    )
    session.add(task)
    await session.flush()

    # Create audit log
    audit_log = AuditLog(
        user_id=admin.id,
        action_type="launch_rss_fetch",
        resource_type="task_queue",
        resource_id=task.id,
        details={"task_type": "rss_fetch"},
        ip_address=None  # Set from request context in real implementation
    )
    session.add(audit_log)
    await session.commit()

    logger.info(
        "rss_fetch_launched",
        task_id=task.id,
        admin_id=admin.id,
        admin_email=admin.email
    )

    return QuickActionResponse(
        success=True,
        task_id=task.id,
        message="RSS fetch task launched successfully"
    )
```

#### 5.4 Chart Data Endpoints

**Episode Trends**:
```python
@router.get("/admin/dashboard/charts/episode-trends")
async def get_episode_trends(
    days: int = Query(30, ge=1, le=90),
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> EpisodeTrendsResponse:
    """
    Get episode creation trends over time.

    Args:
        days: Number of days to include (1-90, default 30)

    Returns:
        Daily episode counts grouped by status
    """
```

**Response Schema**:
```python
class EpisodeTrendData(BaseModel):
    date: str  # YYYY-MM-DD
    completed: int
    failed: int
    pending: int

class EpisodeTrendsResponse(BaseModel):
    data: list[EpisodeTrendData]
```

**Implementation**:
```python
async def get_episode_trends(
    days: int,
    admin: User,
    session: AsyncSession
) -> EpisodeTrendsResponse:
    start_date = datetime.utcnow().date() - timedelta(days=days)

    query = (
        select(
            func.date(Episode.created_at).label("date"),
            Episode.status,
            func.count(Episode.id).label("count")
        )
        .where(Episode.created_at >= start_date)
        .group_by(func.date(Episode.created_at), Episode.status)
        .order_by(func.date(Episode.created_at))
    )

    result = await session.execute(query)
    rows = result.all()

    # Group by date
    date_map = {}
    for row in rows:
        date_str = row.date.strftime("%Y-%m-%d")
        if date_str not in date_map:
            date_map[date_str] = {"completed": 0, "failed": 0, "pending": 0}

        if row.status == "completed":
            date_map[date_str]["completed"] = row.count
        elif row.status == "failed":
            date_map[date_str]["failed"] = row.count
        elif row.status == "pending":
            date_map[date_str]["pending"] = row.count

    # Convert to list and fill missing dates
    data = []
    current_date = start_date
    end_date = datetime.utcnow().date()

    while current_date <= end_date:
        date_str = current_date.strftime("%Y-%m-%d")
        data.append(
            EpisodeTrendData(
                date=date_str,
                completed=date_map.get(date_str, {}).get("completed", 0),
                failed=date_map.get(date_str, {}).get("failed", 0),
                pending=date_map.get(date_str, {}).get("pending", 0)
            )
        )
        current_date += timedelta(days=1)

    return EpisodeTrendsResponse(data=data)
```

**Task Breakdown**:
```python
@router.get("/admin/dashboard/charts/task-breakdown")
async def get_task_breakdown(
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> TaskBreakdownResponse:
    """Get task queue breakdown by status (for pie chart)."""
```

**User Growth**:
```python
@router.get("/admin/dashboard/charts/user-growth")
async def get_user_growth(
    days: int = Query(30, ge=1, le=90),
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> UserGrowthResponse:
    """Get user registration trends over time."""
```

---

## 6. API Changes

### New Router
**File**: `backend/app/api/v1/admin/dashboard.py`

**Endpoints**:
1. `GET /admin/dashboard/stats` - Dashboard statistics overview
2. `GET /admin/dashboard/activity` - Recent activity feed with pagination
3. `POST /admin/dashboard/actions/launch-rss-fetch` - Launch RSS fetch task
4. `POST /admin/dashboard/actions/launch-classification` - Launch classification task
5. `GET /admin/dashboard/charts/episode-trends` - Episode trends data
6. `GET /admin/dashboard/charts/task-breakdown` - Task queue breakdown
7. `GET /admin/dashboard/charts/user-growth` - User registration trends

**Integration**: Add to main API router in `backend/app/api/v1/__init__.py`

---

## 7. Data Structures & Schemas

### Pydantic Models

**File**: `backend/app/schemas/admin/dashboard.py`

```python
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

# Dashboard Stats
class TaskQueueStats(BaseModel):
    pending: int
    running: int
    completed: int
    failed: int

class EpisodeStats(BaseModel):
    pending: int
    generating: int
    completed: int
    failed: int

class DashboardStatsResponse(BaseModel):
    active_podcasts: int
    total_users: int
    active_users: int
    task_queue_stats: TaskQueueStats
    episode_stats: EpisodeStats
    recent_activity_count: int

# Recent Activity
class ActivityEntry(BaseModel):
    id: int
    user_email: str
    user_name: str
    action_type: str
    resource_type: str
    resource_id: Optional[int]
    details: Optional[dict]
    ip_address: Optional[str]
    created_at: datetime

class RecentActivityResponse(BaseModel):
    activities: list[ActivityEntry]
    total: int
    limit: int
    offset: int

# Quick Actions
class QuickActionResponse(BaseModel):
    success: bool
    task_id: Optional[int]
    message: str

# Chart Data
class EpisodeTrendData(BaseModel):
    date: str  # YYYY-MM-DD format
    completed: int
    failed: int
    pending: int

class EpisodeTrendsResponse(BaseModel):
    data: list[EpisodeTrendData]

class TaskBreakdownData(BaseModel):
    status: str
    count: int

class TaskBreakdownResponse(BaseModel):
    data: list[TaskBreakdownData]

class UserGrowthData(BaseModel):
    date: str  # YYYY-MM-DD format
    new_users: int
    total_users: int

class UserGrowthResponse(BaseModel):
    data: list[UserGrowthData]
```

---

## 8. Observability

### Structured Logging

```python
import structlog

logger = structlog.get_logger()

# Dashboard stats endpoint
logger.info(
    "dashboard_stats_requested",
    admin_id=admin.id,
    admin_email=admin.email,
    response_time_ms=elapsed_ms
)

# Quick action launched
logger.info(
    "quick_action_executed",
    action_type="launch_rss_fetch",
    admin_id=admin.id,
    task_id=task.id
)

# Error handling
logger.error(
    "dashboard_stats_error",
    admin_id=admin.id,
    error=str(e),
    traceback=traceback.format_exc()
)
```

### Prometheus Metrics

```python
from prometheus_client import Counter, Histogram

# Dashboard endpoint metrics
dashboard_requests = Counter(
    "admin_dashboard_requests_total",
    "Total admin dashboard requests",
    ["endpoint", "admin_id"]
)

dashboard_response_time = Histogram(
    "admin_dashboard_response_seconds",
    "Dashboard endpoint response time",
    ["endpoint"]
)

# Quick action metrics
quick_actions_total = Counter(
    "admin_quick_actions_total",
    "Total quick actions executed",
    ["action_type", "success"]
)

# Usage
dashboard_requests.labels(endpoint="stats", admin_id=admin.id).inc()
with dashboard_response_time.labels(endpoint="stats").time():
    result = await get_dashboard_stats(admin, session)
```

---

## 9. AI Development Considerations

### TDD Workflow

**Phase 1: Write Tests (RED)**
```python
# Write all 25 tests first
# Expected: All tests fail initially
pytest tests/unit/api/admin/test_dashboard.py -v
# Output: 25 failed, 0 passed
```

**Phase 2: Implement (GREEN)**
```python
# Implement endpoints one by one
# Run tests frequently
pytest tests/unit/api/admin/test_dashboard.py::TestDashboardStats -v
# Output: 8 passed, 0 failed

pytest tests/unit/api/admin/test_dashboard.py::TestRecentActivityFeed -v
# Output: 6 passed, 0 failed
```

**Phase 3: Refactor (REFACTOR)**
```python
# Optimize queries, improve code quality
# Tests should still pass
pytest tests/unit/api/admin/test_dashboard.py -v --cov=backend.app.api.v1.admin.dashboard
# Output: 25 passed, 0 failed, Coverage: 85%
```

### Common Pitfalls

1. **Don't optimize prematurely**: Write working code first, optimize later
2. **Don't skip error handling**: Test all failure scenarios
3. **Don't forget audit logging**: Log all admin actions
4. **Don't ignore performance**: Dashboard must be fast (<200ms)
5. **Don't hardcode limits**: Use configuration for pagination limits

---

## 10. Dependencies

### Python Packages (Already Installed)
- `fastapi` - Web framework
- `sqlalchemy[asyncio]` - Database ORM
- `pydantic` - Data validation
- `structlog` - Structured logging
- `prometheus-client` - Metrics
- `pytest` - Testing framework
- `pytest-asyncio` - Async test support

### Internal Dependencies
- `app.auth.user_manager.require_admin` - Admin authorization
- `app.core.database.get_db` - Database session
- `app.models.*` - Database models

### No New External Dependencies Required

---

## 11. Risk Assessment

### Technical Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Slow dashboard queries (>200ms) | Medium | High | Add indexes, use parallel queries, implement caching if needed |
| Concurrent quick actions | Medium | Medium | Check for existing running tasks before creating new ones |
| Activity feed pagination performance | Low | Medium | Use indexed queries, limit max page size |
| Chart data large result sets | Low | Medium | Implement date range limits (max 90 days) |

### Security Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Unauthorized access | Low | High | Use require_admin dependency on all endpoints |
| SQL injection | Low | High | Use SQLAlchemy ORM, no raw queries |
| Audit log tampering | Low | High | Audit logs are append-only, no delete endpoint |

---

## 12. Testing Plan

### Unit Tests (25 tests)
- Dashboard stats: 8 tests
- Recent activity: 6 tests
- Quick actions: 7 tests
- Chart data: 4 tests

### Integration Tests (5 tests)
```python
# tests/integration/admin/test_dashboard_api.py

@pytest.mark.asyncio
async def test_dashboard_full_workflow(client, admin_token):
    """Test complete dashboard workflow"""
    # 1. Get dashboard stats
    # 2. Launch RSS fetch
    # 3. Verify task created
    # 4. Check activity feed
    # 5. Verify audit log entry
```

### Performance Tests
```python
@pytest.mark.asyncio
@pytest.mark.performance
async def test_dashboard_stats_performance_1000_records(db_session):
    """Dashboard stats should return in <200ms with 1000 records"""
    # Create 1000 test records
    # Measure query time
    # Assert < 200ms
```

### Coverage Target
- Overall: 80%+
- Critical paths: 100%
- Error handling: 100%

---

## 13. Alternatives Considered

### Alternative 1: WebSocket/SSE for Real-time Updates
**Pros**: True real-time updates, no polling overhead
**Cons**: More complex implementation, requires connection management
**Decision**: Use polling (simpler, sufficient for admin dashboard)

### Alternative 2: Redis Caching Layer
**Pros**: Faster dashboard stats responses
**Cons**: Added complexity, cache invalidation logic
**Decision**: Not needed initially, optimize queries with indexes first

### Alternative 3: GraphQL Instead of REST
**Pros**: Flexible data fetching, single endpoint
**Cons**: Different paradigm, learning curve, React-Admin uses REST
**Decision**: Stick with REST for consistency

---

## 14. Living Documentation

### Update Requirements

**When to Update This Document**:
- Adding new dashboard endpoints
- Changing response schemas
- Modifying query logic
- Adding new indexes
- Changing performance targets

**Related Documents to Update**:
- `docs/design/DD-F005-Admin-AI-DEV-Guidelines.md` - If developer responsibilities change
- `docs/api-design.md` - Add new endpoint documentation
- `CLAUDE.md` - If new architectural patterns introduced

---

## 15. Implementation Checklist

### Database (1 hour)
- [ ] Create migration for dashboard indexes
- [ ] Test migration up/down
- [ ] Verify index creation in development DB

### Backend Implementation (4 hours)
- [ ] Create `app/schemas/admin/dashboard.py` with all Pydantic models
- [ ] Create `app/api/v1/admin/dashboard.py` router
- [ ] Implement GET `/admin/dashboard/stats` endpoint
- [ ] Implement GET `/admin/dashboard/activity` endpoint
- [ ] Implement POST `/admin/dashboard/actions/launch-rss-fetch` endpoint
- [ ] Implement POST `/admin/dashboard/actions/launch-classification` endpoint
- [ ] Implement GET `/admin/dashboard/charts/episode-trends` endpoint
- [ ] Implement GET `/admin/dashboard/charts/task-breakdown` endpoint
- [ ] Implement GET `/admin/dashboard/charts/user-growth` endpoint
- [ ] Add router to main API

### Testing (3 hours)
- [ ] Write 8 tests for dashboard stats
- [ ] Write 6 tests for recent activity
- [ ] Write 7 tests for quick actions
- [ ] Write 4 tests for chart data
- [ ] Write 5 integration tests
- [ ] Run all tests: `pytest tests/unit/api/admin/test_dashboard.py -v`
- [ ] Verify 80%+ coverage: `pytest --cov=backend.app.api.v1.admin.dashboard --cov-report=term-missing`

### Observability (1 hour)
- [ ] Add structured logging to all endpoints
- [ ] Add Prometheus metrics
- [ ] Test metrics endpoint: `curl http://localhost:8000/metrics | grep admin_dashboard`

### Quality Checks (1 hour)
- [ ] Run linting: `ruff check backend/`
- [ ] Run formatting: `black backend/`
- [ ] Run type checking: `mypy backend/`
- [ ] Verify no TODO comments in implementation
- [ ] Verify all functions have type hints
- [ ] Verify all public methods have docstrings

### Performance Validation (30 minutes)
- [ ] Test dashboard stats with 1000 records
- [ ] Verify response time <200ms
- [ ] Check query execution plans
- [ ] Verify indexes are being used

---

## 16. Appendix

### A. Example Requests/Responses

**Dashboard Stats**:
```bash
curl -X GET "http://localhost:8000/api/v1/admin/dashboard/stats" \
  -H "Authorization: Bearer <admin_token>"
```

Response:
```json
{
  "active_podcasts": 15,
  "total_users": 142,
  "active_users": 138,
  "task_queue_stats": {
    "pending": 5,
    "running": 2,
    "completed": 1247,
    "failed": 8
  },
  "episode_stats": {
    "pending": 3,
    "generating": 2,
    "completed": 456,
    "failed": 12
  },
  "recent_activity_count": 87
}
```

**Recent Activity**:
```bash
curl -X GET "http://localhost:8000/api/v1/admin/dashboard/activity?limit=5&offset=0" \
  -H "Authorization: Bearer <admin_token>"
```

Response:
```json
{
  "activities": [
    {
      "id": 1234,
      "user_email": "admin@example.com",
      "user_name": "John Admin",
      "action_type": "launch_rss_fetch",
      "resource_type": "task_queue",
      "resource_id": 567,
      "details": {"task_type": "rss_fetch"},
      "ip_address": "192.168.1.100",
      "created_at": "2025-11-07T10:30:00Z"
    }
  ],
  "total": 87,
  "limit": 5,
  "offset": 0
}
```

**Launch RSS Fetch**:
```bash
curl -X POST "http://localhost:8000/api/v1/admin/dashboard/actions/launch-rss-fetch" \
  -H "Authorization: Bearer <admin_token>"
```

Response:
```json
{
  "success": true,
  "task_id": 789,
  "message": "RSS fetch task launched successfully"
}
```

### B. Database Query Examples

**Dashboard Stats Query**:
```sql
-- Active podcasts count
SELECT COUNT(*) FROM podcasts WHERE archived_at IS NULL;

-- Task queue breakdown
SELECT status, COUNT(*)
FROM task_queue
GROUP BY status;

-- Recent activity count (last 24h)
SELECT COUNT(*)
FROM audit_logs
WHERE created_at >= NOW() - INTERVAL '1 day';
```

### C. Performance Benchmarks

| Endpoint | Target | Actual (1000 records) | Status |
|----------|--------|----------------------|--------|
| Dashboard stats | <200ms | TBD | ⏳ Pending |
| Recent activity | <100ms | TBD | ⏳ Pending |
| Quick actions | <3s | TBD | ⏳ Pending |
| Chart data | <500ms | TBD | ⏳ Pending |

---

**End of Backend Design Document**
