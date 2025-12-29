# Implementation Prompt: F100 - Admin Feedback Dashboard Integration

**Feature ID**: F100
**Design Document**: `docs/design/DD-F100-Admin-Feedback-Dashboard.md`
**Target Agent**: AI Developer Agent (Backend + Frontend)
**Created**: 2025-12-29
**Workflow**: Workflow B - Fast Track (Phase 2: Implementation)

---

## AI Development Strategy Context

This implementation follows **Workflow B (Fast Track)** since:
- No database schema changes
- Additive API changes only (backward-compatible)
- Low complexity (Risk Score: 4)

**Reference Agent Prompts**:
- Backend: `docs/prompts/agents/04_BACKEND_IMPLEMENTATION_AGENT.md`
- Frontend: `docs/prompts/agents/05_FRONTEND_IMPLEMENTATION_AGENT.md`

---

## Mission

Implement the Admin Feedback Dashboard Integration feature which adds:
1. **Feedback stats to dashboard API** - Add `feedbackStats` field to `/api/v1/admin/dashboard/stats`
2. **Dashboard feedback card** - Display actionable feedback count in SystemStatusCards
3. **Sidebar badge** - Show numeric badge on Feedback menu item

---

## Pre-Implementation Checklist

Before starting, verify you have read:
- [ ] Design document: `docs/design/DD-F100-Admin-Feedback-Dashboard.md`
- [ ] `CLAUDE.md` (PodForger coding guidelines)
- [ ] Existing dashboard implementation: `backend/app/api/v1/admin/dashboard.py`
- [ ] Existing dashboard UI: `frontend/src/admin/resources/dashboard/SystemStatusCards.tsx`
- [ ] Existing sidebar: `frontend/src/admin/components/CustomLayout.tsx`

---

## Implementation Tasks

### Phase 1: Backend Implementation

#### Task 1.1: Add FeedbackStats Schema

**File**: `backend/app/schemas/admin/dashboard.py`

**Add after existing schemas**:
```python
class FeedbackStats(BaseModel):
    """Feedback submission statistics for dashboard."""

    new: int = Field(..., description="Count of feedback with status='new'")
    in_review: int = Field(..., description="Count of feedback with status='in_review'")
    total: int = Field(..., description="Total feedback submissions")
    actionable_count: int = Field(
        ...,
        description="Sum of new + in_review (for dashboard display)"
    )

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel
    )
```

**Update DashboardStatsResponse**:
```python
class DashboardStatsResponse(BaseModel):
    # ... existing fields ...
    feedback_stats: FeedbackStats = Field(..., description="Feedback submission statistics")
    # ... rest of class ...
```

#### Task 1.2: Add Feedback Query to Dashboard Endpoint

**File**: `backend/app/api/v1/admin/dashboard.py`

**Add import**:
```python
from app.models.feedback_submission import FeedbackSubmission
from app.schemas.admin.dashboard import FeedbackStats
```

**Modify `get_dashboard_stats()` function**:

1. Add feedback query to parallel execution:
```python
# Add after episode_query definition
feedback_stats_query = select(
    FeedbackSubmission.status,
    func.count(FeedbackSubmission.feedback_id).label("count")
).group_by(FeedbackSubmission.status)
```

2. Add to `asyncio.gather()`:
```python
results = await asyncio.gather(
    session.scalar(active_podcasts_query),
    session.scalar(total_users_query),
    session.scalar(active_users_query),
    session.execute(task_queue_query),
    session.execute(episode_query),
    session.scalar(recent_activity_query),
    session.execute(feedback_stats_query),  # NEW
)
```

3. Process feedback stats after episode stats:
```python
# Process feedback stats
feedback_raw = {row.status: row.count for row in results[6]}
feedback_stats = FeedbackStats(
    new=feedback_raw.get("new", 0),
    in_review=feedback_raw.get("in_review", 0),
    total=sum(feedback_raw.values()),
    actionable_count=feedback_raw.get("new", 0) + feedback_raw.get("in_review", 0),
)
```

4. Add to response:
```python
return DashboardStatsResponse(
    active_podcasts=results[0] or 0,
    total_users=results[1] or 0,
    active_users=results[2] or 0,
    task_queue_stats=task_stats,
    episode_stats=episode_stats,
    recent_activity_count=results[5] or 0,
    feedback_stats=feedback_stats,  # NEW
)
```

#### Task 1.3: Update OpenAPI Contract

**File**: `api-contracts/v1/admin-api.yaml`

**Add FeedbackStats schema**:
```yaml
FeedbackStats:
  type: object
  required:
    - new
    - inReview
    - total
    - actionableCount
  properties:
    new:
      type: integer
      description: Count of feedback with status 'new'
    inReview:
      type: integer
      description: Count of feedback with status 'in_review'
    total:
      type: integer
      description: Total feedback submissions count
    actionableCount:
      type: integer
      description: Sum of new + inReview (for dashboard card display)
```

**Update DashboardStatsResponse**:
```yaml
DashboardStatsResponse:
  # ... existing properties ...
  properties:
    # ... existing fields ...
    feedbackStats:
      $ref: '#/components/schemas/FeedbackStats'
      description: Feedback submission statistics
```

---

### Phase 2: Frontend Implementation

#### Task 2.1: Regenerate Types

```bash
cd frontend
npm run generate-types
```

This will update `frontend/src/types/api/admin.generated.ts` with FeedbackStats type.

#### Task 2.2: Update Dashboard Types

**File**: `frontend/src/admin/resources/dashboard/types.ts`

**Add** (should match generated types):
```typescript
export type FeedbackStats = components['schemas']['FeedbackStats'];
```

#### Task 2.3: Add Feedback Card to Dashboard

**File**: `frontend/src/admin/resources/dashboard/SystemStatusCards.tsx`

**Add import**:
```typescript
import FeedbackIcon from '@mui/icons-material/Feedback';
```

**Add to cards array** (after Episodes card):
```typescript
{
  title: 'Feedback',
  value: stats.feedbackStats?.actionableCount ?? 0,
  subtitle: `${stats.feedbackStats?.new ?? 0} new • ${stats.feedbackStats?.inReview ?? 0} in review`,
  icon: <FeedbackIcon sx={{ fontSize: 24 }} />,
  accentColor: tokens.violet[500],
  linkTo: '/feedback?filter=' + encodeURIComponent(JSON.stringify({ status: 'new' })),
},
```

**Update grid layout** (optional, if 5 cards don't fit well):
Change from 4-column to 5-column grid on large screens:
```typescript
gridTemplateColumns: {
  xs: '1fr',
  sm: 'repeat(2, 1fr)',
  md: 'repeat(3, 1fr)',
  lg: 'repeat(5, 1fr)',  // Changed from 4
},
```

#### Task 2.4: Add Sidebar Badge

**File**: `frontend/src/admin/components/CustomLayout.tsx`

**Add imports**:
```typescript
import { Badge } from '@mui/material';
import { useState, useEffect, useCallback } from 'react';
```

**Add custom hook for feedback count**:
```typescript
/**
 * Hook to fetch new feedback count for sidebar badge
 */
const useFeedbackBadgeCount = () => {
  const [count, setCount] = useState<number>(0);

  const fetchCount = useCallback(async () => {
    try {
      const sessionRes = await fetch('/api/auth/session');
      if (!sessionRes.ok) return;

      const session = await sessionRes.json();
      if (!session?.accessToken) return;

      const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
      const response = await fetch(`${apiUrl}/admin/dashboard/stats`, {
        credentials: 'include',
        headers: {
          'Authorization': `Bearer ${session.accessToken}`,
          'Content-Type': 'application/json',
        },
      });

      if (response.ok) {
        const data = await response.json();
        setCount(data.feedbackStats?.new ?? 0);
      }
    } catch (error) {
      console.error('Failed to fetch feedback count:', error);
    }
  }, []);

  useEffect(() => {
    fetchCount();
    // Refresh every 60 seconds
    const interval = setInterval(fetchCount, 60000);
    return () => clearInterval(interval);
  }, [fetchCount]);

  return count;
};
```

**Update CustomMenu component**:
```typescript
const CustomMenu = () => {
  const resources = useResourceDefinitions();
  const [sidebarOpen] = useSidebarState();
  const muiTheme = useTheme();
  const isDark = muiTheme.palette.mode === 'dark';
  const feedbackBadgeCount = useFeedbackBadgeCount();  // NEW

  // ... existing code ...
```

**Add Feedback section** (after Security section, before Spacer):
```typescript
{/* Feedback */}
{resources['feedback'] && (
  <MenuSection title="Support">
    <Menu.ResourceItem
      name="feedback"
      primaryText={
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, width: '100%' }}>
          <span style={{ flex: 1 }}>Feedback</span>
          {feedbackBadgeCount > 0 && (
            <Badge
              badgeContent={feedbackBadgeCount}
              color="error"
              max={99}
              sx={{
                '& .MuiBadge-badge': {
                  fontSize: '0.65rem',
                  minWidth: 18,
                  height: 18,
                },
              }}
            />
          )}
        </Box>
      }
    />
  </MenuSection>
)}
```

---

### Phase 3: Testing

#### Backend Tests

**File**: `backend/tests/unit/schemas/admin/test_dashboard_feedback_stats.py`

```python
"""Unit tests for F100 - Dashboard Feedback Stats schema."""

import pytest
from app.schemas.admin.dashboard import FeedbackStats, DashboardStatsResponse


class TestFeedbackStatsSchema:
    """Test FeedbackStats schema."""

    def test_feedback_stats_serialization(self):
        """Test FeedbackStats serializes with camelCase aliases."""
        stats = FeedbackStats(
            new=3,
            in_review=2,
            total=45,
            actionable_count=5,
        )
        data = stats.model_dump(by_alias=True)

        assert data["new"] == 3
        assert data["inReview"] == 2
        assert data["total"] == 45
        assert data["actionableCount"] == 5

    def test_feedback_stats_from_dict(self):
        """Test FeedbackStats accepts both snake_case and camelCase."""
        # snake_case input
        stats1 = FeedbackStats(
            new=1, in_review=2, total=10, actionable_count=3
        )
        assert stats1.actionable_count == 3

        # camelCase input (via alias)
        stats2 = FeedbackStats.model_validate({
            "new": 1,
            "inReview": 2,
            "total": 10,
            "actionableCount": 3,
        })
        assert stats2.actionable_count == 3
```

**File**: `backend/tests/integration/api/admin/test_dashboard_feedback_stats.py`

```python
"""Integration tests for F100 - Dashboard Feedback Stats endpoint."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.feedback_submission import FeedbackSubmission


@pytest.fixture
async def test_feedback_submissions(db_session: AsyncSession):
    """Create test feedback submissions with various statuses."""
    submissions = [
        FeedbackSubmission(
            feedback_type="feedback",
            email="test1@example.com",
            message="Test 1",
            status="new",
            ip_address="127.0.0.1",
        ),
        FeedbackSubmission(
            feedback_type="feedback",
            email="test2@example.com",
            message="Test 2",
            status="new",
            ip_address="127.0.0.1",
        ),
        FeedbackSubmission(
            feedback_type="issue",
            email="test3@example.com",
            message="Test 3",
            status="in_review",
            ip_address="127.0.0.1",
        ),
        FeedbackSubmission(
            feedback_type="contact",
            email="test4@example.com",
            message="Test 4",
            status="resolved",
            ip_address="127.0.0.1",
        ),
    ]
    for sub in submissions:
        db_session.add(sub)
    await db_session.commit()
    return submissions


class TestDashboardFeedbackStats:
    """Integration tests for dashboard feedback stats."""

    @pytest.mark.asyncio
    async def test_dashboard_stats_includes_feedback_stats(
        self,
        authenticated_admin_client: AsyncClient,
        test_feedback_submissions,
    ):
        """Verify dashboard stats include feedbackStats field."""
        response = await authenticated_admin_client.get(
            "/api/v1/admin/dashboard/stats"
        )

        assert response.status_code == 200
        data = response.json()

        assert "feedbackStats" in data
        assert "new" in data["feedbackStats"]
        assert "inReview" in data["feedbackStats"]
        assert "total" in data["feedbackStats"]
        assert "actionableCount" in data["feedbackStats"]

    @pytest.mark.asyncio
    async def test_feedback_stats_counts_correct(
        self,
        authenticated_admin_client: AsyncClient,
        test_feedback_submissions,
    ):
        """Verify feedback stats count correct statuses."""
        response = await authenticated_admin_client.get(
            "/api/v1/admin/dashboard/stats"
        )

        assert response.status_code == 200
        data = response.json()

        # Based on fixture: 2 new, 1 in_review, 1 resolved
        assert data["feedbackStats"]["new"] == 2
        assert data["feedbackStats"]["inReview"] == 1
        assert data["feedbackStats"]["total"] == 4
        assert data["feedbackStats"]["actionableCount"] == 3  # new + in_review

    @pytest.mark.asyncio
    async def test_feedback_stats_empty_database(
        self,
        authenticated_admin_client: AsyncClient,
    ):
        """Verify feedback stats return zeros when no feedback exists."""
        response = await authenticated_admin_client.get(
            "/api/v1/admin/dashboard/stats"
        )

        assert response.status_code == 200
        data = response.json()

        assert data["feedbackStats"]["new"] == 0
        assert data["feedbackStats"]["inReview"] == 0
        assert data["feedbackStats"]["total"] == 0
        assert data["feedbackStats"]["actionableCount"] == 0
```

#### Frontend Tests

**File**: `frontend/tests/unit/admin/resources/dashboard/FeedbackCard.test.tsx`

```typescript
/**
 * Unit tests for F100 - Dashboard Feedback Card
 */

import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import SystemStatusCards from '@/src/admin/resources/dashboard/SystemStatusCards';

// Mock dependencies
vi.mock('react-router-dom', () => ({
  useNavigate: () => vi.fn(),
}));

const mockStatsWithFeedback = {
  activePodcasts: 5,
  totalUsers: 100,
  activeUsers: 42,
  taskQueueStats: { pending: 2, running: 1, completed: 50, failed: 3 },
  episodeStats: { pending: 1, generating: 2, completed: 100, failed: 5 },
  recentActivityCount: 25,
  feedbackStats: {
    new: 3,
    inReview: 2,
    total: 45,
    actionableCount: 5,
  },
};

describe('Feedback Stats Card', () => {
  it('displays feedback card with actionable count', () => {
    render(<SystemStatusCards stats={mockStatsWithFeedback} loading={false} />);

    expect(screen.getByText('Feedback')).toBeInTheDocument();
    expect(screen.getByText('5')).toBeInTheDocument(); // actionableCount
    expect(screen.getByText(/3 new/)).toBeInTheDocument();
    expect(screen.getByText(/2 in review/)).toBeInTheDocument();
  });

  it('handles missing feedbackStats gracefully', () => {
    const statsWithoutFeedback = {
      ...mockStatsWithFeedback,
      feedbackStats: undefined,
    };

    render(<SystemStatusCards stats={statsWithoutFeedback} loading={false} />);

    // Should show 0 when feedbackStats is missing
    expect(screen.getByText('Feedback')).toBeInTheDocument();
    expect(screen.getByText('0')).toBeInTheDocument();
  });
});
```

---

## TDD Implementation Order

Follow this order to ensure TDD compliance:

1. **Backend Schema Tests** (RED)
   - Write `test_feedback_stats_serialization()`
   - Run: `pytest backend/tests/unit/schemas/admin/test_dashboard_feedback_stats.py -v`
   - Verify tests FAIL

2. **Backend Schema Implementation** (GREEN)
   - Add FeedbackStats class to `dashboard.py`
   - Update DashboardStatsResponse
   - Run tests again - should PASS

3. **Backend Integration Tests** (RED)
   - Write `test_dashboard_stats_includes_feedback_stats()`
   - Run: `pytest backend/tests/integration/api/admin/test_dashboard_feedback_stats.py -v`
   - Verify tests FAIL

4. **Backend API Implementation** (GREEN)
   - Add feedback query to dashboard endpoint
   - Run tests again - should PASS

5. **Frontend Tests** (RED)
   - Write SystemStatusCards tests for feedback card
   - Run: `npm run test:unit`
   - Verify tests FAIL

6. **Frontend Implementation** (GREEN)
   - Add feedback card to SystemStatusCards
   - Add badge to CustomLayout
   - Run tests again - should PASS

7. **E2E Tests**
   - Add E2E test for complete flow
   - Run: `npm run test:e2e`

---

## Verification Checklist

Before submitting for code review:

- [ ] All backend tests pass: `pytest backend/tests/unit/schemas/admin/ backend/tests/integration/api/admin/ -v`
- [ ] Backend lint passes: `ruff check backend/`
- [ ] Backend types pass: `mypy backend/`
- [ ] All frontend tests pass: `npm run test`
- [ ] Frontend lint passes: `npm run lint`
- [ ] Frontend types pass: `npm run type-check`
- [ ] OpenAPI contract updated
- [ ] Frontend types regenerated
- [ ] Manual testing completed:
  - [ ] Dashboard shows feedback card
  - [ ] Feedback card shows correct count
  - [ ] Clicking card navigates to filtered list
  - [ ] Sidebar shows badge with new count
  - [ ] Badge updates after processing feedback

---

## Output

Generate implementation report at: `docs/reports/F100-implementation-report.md`

Include:
- Files created/modified
- Test coverage achieved
- Any deviations from design
- Known issues or limitations
- Performance observations
