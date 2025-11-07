# DD-F005 Implementation Prompt: DEV01 - Dashboard

## ⚠️ CRITICAL INSTRUCTIONS - READ THIS FIRST ⚠️

**YOU MUST COMPLETE THIS ENTIRE MODULE WITHOUT STOPPING**

This means:
1. ❌ **DO NOT STOP** after reading the documents
2. ❌ **DO NOT STOP** after writing tests
3. ❌ **DO NOT STOP** after implementing backend
4. ❌ **DO NOT STOP** after implementing frontend
5. ❌ **DO NOT STOP** until ALL success criteria below are met
6. ❌ **DO NOT ASK** "Should I proceed?" or "Ready to continue?" - JUST CONTINUE

**You are ONLY done when you can confidently say:**
- ✅ All 7 API endpoints implemented and working
- ✅ All 6 frontend components implemented and rendering
- ✅ All 40 tests passing (25 backend + 15 frontend)
- ✅ 80%+ test coverage verified
- ✅ All linting passes
- ✅ Manual testing completed successfully

**Expected work duration**: 13-16 hours of continuous implementation

**If you encounter ANY blockers**, document them and work around them. Do NOT stop the implementation process.

---

## Context

You are DEV01 implementing the **Admin Dashboard** for PodForger (DD-F005 Phase 1). This is the homepage administrators see when they log into the admin panel.

## Required Reading (READ THESE FIRST)

**CRITICAL**: Read these documents in order before starting:

1. `CLAUDE.md` - TDD requirements, quality standards
2. `docs/design/DD-F005-Admin-AI-DEV-Guidelines.md` - Your role and standards
3. `docs/design/DD-F005-Admin-Phase1-Step1-Dashboard-Backend.md` - Backend specification
4. `docs/design/DD-F005-Admin-Phase1-Step2-Dashboard-Frontend.md` - Frontend specification
5. `docs/design/DD-F005-Admin-Technical-Specifications-Summary.md` - Quick reference
6. `docs/db_datamodel.md` - Database schema (tables: podcasts, users, episodes, task_queue, audit_logs)

## Your Task

Implement Admin Dashboard including:
- **Backend** (6-8 hours): 3 API endpoints (stats, activity, quick actions) + 3 chart endpoints + database indexes
- **Frontend** (4-5 hours): Dashboard homepage with 4 sections (stats cards, activity feed, quick actions, charts)
- **Features**: Auto-refresh toggle (Off, 10s, 30s, 60s), Recharts visualizations
- **Testing** (3 hours): 25 backend tests + 15 frontend tests, 80%+ coverage

**Total Time Estimate**: 13-16 hours of CONTINUOUS work

---

## Implementation Order (DO ALL PHASES WITHOUT STOPPING)

### Phase 1: Database Indexes (1 hour)

**Create Migration**:
```bash
alembic revision -m "add_dashboard_indexes"
```

**Add Indexes**:
```sql
CREATE INDEX IF NOT EXISTS idx_audit_logs_created_at_desc
ON audit_logs(created_at DESC);

CREATE INDEX IF NOT EXISTS idx_task_queue_status_created_at
ON task_queue(status, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_episodes_status_created_at
ON episodes(status, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_podcasts_status_archived
ON podcasts(status, archived_at)
WHERE archived_at IS NULL;
```

**Test Migration**:
```bash
alembic upgrade head
alembic downgrade -1
alembic upgrade head
```

**✅ Checkpoint 1**: Migration created and tested → CONTINUE TO PHASE 2

---

### Phase 2: TDD - Write Tests FIRST (3 hours)

**CRITICAL**: Write ALL tests BEFORE implementing endpoints.

**Backend Tests** (25 tests):
```bash
# Create test file
touch backend/tests/unit/api/admin/test_dashboard.py

# Write tests for:
# - Dashboard stats (8 tests)
# - Recent activity (6 tests)
# - Quick actions (7 tests)
# - Chart data (4 tests)

# Run tests (should FAIL)
pytest backend/tests/unit/api/admin/test_dashboard.py -v
# Expected: 25 failed, 0 passed (RED phase)
```

**Frontend Tests** (15 tests):
```bash
# Create test files
mkdir -p frontend/tests/unit/admin/dashboard
touch frontend/tests/unit/admin/dashboard/AdminDashboard.test.tsx
touch frontend/tests/unit/admin/dashboard/SystemStatusCards.test.tsx
touch frontend/tests/unit/admin/dashboard/RecentActivityFeed.test.tsx
touch frontend/tests/unit/admin/dashboard/QuickActionsPanel.test.tsx
touch frontend/tests/unit/admin/dashboard/AutoRefreshToggle.test.tsx

# Write tests (should FAIL initially)
npm test -- tests/unit/admin/dashboard/
# Expected: 15 failed, 0 passed (RED phase)
```

**✅ Checkpoint 2**: All 40 tests written and failing → CONTINUE TO PHASE 3

---

### Phase 3: Backend Implementation (4 hours)

#### 3.1 Pydantic Schemas
Create `backend/app/schemas/admin/dashboard.py` with ALL schemas from design doc:
- TaskQueueStats
- EpisodeStats
- DashboardStatsResponse
- ActivityEntry
- RecentActivityResponse
- QuickActionResponse
- EpisodeTrendData
- EpisodeTrendsResponse
- TaskBreakdownData
- TaskBreakdownResponse
- UserGrowthData
- UserGrowthResponse

#### 3.2 API Endpoints
Create `backend/app/api/v1/admin/dashboard.py` and implement ALL 7 endpoints:

1. `GET /admin/dashboard/stats` - Dashboard statistics
2. `GET /admin/dashboard/activity` - Recent activity feed
3. `POST /admin/dashboard/actions/launch-rss-fetch` - Launch RSS fetch
4. `POST /admin/dashboard/actions/launch-classification` - Launch classification
5. `GET /admin/dashboard/charts/episode-trends` - Episode trends
6. `GET /admin/dashboard/charts/task-breakdown` - Task breakdown
7. `GET /admin/dashboard/charts/user-growth` - User growth

**Implementation details in design doc Section 5**.

#### 3.3 Add Router to Main API
```python
# backend/app/api/v1/__init__.py
from app.api.v1.admin.dashboard import router as dashboard_router
app.include_router(dashboard_router)
```

#### 3.4 Run Backend Tests (GREEN phase)
```bash
pytest backend/tests/unit/api/admin/test_dashboard.py -v
# Expected: 25 passed, 0 failed (GREEN phase)
```

**✅ Checkpoint 3**: All backend tests passing → CONTINUE TO PHASE 4

---

### Phase 4: Frontend Implementation (4 hours)

#### 4.1 TypeScript Types
Create `frontend/src/admin/resources/dashboard/types.ts` with ALL types:
- RefreshInterval
- TaskQueueStats
- EpisodeStats
- DashboardStats
- ActivityEntry
- EpisodeTrendData
- TaskBreakdownData
- UserGrowthData

#### 4.2 Components
Create ALL 6 components in `frontend/src/admin/resources/dashboard/`:

1. `AdminDashboard.tsx` - Main container with auto-refresh
2. `SystemStatusCards.tsx` - 4 stat cards (podcasts, users, tasks, episodes)
3. `RecentActivityFeed.tsx` - Activity list with pagination
4. `QuickActionsPanel.tsx` - 4 action buttons
5. `ChartsSection.tsx` - 3 charts container
6. `AutoRefreshToggle.tsx` - Interval selector (Off, 10s, 30s, 60s)

**Implementation details in Phase1-Step2-Dashboard-Frontend.md Sections 5.1-5.6**.

#### 4.3 Run Frontend Tests (GREEN phase)
```bash
npm test -- tests/unit/admin/dashboard/
# Expected: 15 passed, 0 failed (GREEN phase)
```

#### 4.4 Integration with React-Admin
```typescript
// frontend/src/admin/App.tsx
import AdminDashboard from './resources/dashboard/AdminDashboard';

const App = () => (
  <Admin dashboard={AdminDashboard} dataProvider={dataProvider}>
    {/* Other resources */}
  </Admin>
);
```

**✅ Checkpoint 4**: All frontend tests passing → CONTINUE TO PHASE 5

---

### Phase 5: Observability (1 hour)

#### 5.1 Structured Logging
Add to all endpoints:
```python
import structlog
logger = structlog.get_logger()

logger.info("dashboard_stats_requested", admin_id=admin.id, response_time_ms=elapsed_ms)
logger.error("dashboard_stats_error", admin_id=admin.id, error=str(e))
```

#### 5.2 Prometheus Metrics
Add metrics:
```python
from prometheus_client import Counter, Histogram

dashboard_requests = Counter(
    "admin_dashboard_requests_total",
    "Total admin dashboard requests",
    ["endpoint", "admin_id"]
)

dashboard_response_time = Histogram(
    "admin_dashboard_response_seconds",
    "Dashboard response time",
    ["endpoint"]
)
```

**✅ Checkpoint 5**: Observability added → CONTINUE TO PHASE 6

---

### Phase 6: Testing & Validation (2 hours)

#### 6.1 Run Full Test Suite
```bash
# Backend tests with coverage
pytest backend/tests/unit/api/admin/test_dashboard.py -v --cov=backend.app.api.v1.admin.dashboard --cov-report=term-missing

# Expected: 25 tests passed, Coverage >= 80%

# Frontend tests with coverage
npm test -- tests/unit/admin/dashboard/ --coverage

# Expected: 15 tests passed, Coverage >= 80%
```

#### 6.2 Manual Testing
```bash
# Start development server
uvicorn backend.main:app --reload

# In browser: http://localhost:3000/admin#/dashboard

# Verify:
# ✅ Stats cards display correctly
# ✅ Activity feed loads
# ✅ Quick actions work (RSS fetch, classification)
# ✅ Charts render (episode trends, task breakdown, user growth)
# ✅ Auto-refresh works (test 10s interval)
```

**✅ Checkpoint 6**: All tests passing, manual testing successful → CONTINUE TO PHASE 7

---

### Phase 7: Code Review & Quality (1 hour)

#### 7.1 Linting
```bash
# Backend
ruff check backend/
black backend/
mypy backend/

# Frontend
npm run lint
npm run format
```

**Fix ALL linting errors before proceeding.**

#### 7.2 Self-Review Checklist
Go through EVERY item:

**Implementation Completeness**:
- [ ] 7 API endpoints implemented and working
- [ ] 6 frontend components implemented and rendering
- [ ] Database migration created and tested
- [ ] No TODO comments in code
- [ ] No placeholder implementations (`pass`, `throw new Error("Not implemented")`)

**Testing**:
- [ ] 25 backend tests passing
- [ ] 15 frontend tests passing
- [ ] Backend coverage >= 80%
- [ ] Frontend coverage >= 80%
- [ ] All edge cases tested
- [ ] Error scenarios tested

**Code Quality**:
- [ ] Type hints on ALL functions
- [ ] Docstrings on ALL public methods
- [ ] Consistent naming (snake_case backend, camelCase frontend)
- [ ] No commented-out code
- [ ] No console.log in production code

**Security**:
- [ ] All endpoints use `require_admin` dependency
- [ ] Input validation with Pydantic
- [ ] No SQL injection (SQLAlchemy ORM only)
- [ ] No sensitive data in logs

**Observability**:
- [ ] Structured logging on ALL operations
- [ ] Prometheus metrics implemented
- [ ] Error logs include context

**Functionality**:
- [ ] Auto-refresh works (Off, 10s, 30s, 60s)
- [ ] Charts render data correctly
- [ ] Quick actions execute successfully
- [ ] Activity feed paginates correctly
- [ ] Stats cards show accurate numbers

**✅ Checkpoint 7**: ALL checklist items complete → YOU ARE DONE!

---

## Final Success Criteria

**YOU ARE ONLY DONE WHEN ALL OF THESE ARE TRUE**:

1. ✅ **7 API endpoints** implemented and responding correctly
2. ✅ **6 frontend components** implemented and rendering
3. ✅ **40 tests passing** (25 backend + 15 frontend)
4. ✅ **80%+ test coverage** verified on both backend and frontend
5. ✅ **All linting passes** (ruff, black, mypy, eslint)
6. ✅ **Manual testing successful** - dashboard loads and all features work
7. ✅ **No TODOs** in implementation code
8. ✅ **No placeholders** - everything fully implemented
9. ✅ **Observability complete** - logging and metrics added
10. ✅ **Self-review checklist** - all items checked

**If even ONE of these is not complete, YOU ARE NOT DONE. Keep working.**

---

## Dealing with Blockers

**If you encounter blockers**:

1. **Missing dependencies**: Install them and continue
2. **API changes needed**: Make the changes and continue
3. **Test failures**: Fix the code and continue
4. **Linting errors**: Fix them and continue
5. **Documentation unclear**: Make reasonable assumptions based on similar patterns and continue

**DO NOT STOP** to ask for clarification on minor details. Use your best judgment and continue implementation.

---

## Common Pitfalls to Avoid

1. ❌ **Stopping after each phase** to ask if you should continue
2. ❌ **Skipping TDD** - tests must come first
3. ❌ **Leaving TODOs** - implement everything fully
4. ❌ **Skipping manual testing** - verify everything works
5. ❌ **Not checking coverage** - must hit 80%+
6. ❌ **Ignoring linting errors** - fix all of them

---

## References

- **Backend Design**: `docs/design/DD-F005-Admin-Phase1-Step1-Dashboard-Backend.md`
- **Frontend Design**: `docs/design/DD-F005-Admin-Phase1-Step2-Dashboard-Frontend.md`
- **Summary**: `docs/design/DD-F005-Admin-Technical-Specifications-Summary.md`
- **TDD Guidelines**: `CLAUDE.md`

---

## START IMPLEMENTING NOW

Read the required documents, then begin Phase 1 immediately.

Work through ALL 7 phases without stopping until ALL success criteria are met.

**Good luck! 🚀**
