# Code Review Prompt: F106 - Scheduled Episode Visibility

**Feature ID**: F106
**Design Document**: `docs/design/DD-F106-Scheduled-Episode-Visibility.md`
**Implementation Reports**:
- Backend: `docs/reports/F106-backend-implementation-report.md`
- Frontend: `docs/reports/F106-frontend-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2026-01-06
**Workflow**: Workflow A - Phase 4 (Code Review)

---

## AI Development Strategy Context

**Use Specialized Agent**: `docs/prompts/agents/06_CODE_REVIEWER_AGENT.md`

**Review Requirements**:
- Contract compliance verification
- OWASP Top 10 security checklist
- Performance review (N+1 queries, missing indexes)
- Test coverage enforcement (80%+)

---

## Mission

Review the F106 implementation against the design document and PodForger quality standards. Generate a comprehensive code review report with **PASS** or **FAIL** decision.

---

## Required Reading

**BEFORE STARTING, read these documents**:

1. **Design Document**: `docs/design/DD-F106-Scheduled-Episode-Visibility.md`
2. **Backend Implementation Report**: `docs/reports/F106-backend-implementation-report.md`
3. **Frontend Implementation Report**: `docs/reports/F106-frontend-implementation-report.md`
4. **AI Development Guideline**: `docs/AI_DEVELOPMENT_GUIDELINE.md`
5. **CLAUDE.md** (coding standards)

---

## Review Stages

### Stage 1: Database Migration Verification (CRITICAL)

**Commands to Run**:
```bash
# List migration file
ls -la backend/alembic/versions/*f106*.py

# Check migration content
cat backend/alembic/versions/*f106*.py

# Test migration
cd backend
alembic upgrade head
alembic current

# Test rollback
alembic downgrade -1
alembic upgrade head
```

**Checklist**:
- [ ] Migration file exists: `2026_01_06_*_f106_*.py`
- [ ] Column renamed: `published_at` → `public_published_date`
- [ ] Constraint renamed: `check_published_at_requires_public` → `check_public_published_date_requires_public`
- [ ] Old indexes dropped
- [ ] New indexes created with correct names
- [ ] Index on `published_date` created
- [ ] Composite index on `(podcast_id, published_date)` created
- [ ] `downgrade()` function complete and reverses all changes
- [ ] Migration applies without errors
- [ ] Rollback works without errors

**Critical Issues (FAIL if any)**:
- Migration doesn't rename column correctly
- Migration missing rollback logic
- Migration breaks database integrity

---

### Stage 2: Schema and Model Verification (CRITICAL)

**Commands to Run**:
```bash
# Check model update
grep -n "public_published_date\|published_at" backend/app/models/episode.py

# Check schema updates
grep -n "public_published_date\|published_at" backend/app/schemas/episode.py

# Verify no old field names remain
grep -r "published_at" backend/app/ --include="*.py" | grep -v "test\|migration\|__pycache__"
```

**Checklist**:
- [ ] Episode model uses `public_published_date` (not `published_at`)
- [ ] All episode schemas use `public_published_date`
- [ ] All schemas include `published_date` field
- [ ] No remaining references to `published_at` in production code

**Critical Issues (FAIL if any)**:
- Old field name `published_at` still used in model
- Schemas don't match model field names
- API responses use wrong field names

---

### Stage 3: Episode Service Verification (CRITICAL)

**Commands to Run**:
```bash
# Check create_episode signature
grep -A 20 "async def create_episode" backend/app/services/episode_service.py

# Check trigger_episode_generation signature
grep -A 20 "async def trigger_episode_generation" backend/app/services/episode_service.py

# Check visibility filter implementation
grep -B 5 -A 10 "published_date" backend/app/services/episode_service.py
```

**Checklist**:
- [ ] `create_episode()` accepts `published_date` parameter
- [ ] `create_episode()` sets `published_date` (default to NOW if not provided)
- [ ] `trigger_episode_generation()` accepts `published_date` parameter
- [ ] Visibility filter implemented: `published_date IS NULL OR published_date <= NOW()`
- [ ] Admin/include_future parameter available to bypass filter

**Critical Issues (FAIL if any)**:
- `published_date` not set on episode creation
- Visibility filter missing
- Filter not respecting admin override

---

### Stage 4: Task Updates Verification (CRITICAL)

**Commands to Run**:
```bash
# Check scheduled_episode_creation_task
grep -B 5 -A 30 "scheduled_episode_creation_task" backend/app/tasks/episode_tasks.py

# Check _calculate_published_date function
grep -B 5 -A 20 "_calculate_published_date" backend/app/tasks/episode_tasks.py

# Check notification deferral
grep -B 5 -A 20 "scheduled_at\|deferred\|published_date" backend/app/tasks/audio_tasks.py
```

**Checklist**:
- [ ] `scheduled_episode_creation_task` extracts `scheduled_time` from payload
- [ ] `scheduled_episode_creation_task` calls `_calculate_published_date()`
- [ ] `scheduled_episode_creation_task` passes `published_date` to episode creation
- [ ] `_calculate_published_date()` correctly converts time + timezone to UTC datetime
- [ ] Notification logic checks `published_date` before sending
- [ ] Deferred notification uses `scheduled_at` parameter

**Critical Issues (FAIL if any)**:
- `scheduled_time` not passed to episode creation
- `published_date` calculation incorrect
- Notifications not deferred for future episodes

---

### Stage 5: Notification Task Verification (HIGH)

**Commands to Run**:
```bash
# Check new notification task file
cat backend/app/tasks/notification_tasks.py

# Check task registration
grep -n "send_episode_notification" backend/app/tasks/__init__.py
```

**Checklist**:
- [ ] `notification_tasks.py` file created
- [ ] `send_episode_notification_task` function defined
- [ ] Task registered in `__init__.py`
- [ ] Task validates episode exists and is completed
- [ ] Task sends in-app notification
- [ ] Task sends email notification

**High Issues (should fix)**:
- Task not registered
- Missing validation
- Error handling incomplete

---

### Stage 6: Frontend Type Verification (CRITICAL)

**Commands to Run**:
```bash
# Check type updates
grep -n "publicPublishedDate\|publishedAt" frontend/lib/types/episode.ts
grep -n "public_published_date\|published_at" frontend/src/types/api/episodes.generated.ts

# Verify no old field names remain
grep -r "publishedAt" frontend/ --include="*.ts" --include="*.tsx" | grep -v node_modules | grep -v ".test."
```

**Checklist**:
- [ ] `publishedAt` renamed to `publicPublishedDate` in types
- [ ] `publishedDate` field added to types
- [ ] No remaining references to `publishedAt` in production code
- [ ] API response types match backend schemas

**Critical Issues (FAIL if any)**:
- Type mismatch between frontend and backend
- Old field names still in use

---

### Stage 7: TDD Compliance (CRITICAL)

**Commands to Run**:
```bash
# Run all backend tests
cd backend
pytest -v

# Check coverage
pytest --cov=backend --cov-report=term-missing

# Run specific F106 tests
pytest -v -k "f106 or visibility or published_date"
```

**Checklist**:
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 85%
- [ ] Unit tests for `_calculate_published_date()` exist
- [ ] Unit tests for visibility filter exist
- [ ] Integration tests for full visibility flow exist
- [ ] Tests for notification deferral exist

**Critical Issues (FAIL if any)**:
- Tests failing
- Coverage < 85%
- Missing tests for critical logic

---

### Stage 8: Security Review (HIGH)

**Commands to Run**:
```bash
# Run Bandit
cd backend
bandit -r app/ -ll

# Check for SQL injection
grep -r "f\".*SELECT\|f\".*WHERE" backend/app/ --include="*.py"
```

**Checklist**:
- [ ] No CRITICAL or HIGH Bandit issues
- [ ] No SQL injection vulnerabilities
- [ ] All queries use parameterized statements
- [ ] Visibility filter properly protects episode data

**High Issues (should fix)**:
- Security vulnerabilities found
- Unauthorized access possible

---

### Stage 9: Documentation Verification (HIGH)

**Commands to Run**:
```bash
# Check db_datamodel.md updated
git diff docs/db_datamodel.md

# Check for new content
grep -A 10 "public_published_date\|F106" docs/db_datamodel.md
```

**Checklist**:
- [ ] `docs/db_datamodel.md` updated with field rename
- [ ] `docs/db_datamodel.md` documents F106 `published_date` usage
- [ ] New indexes documented
- [ ] Constraint rename documented

**High Issues (should fix)**:
- Documentation not updated
- Documentation doesn't match implementation

---

### Stage 10: Performance Review (MEDIUM)

**Checklist**:
- [ ] Index on `published_date` created
- [ ] Composite index on `(podcast_id, published_date)` created
- [ ] Visibility filter uses indexed columns
- [ ] No N+1 queries introduced

**Medium Issues (can defer)**:
- Missing optimization opportunities
- Query could be improved

---

## Severity Levels

| Level | Description | Action |
|-------|-------------|--------|
| CRITICAL | Security, data loss, missing migration | MUST FIX |
| HIGH | Missing docs, broken functionality | SHOULD FIX |
| MEDIUM | Code style, optimization | CAN DEFER |
| LOW | Suggestions | NICE TO HAVE |

---

## Pass/Fail Decision

**PASS**: Zero CRITICAL + Zero HIGH issues
**FAIL**: Any CRITICAL or unresolved HIGH issues

---

## Output

Generate code review report:

**File**: `docs/reports/F106-code-review-report.md`

**Report Must Include**:
- Review summary (all stages)
- Issues found (categorized by severity)
- PASS/FAIL decision with justification
- Verification commands executed
- Test coverage percentage
- Next steps (merge if PASS, fix if FAIL)

---

## F106-Specific Verification

### Verify Core Functionality

1. **RTF Offset + published_date Flow**:
   ```
   Schedule created for 09:00 (user timezone: EST)
   → RTF offset calculated (e.g., 15 min for 15-min episode)
   → Cron triggers at 08:45 EST
   → scheduled_time "09:00" in payload
   → _calculate_published_date("09:00", "America/New_York")
   → published_date = 14:00 UTC (09:00 EST = 14:00 UTC)
   → Episode created with published_date = 14:00 UTC
   ```

2. **Visibility Filter**:
   ```sql
   -- At 13:30 UTC (08:30 EST): Episode NOT visible
   SELECT * FROM episodes WHERE published_date IS NULL OR published_date <= '2025-01-06 13:30:00+00'
   -- Returns: [] (episode has published_date = 14:00 UTC)

   -- At 14:01 UTC (09:01 EST): Episode IS visible
   SELECT * FROM episodes WHERE published_date IS NULL OR published_date <= '2025-01-06 14:01:00+00'
   -- Returns: [episode]
   ```

3. **Notification Deferral**:
   ```
   Episode completes at 08:50 EST (13:50 UTC)
   → published_date = 14:00 UTC (09:00 EST)
   → 14:00 > 13:50 (future)
   → Notification queued with scheduled_at = 14:00 UTC
   → Notification sent at 09:00 EST
   ```

---

**Review Prompt End**
