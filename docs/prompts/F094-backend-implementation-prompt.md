# F094 Backend Implementation Prompt

**Feature**: Usage History View - Backend API
**Design Document**: `docs/design/DD-F094-Usage-History.md`
**Workflow**: A (Full Pipeline)

---

## Context

You are implementing the backend API for the F094 Usage History feature. This feature allows users to view their complete usage history including minute purchases, consumption, and grants.

**Read these documents before starting:**
1. `docs/design/DD-F094-Usage-History.md` - Complete design specification
2. `CLAUDE.md` - Project guidelines and conventions
3. `docs/AI_DEVELOPMENT_GUIDELINE.md` - Development workflow

---

## Implementation Requirements

### 1. Files to Create

#### 1.1 Pydantic Schemas
**File:** `backend/app/schemas/usage.py`

Create schemas for:
- `UsageEventMetadata` - Optional metadata fields
- `UsageHistoryEvent` - Single event in timeline
- `ThisMonthSummary` - This month's stats
- `ExpiringSoonSummary` - Expiring package info
- `UsageSummary` - Combined summary
- `UsagePagination` - Pagination info
- `UsageHistoryResponse` - Complete API response

See design document Section 5.2 for exact field definitions.

#### 1.2 Service Layer
**File:** `backend/app/services/usage_history_service.py`

Create `UsageHistoryService` class with methods:

```python
class UsageHistoryService:
    """Service for retrieving usage history with running balance."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_usage_history(
        self,
        user_id: int,
        types: list[str] | None = None,
        from_date: datetime | None = None,
        to_date: datetime | None = None,
        cursor: str | None = None,
        limit: int = 50
    ) -> UsageHistoryResponse:
        """
        Get paginated usage history with running balance.

        Args:
            user_id: Current user ID
            types: Filter by event types (optional)
            from_date: Start date filter (optional)
            to_date: End date filter (optional)
            cursor: Pagination cursor (usage_record_id)
            limit: Items per page (max 100)

        Returns:
            UsageHistoryResponse with events, summary, and pagination
        """
        pass

    async def get_summary(self, user_id: int) -> UsageSummary:
        """Get usage summary (this month stats + expiring soon)."""
        pass

    async def _get_this_month_stats(self, user_id: int) -> ThisMonthSummary:
        """Calculate this month's episodes generated and minutes used."""
        pass

    async def _get_expiring_soon(self, user_id: int) -> ExpiringSoonSummary | None:
        """Get soonest expiring package within 30 days."""
        pass

    async def _calculate_running_balances(
        self,
        user_id: int,
        event_ids: list[int]
    ) -> dict[int, int]:
        """
        Calculate historical running balance for each event.

        Uses window function to sum all minutes up to each event.
        """
        pass

    async def _build_event_description(
        self,
        record: UsageRecord
    ) -> tuple[str, UsageEventMetadata | None]:
        """Build human-readable description and metadata for an event."""
        pass
```

#### 1.3 API Endpoint
**File:** `backend/app/api/v1/usage.py`

```python
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from datetime import datetime

from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.user import User
from app.schemas.usage import UsageHistoryResponse
from app.services.usage_history_service import UsageHistoryService

router = APIRouter(prefix="/usage", tags=["Usage"])

@router.get("/history", response_model=UsageHistoryResponse)
async def get_usage_history(
    types: Optional[list[str]] = Query(None, description="Filter by event types"),
    from_date: Optional[datetime] = Query(None, description="Start date filter"),
    to_date: Optional[datetime] = Query(None, description="End date filter"),
    cursor: Optional[str] = Query(None, description="Pagination cursor"),
    limit: int = Query(50, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UsageHistoryResponse:
    """
    Get paginated usage history for the current user.

    Returns all usage events (purchases, consumption, grants) with:
    - Running balance after each event
    - Summary of this month's activity
    - Info about expiring minutes
    - Cursor-based pagination for infinite scroll
    """
    service = UsageHistoryService(db)
    return await service.get_usage_history(
        user_id=current_user.user_id,
        types=types,
        from_date=from_date,
        to_date=to_date,
        cursor=cursor,
        limit=limit,
    )
```

#### 1.4 Register Router
**File:** `backend/app/api/v1/__init__.py`

Add the usage router to the API:
```python
from app.api.v1.usage import router as usage_router

# In the router list
api_router.include_router(usage_router)
```

### 2. Key Implementation Details

#### 2.1 Running Balance Calculation

The running balance must be calculated historically - showing what the balance was AT THE TIME of each event, not the current balance.

Use SQL window function:
```sql
SELECT
    ur.usage_record_id,
    ur.record_type,
    ur.minutes,
    ur.created_at,
    SUM(ur2.minutes) as balance_after
FROM usage_records ur
JOIN usage_records ur2
    ON ur2.user_id = ur.user_id
    AND (ur2.created_at < ur.created_at
         OR (ur2.created_at = ur.created_at AND ur2.usage_record_id <= ur.usage_record_id))
WHERE ur.user_id = :user_id
GROUP BY ur.usage_record_id
ORDER BY ur.created_at DESC, ur.usage_record_id DESC
```

Or with SQLAlchemy:
```python
from sqlalchemy import func, and_, or_

# Window function approach
balance_window = func.sum(UsageRecord.minutes).over(
    partition_by=UsageRecord.user_id,
    order_by=[UsageRecord.created_at, UsageRecord.usage_record_id]
)
```

#### 2.2 Event Type Mapping

Map `record_type` from `usage_records` to API event types:
- `monthly_quota` → `monthly_quota`
- `purchase` → `purchase`
- `consumption` → `consumption`
- `expired` → `expired`
- `manual_grant` → `manual_grant`

#### 2.3 Description Building

Build human-readable descriptions:

| Type | Description Template |
|------|---------------------|
| `monthly_quota` | "{tier} tier monthly allocation" |
| `purchase` | From `usage_records.description` or "Minute package" |
| `consumption` | "Episode: {episode.title}" (join with episodes table) |
| `expired` | "Unused minutes expired" |
| `manual_grant` | From `usage_records.description` or "Admin credit" |

#### 2.4 This Month Stats

Get the user's current billing period from subscription:
```python
# Get billing period
subscription = await db.execute(
    select(Subscription).where(Subscription.user_id == user_id)
)
period_start = subscription.current_period_start
period_end = subscription.current_period_end

# Count episodes and sum consumption in period
stats = await db.execute(
    select(
        func.count().filter(UsageRecord.record_type == 'consumption'),
        func.abs(func.sum(UsageRecord.minutes).filter(
            UsageRecord.record_type == 'consumption'
        ))
    ).where(
        UsageRecord.user_id == user_id,
        UsageRecord.created_at >= period_start,
        UsageRecord.created_at < period_end
    )
)
```

#### 2.5 Expiring Soon Detection

Find the package expiring soonest within 30 days with remaining balance:
```python
# Get purchases with expiration within 30 days
thirty_days = datetime.utcnow() + timedelta(days=30)

# Subquery for consumed amounts
consumed_subq = (
    select(
        ConsumptionRecord.source_usage_record_id,
        func.sum(ConsumptionRecord.minutes).label('consumed')
    )
    .group_by(ConsumptionRecord.source_usage_record_id)
    .subquery()
)

# Main query
expiring = await db.execute(
    select(UsageRecord, consumed_subq.c.consumed)
    .outerjoin(consumed_subq, UsageRecord.usage_record_id == consumed_subq.c.source_usage_record_id)
    .where(
        UsageRecord.user_id == user_id,
        UsageRecord.record_type.in_(['purchase', 'manual_grant']),
        UsageRecord.expires_at.isnot(None),
        UsageRecord.expires_at > datetime.utcnow(),
        UsageRecord.expires_at <= thirty_days
    )
    .order_by(UsageRecord.expires_at)
)
```

#### 2.6 Cursor-Based Pagination

Use `usage_record_id` as cursor:
```python
if cursor:
    cursor_id = int(cursor)
    query = query.where(UsageRecord.usage_record_id < cursor_id)

# Check has_more
results = await db.execute(query.limit(limit + 1))
events = results.all()

has_more = len(events) > limit
if has_more:
    events = events[:limit]

next_cursor = str(events[-1].usage_record_id) if has_more else None
```

### 3. Test Requirements

#### 3.1 Unit Tests
**File:** `backend/tests/unit/services/test_usage_history_service.py`

Test cases:
- `test_get_usage_history_returns_events_in_descending_order`
- `test_get_usage_history_calculates_running_balance_correctly`
- `test_get_usage_history_filters_by_type`
- `test_get_usage_history_filters_by_date_range`
- `test_get_usage_history_pagination_with_cursor`
- `test_get_usage_history_empty_history`
- `test_get_summary_this_month_stats`
- `test_get_summary_expiring_soon_found`
- `test_get_summary_expiring_soon_none_expiring`
- `test_build_event_description_for_all_types`

#### 3.2 Integration Tests
**File:** `backend/tests/integration/api/test_usage_history_api.py`

Test cases:
- `test_get_usage_history_requires_authentication`
- `test_get_usage_history_returns_200_with_valid_response`
- `test_get_usage_history_type_filter`
- `test_get_usage_history_date_filter`
- `test_get_usage_history_pagination_flow`
- `test_get_usage_history_includes_summary`

### 4. TDD Workflow

Follow RED-GREEN-REFACTOR:

1. **RED**: Write failing tests first
2. **GREEN**: Implement minimal code to pass
3. **REFACTOR**: Clean up while keeping tests green

Start with unit tests for the service, then integration tests for the API.

### 5. Code Quality Requirements

- Type hints on all functions
- Docstrings on all public methods
- No hardcoded values (use constants)
- Async/await for all database operations
- Proper error handling with HTTPException
- 85%+ test coverage

### 6. Definition of Done

- [ ] All schemas created in `backend/app/schemas/usage.py`
- [ ] UsageHistoryService implemented with all methods
- [ ] API endpoint registered and working
- [ ] All unit tests passing
- [ ] All integration tests passing
- [ ] Test coverage >= 85%
- [ ] `ruff check backend/` passes
- [ ] `mypy backend/` passes
- [ ] API documented in OpenAPI (auto-generated)

---

## Output Requirements

When implementation is complete, generate:
1. **Implementation Report**: `docs/reports/F094-backend-implementation-report.md`
   - List of files created/modified
   - Test coverage summary
   - Any design decisions or deviations
   - Known limitations

---

**Important Reminders:**
- Read the design document thoroughly before starting
- Follow TDD - write tests BEFORE implementation
- Use existing patterns from similar endpoints (e.g., `billing.py`)
- Do not modify database schema (no migrations needed)
- Keep running balance calculation efficient (use window functions)
