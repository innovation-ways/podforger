# F100 - Admin Feedback Dashboard Integration

**Feature ID**: F100
**Version**: 1.0
**Last Updated**: 2025-12-29
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: Human
**Workflow**: Workflow B - Fast Track (additive API changes, no schema changes)

---

## AI Development Strategy References

This document follows the **AI Development Strategy** (docs/AI_DEVELOPMENT_STRATEGY.md):
- **Workflow Type**: Workflow B - Fast Track (6 phases)
- **Agent Responsible**: Task Analyzer Agent → Implementation Agents → Code Reviewer
- **Contract-First Development**: Additive changes to existing OpenAPI contract
- **Expected Outputs**:
  - This design document
  - Updated OpenAPI contract (`api-contracts/v1/admin-api.yaml`)
  - Updated frontend types (`frontend/src/types/api/admin.generated.ts`)
  - Updated `docs/api-design.md` with new schema fields

**Reference Documents**:
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow B Specification: `docs/workflows/WORKFLOW_B_FAST_TRACK.md`
- Existing F080 Implementation: `backend/app/api/v1/admin/feedback.py`

---

## Table of Contents

1. [Overview](#1-overview)
2. [Database Changes](#2-database-changes)
3. [API Changes](#3-api-changes)
4. [Seed Data / Configuration](#4-seed-data--configuration)
5. [Test Requirements](#5-test-requirements)
6. [Security Considerations](#6-security-considerations)
7. [Performance Requirements](#7-performance-requirements)
8. [Implementation Details](#8-implementation-details)
9. [Rollback Plan](#9-rollback-plan)
10. [Acceptance Criteria](#10-acceptance-criteria)
11. [Definition of Done](#11-definition-of-done)

---

## 1. Overview

### Feature Summary

F100 enhances the admin dashboard with feedback visibility by adding:
1. **Dashboard Feedback Card**: A new stats card showing the count of actionable feedback (status = `new` OR `in_review`)
2. **Sidebar Badge**: A numeric badge on the "Feedback" menu item showing the count of new feedback items
3. **Card Click Navigation**: Clicking the feedback card navigates to `/feedback?status=new`

This feature builds on the existing F080 Feedback System by surfacing feedback metrics in the admin dashboard, allowing administrators to quickly see when user feedback requires attention without navigating to the feedback list.

### Feature ID
- **ID**: F100
- **Phase**: Phase 5 (Polish)
- **Priority**: MEDIUM
- **Effort Estimate**: Small (1-2 days)

### Dependencies
- **Depends On**:
  - F080: Feedback System - Backend API and database table already exist
  - F005: Admin Dashboard - Dashboard stats infrastructure exists
- **Blocks**: None

### Affected Modules
Check all that apply:
- [x] Backend (Python/FastAPI) - Add feedback stats to dashboard endpoint
- [x] Frontend (Next.js/React) - Add feedback card and sidebar badge
- [ ] Database (PostgreSQL) - No schema changes
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Existing Feedback API**: `backend/app/api/v1/admin/feedback.py`
- **Dashboard Stats Endpoint**: `backend/app/api/v1/admin/dashboard.py`
- **Admin Dashboard UI**: `frontend/src/admin/resources/dashboard/AdminDashboard.tsx`
- **System Status Cards**: `frontend/src/admin/resources/dashboard/SystemStatusCards.tsx`
- **Custom Layout/Sidebar**: `frontend/src/admin/components/CustomLayout.tsx`

---

## 2. Database Changes

### Schema Changes Required
- [x] **NO** - No database changes (using existing `feedback_submissions` table)

The F080 migration (`2025_12_06_1000_f080_feedback_submissions.py`) already created the required table with:
- `status` column with values: `new`, `in_review`, `responded`, `resolved`, `archived`, `spam`
- Index on `status` column for efficient filtering

---

## 3. API Changes

### API Changes Required
- [x] **YES** - Dashboard stats response will be extended (additive, backward-compatible)

---

### 3.1 Endpoints Modified

**Endpoint 1**: Dashboard Statistics (Modified)

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/admin/dashboard/stats` |
| **Authentication** | Required (Admin JWT) |
| **Authorization** | Admin only |
| **Change Type** | **Additive** - Adding `feedbackStats` field to existing response |

**Current Response Schema**:
```json
{
  "activePodcasts": 5,
  "totalUsers": 100,
  "activeUsers": 42,
  "taskQueueStats": { "pending": 2, "running": 1, "completed": 50, "failed": 3 },
  "episodeStats": { "pending": 1, "generating": 2, "completed": 100, "failed": 5 },
  "recentActivityCount": 25
}
```

**New Response Schema** (with `feedbackStats`):
```json
{
  "activePodcasts": 5,
  "totalUsers": 100,
  "activeUsers": 42,
  "taskQueueStats": { "pending": 2, "running": 1, "completed": 50, "failed": 3 },
  "episodeStats": { "pending": 1, "generating": 2, "completed": 100, "failed": 5 },
  "recentActivityCount": 25,
  "feedbackStats": {
    "new": 3,
    "inReview": 2,
    "total": 45,
    "actionableCount": 5
  }
}
```

**New Field Details**:
| Field | Type | Description |
|-------|------|-------------|
| `feedbackStats.new` | int | Count of feedback with status='new' |
| `feedbackStats.inReview` | int | Count of feedback with status='in_review' |
| `feedbackStats.total` | int | Total feedback submissions count |
| `feedbackStats.actionableCount` | int | Sum of new + inReview (for dashboard card) |

---

### 3.2 Frontend/Backend URL Alignment Verification

**Verification Checklist**:
- [x] Backend URL matches frontend URL exactly (no changes to URL structure)
- [x] Response schema extension is backward-compatible
- [x] Frontend dashboard already fetches from `/api/v1/admin/dashboard/stats`

**URL Comparison Table**:
| Backend URL | Frontend Call | Match? |
|-------------|--------------|--------|
| `/api/v1/admin/dashboard/stats` | `${apiUrl}/admin/dashboard/stats` | ✅ |

---

### 3.3 OpenAPI Contract Update

**File**: `api-contracts/v1/admin-api.yaml`

**New Schema Definition**:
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

**Updated DashboardStatsResponse**:
```yaml
DashboardStatsResponse:
  type: object
  required:
    - activePodcasts
    - activeUsers
    - episodeStats
    - recentActivityCount
    - taskQueueStats
    - totalUsers
    - feedbackStats  # NEW
  properties:
    # ... existing properties ...
    feedbackStats:
      $ref: '#/components/schemas/FeedbackStats'
      description: Feedback submission statistics
```

---

### 3.4 docs/api-design.md Update

**Sections to Update**:
- [x] Dashboard stats endpoint documentation (add feedbackStats field)

**Documentation Snippet**:
```markdown
### GET /api/v1/admin/dashboard/stats

**Response (200 OK)**:
```json
{
  "activePodcasts": 5,
  "totalUsers": 100,
  "activeUsers": 42,
  "taskQueueStats": {
    "pending": 2,
    "running": 1,
    "completed": 50,
    "failed": 3
  },
  "episodeStats": {
    "pending": 1,
    "generating": 2,
    "completed": 100,
    "failed": 5
  },
  "recentActivityCount": 25,
  "feedbackStats": {
    "new": 3,
    "inReview": 2,
    "total": 45,
    "actionableCount": 5
  }
}
```

**New Field: `feedbackStats`** (added in F100):
- `new`: Count of feedback with status='new'
- `inReview`: Count of feedback with status='in_review'
- `total`: Total feedback submissions
- `actionableCount`: new + inReview (displayed on dashboard card)
```

---

## 4. Seed Data / Configuration

### Seed Data Required
- [x] **NO** - No seed data required (using existing feedback_submissions table)

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Backend Unit Tests

**Test File**: `backend/tests/unit/schemas/admin/test_dashboard_feedback_schema.py`

**Test Cases Required**:

```python
def test_feedback_stats_schema_serialization():
    """Test FeedbackStats schema serializes correctly with camelCase."""
    stats = FeedbackStats(new=3, in_review=2, total=45, actionable_count=5)
    data = stats.model_dump(by_alias=True)
    assert data["new"] == 3
    assert data["inReview"] == 2
    assert data["actionableCount"] == 5

def test_dashboard_stats_includes_feedback_stats():
    """Test DashboardStatsResponse includes feedbackStats field."""
    # Arrange & Act & Assert
    pass
```

---

### 5.2 Backend Integration Tests

**Test File**: `backend/tests/integration/api/admin/test_dashboard_feedback_stats.py`

**Test Cases Required**:
- [x] `test_dashboard_stats_includes_feedback_counts` - Verify feedbackStats in response
- [x] `test_feedback_stats_counts_correct_statuses` - Verify new/in_review counted correctly
- [x] `test_feedback_stats_actionable_count_sum` - Verify actionableCount = new + inReview
- [x] `test_dashboard_stats_feedback_empty` - Verify zeros when no feedback exists

```python
@pytest.mark.asyncio
async def test_dashboard_stats_includes_feedback_counts(
    authenticated_admin_client, test_feedback_submissions
):
    """Verify dashboard stats include feedback statistics."""
    response = await authenticated_admin_client.get("/api/v1/admin/dashboard/stats")
    assert response.status_code == 200
    data = response.json()

    assert "feedbackStats" in data
    assert "new" in data["feedbackStats"]
    assert "inReview" in data["feedbackStats"]
    assert "total" in data["feedbackStats"]
    assert "actionableCount" in data["feedbackStats"]

@pytest.mark.asyncio
async def test_feedback_stats_counts_correct_statuses(
    authenticated_admin_client, db_session
):
    """Verify feedback stats count correct statuses."""
    # Create test feedback with different statuses
    # new: 3, in_review: 2, resolved: 5, spam: 1
    # Expected: actionableCount = 5
    pass
```

---

### 5.3 Frontend Unit Tests

**Test File**: `frontend/tests/unit/admin/resources/dashboard/SystemStatusCards.test.tsx`

**Test Cases Required**:
- [x] `test_feedback_card_displays_when_stats_present` - Card renders with feedback count
- [x] `test_feedback_card_navigates_to_filtered_list` - Click navigates to /feedback?status=new
- [x] `test_feedback_card_shows_zero_gracefully` - Handles zero feedback correctly
- [x] `test_feedback_card_shows_loading_state` - Shows skeleton during loading

```typescript
describe('Feedback Stats Card', () => {
  it('displays actionable feedback count', () => {
    const stats = {
      ...mockDashboardStats,
      feedbackStats: { new: 3, inReview: 2, total: 45, actionableCount: 5 }
    };
    render(<SystemStatusCards stats={stats} loading={false} />);
    expect(screen.getByText('5')).toBeInTheDocument();
    expect(screen.getByText('Feedback')).toBeInTheDocument();
  });

  it('navigates to feedback list on click', async () => {
    // Test card click navigation
  });
});
```

**Test File**: `frontend/tests/unit/admin/components/CustomLayout.test.tsx`

**Test Cases Required**:
- [x] `test_feedback_menu_shows_badge_when_new_feedback` - Badge displays count
- [x] `test_feedback_menu_no_badge_when_zero` - No badge when count is 0
- [x] `test_feedback_badge_updates_on_stats_change` - Badge updates reactively

---

### 5.4 E2E Tests

**Test File**: `frontend/tests/e2e/specs/admin-feedback-dashboard.spec.ts`

**Test Scenarios**:
1. Admin logs in and sees feedback card on dashboard
2. Feedback card shows correct count
3. Clicking feedback card navigates to filtered feedback list
4. Sidebar badge shows new feedback count
5. Badge updates after processing feedback

```typescript
test.describe('Admin Feedback Dashboard (F100)', () => {
  test('displays feedback stats card on dashboard', async ({ page }) => {
    await page.goto('/admin');
    await expect(page.getByText('Feedback')).toBeVisible();
    // Verify card displays actionable count
  });

  test('clicking feedback card navigates to filtered list', async ({ page }) => {
    await page.goto('/admin');
    await page.click('[data-testid="feedback-card"]');
    await expect(page).toHaveURL(/\/feedback.*status=new/);
  });
});
```

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Yes (Admin JWT)
- [x] **Authorization Required**: Admin role only
- [x] **Input Validation**: N/A (read-only endpoint extension)
- [x] **Output Sanitization**: N/A (counts only)

---

### 6.1 Security Checklist

- [x] **Authentication**: Existing `require_admin` dependency enforced
- [x] **Authorization**: Admin-only access maintained
- [x] **Data Exposure**: Only aggregate counts exposed (no PII in stats)
- [x] **Rate Limiting**: Existing dashboard rate limits apply

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Current | Change Impact |
|--------|--------|---------|---------------|
| API Response Time (p95) | < 200ms | ~150ms | +10-20ms (additional query) |
| Database Query Time | < 50ms | - | Single COUNT query added |

---

### 7.1 Database Performance

**New Query** (added to parallel query execution):
```sql
SELECT status, COUNT(*)
FROM feedback_submissions
WHERE status IN ('new', 'in_review')
GROUP BY status;
```

**Optimization**:
- Uses existing index on `status` column
- Executed in parallel with other dashboard queries via `asyncio.gather`
- Expected execution: <10ms

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Modify**:
1. `backend/app/schemas/admin/dashboard.py` - Add FeedbackStats schema
2. `backend/app/api/v1/admin/dashboard.py` - Add feedback query to stats endpoint
3. `api-contracts/v1/admin-api.yaml` - Update OpenAPI contract

**New Schema** (`dashboard.py`):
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

**Updated DashboardStatsResponse**:
```python
class DashboardStatsResponse(BaseModel):
    # ... existing fields ...
    feedback_stats: FeedbackStats = Field(..., description="Feedback submission statistics")
```

**Dashboard Endpoint Changes** (`dashboard.py`):
```python
# Add to parallel queries in get_dashboard_stats()
feedback_stats_query = select(
    FeedbackSubmission.status,
    func.count(FeedbackSubmission.feedback_id).label("count")
).group_by(FeedbackSubmission.status)

# Add to asyncio.gather()
results = await asyncio.gather(
    # ... existing queries ...
    session.execute(feedback_stats_query),
)

# Process feedback stats
feedback_raw = {row.status: row.count for row in results[6]}
feedback_stats = FeedbackStats(
    new=feedback_raw.get("new", 0),
    in_review=feedback_raw.get("in_review", 0),
    total=sum(feedback_raw.values()),
    actionable_count=feedback_raw.get("new", 0) + feedback_raw.get("in_review", 0),
)
```

---

### 8.2 Frontend Implementation

**Files to Modify**:
1. `frontend/src/admin/resources/dashboard/types.ts` - Add FeedbackStats type
2. `frontend/src/admin/resources/dashboard/SystemStatusCards.tsx` - Add feedback card
3. `frontend/src/admin/components/CustomLayout.tsx` - Add sidebar badge
4. `frontend/src/types/api/admin.generated.ts` - Regenerate from OpenAPI

**New Types** (auto-generated from OpenAPI):
```typescript
interface FeedbackStats {
  new: number;
  inReview: number;
  total: number;
  actionableCount: number;
}

interface DashboardStatsResponse {
  // ... existing fields ...
  feedbackStats: FeedbackStats;
}
```

**Feedback Card** (`SystemStatusCards.tsx`):
```typescript
// Add to cards array:
{
  title: 'Feedback',
  value: stats.feedbackStats?.actionableCount ?? 0,
  subtitle: `${stats.feedbackStats?.new ?? 0} new • ${stats.feedbackStats?.inReview ?? 0} in review`,
  icon: <FeedbackIcon sx={{ fontSize: 24 }} />,
  accentColor: tokens.violet[500],
  linkTo: '/feedback?filter={"status":"new"}',
}
```

**Sidebar Badge** (`CustomLayout.tsx`):
```typescript
// Create custom hook for feedback count
const useFeedbackBadge = () => {
  const [count, setCount] = useState<number>(0);

  useEffect(() => {
    const fetchCount = async () => {
      // Fetch feedback stats and set count
    };
    fetchCount();
    const interval = setInterval(fetchCount, 60000); // Refresh every 60s
    return () => clearInterval(interval);
  }, []);

  return count;
};

// Add badge to feedback menu item
<Menu.ResourceItem
  name="feedback"
  primaryText={
    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
      Feedback
      {feedbackCount > 0 && (
        <Badge badgeContent={feedbackCount} color="error" max={99} />
      )}
    </Box>
  }
/>
```

---

### 8.3 TDD Implementation Workflow

**Step 1: RED (Write Failing Tests)**
1. Write backend unit test for FeedbackStats schema
2. Write backend integration test for dashboard stats endpoint
3. Write frontend unit test for feedback card rendering
4. Write frontend unit test for sidebar badge

**Step 2: GREEN (Minimal Implementation)**
1. Add FeedbackStats schema to dashboard.py
2. Add feedback query to dashboard stats endpoint
3. Add feedback card to SystemStatusCards
4. Add badge hook and rendering to CustomLayout

**Step 3: REFACTOR**
1. Optimize parallel query execution
2. Add proper error handling
3. Ensure consistent styling with existing cards

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [ ] Dashboard stats endpoint returns errors
- [ ] Frontend fails to render dashboard
- [ ] Performance degradation >50ms on stats endpoint

---

### 9.1 Rollback Steps

**Step 1: Revert Code**
```bash
git revert <commit-sha>
git push origin main
```

**Step 2: Regenerate Types** (if OpenAPI was updated)
```bash
cd frontend
npm run generate-types
```

**Step 3: Verify Application**
```bash
curl http://localhost:8000/api/v1/admin/dashboard/stats
# Verify response structure is valid (feedbackStats may be missing)
```

**Note**: Since this is an additive change, the rollback is straightforward:
- Backend: Remove feedbackStats from response (existing clients unaffected)
- Frontend: Remove feedback card and badge (dashboard still functional)

---

## 10. Acceptance Criteria

### Functional Criteria
- [x] Admin dashboard displays a "Feedback" stats card
- [x] Stats card shows count of actionable feedback (new + in_review)
- [x] Stats card subtitle shows breakdown (X new • Y in review)
- [x] Clicking stats card navigates to `/feedback?status=new`
- [x] Sidebar "Feedback" menu item shows numeric badge with new feedback count
- [x] Badge updates when feedback status changes (via polling or refresh)
- [x] Badge hidden when count is 0

### Technical Criteria
- [x] Dashboard stats API returns feedbackStats object
- [x] feedbackStats includes: new, inReview, total, actionableCount
- [x] API response time remains <200ms
- [x] No console errors or warnings
- [x] TypeScript types match backend schema

### Testing Criteria
- [x] All unit tests pass
- [x] All integration tests pass
- [x] Test coverage ≥ 85% for new code
- [x] E2E tests pass for feedback dashboard flow

---

## 11. Definition of Done

All items must be checked before feature is considered DONE:

### Code Quality ✅
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 85% for new code
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)
- [ ] Frontend types regenerated from OpenAPI

### Documentation ✅
- [ ] This design document complete
- [ ] API changes documented in `docs/api-design.md`
- [ ] OpenAPI contract updated (`api-contracts/v1/admin-api.yaml`)
- [ ] Frontend types regenerated

### API Alignment ✅
- [ ] Backend feedbackStats matches frontend types
- [ ] OpenAPI schema validated
- [ ] Response verified via manual testing

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] Performance requirements met (<200ms response)
- [ ] Rollback procedure documented

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F100-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F100-review-prompt.md`
- **Agent Launch**: `docs/prompts/F100-agent-launch.md`
- **Implementation Report**: `docs/reports/F100-implementation-report.md`
- **Code Review Report**: `docs/reports/F100-code-review-report.md`

### Related Features
- **Depends On**: F080 (Feedback System), F005 (Admin Dashboard)
- **Related**: F097 (Episode Notifications - similar dashboard integration pattern)

### Pull Request
- **Git Branch**: `feature/F100-admin-feedback-dashboard`

---

**Document End**
