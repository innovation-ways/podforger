# F096 Agent Launch Sequence

**Feature**: F096 - Schedule Timezone Conversion & RTF Unification
**Design Document**: `docs/design/DD-F096-Schedule-Timezone-RTF-Unification.md`
**Workflow**: Workflow B - Fast Track (Backend-only bug fix)

---

## Feature Summary

This feature fixes two critical bugs in the podcast episode scheduling system:

1. **Timezone Conversion Bug**: When users select 9:00 AM in their local timezone (e.g., EST), the system currently stores the cron as `0 9 * * *` and executes at 9:00 UTC, causing episodes to be delivered at 4:00 AM local time instead of 9:00 AM.

2. **RTF Application Inconsistency**: The direct Schedule API doesn't apply RTF (Real-Time Factor) offset for episode generation lead time, while `EpisodeSchedulingService` does.

**Solution**:
- Read user timezone from `user_preferences.timezone`
- Apply RTF offset to calculate generation start time
- Convert local time to UTC before storing cron expression
- Store `user_timezone` on the schedule for display purposes

---

## Phase Overview

| Phase | Description | Est. Hours | Dependencies |
|-------|-------------|------------|--------------|
| 1 | Backend Implementation | 2-4 | None |
| 2 | Backend Code Review | 1-2 | Phase 1 |
| 3 | Integration Testing | 0.5-1 | Phase 2 PASS |

**Note**: This is a backend-only feature (Workflow B). No frontend changes required.

---

## Agent Launch Instructions

### Phase 1: Backend Implementation (MUST RUN FIRST)

```
Please implement the backend portion of F096 - Schedule Timezone Conversion & RTF Unification.

Read and follow the implementation prompt:
docs/prompts/F096-backend-implementation-prompt.md

Key requirements:
- Create new utility module: backend/app/services/schedule_utils.py
  - parse_cron_expression() - Parse cron into components
  - apply_rtf_offset() - Subtract RTF minutes from time
  - convert_local_hour_to_utc() - Convert user timezone to UTC
  - build_cron_expression() - Rebuild cron from components
  - get_user_timezone() - Fetch from user_preferences
  - get_rtf_value() - Fetch from podforger_config

- Modify backend/app/api/v1/podcast_schedules.py:
  - In create_podcast_schedule(), apply timezone conversion and RTF offset
  - Store UTC cron and user_timezone on schedule

- Ensure Podcast.get_calculated_duration_minutes() exists

- Follow TDD: Write tests FIRST, then implementation
- Test coverage >= 95% for new code

Create implementation report when done:
docs/reports/F096-backend-implementation-report.md
```

**Verify before proceeding**:
- [ ] All unit tests pass: `pytest tests/unit/services/test_schedule_utils.py -v`
- [ ] All integration tests pass: `pytest tests/integration/api/test_schedule_timezone_f096.py -v`
- [ ] Coverage >= 95%: `pytest --cov=app/services/schedule_utils --cov-report=term-missing`
- [ ] Manual test: Create schedule as EST user, verify stored cron is NOT `0 9 * * *`

---

### Phase 2: Backend Code Review (After Phase 1)

```
Please review the backend implementation of F096 - Schedule Timezone Conversion & RTF Unification.

Read and follow the review prompt:
docs/prompts/F096-backend-review-prompt.md

Review areas:
- Utility module completeness and correctness
- Cron parsing accuracy
- RTF offset calculation
- Timezone conversion (including edge cases)
- API integration (correct usage of utility functions)
- Backward compatibility (existing schedules unchanged)
- TDD compliance (test coverage and quality)
- Security (input validation, no injection)
- Code quality (linting, types, docstrings)

Create review report:
docs/reports/F096-backend-code-review-report.md

Decision: PASS (merge to main) or FAIL (require fixes)
```

**Blockers for Phase 3**:
- Any CRITICAL issues must be resolved
- Any HIGH issues must be resolved or have mitigation plan

---

### Phase 3: Integration Testing (After Phase 2 PASS)

```
Please perform integration testing for F096 - Schedule Timezone Conversion & RTF Unification.

Test scenarios:
1. EST user creates daily 9 AM schedule:
   - Stored cron should be ~"45 12 * * *" or "45 13 * * *" (DST dependent)
   - user_timezone should be "America/New_York"

2. UTC user creates daily 9 AM schedule:
   - Stored cron should be "45 8 * * *" (only RTF offset)
   - user_timezone should be "UTC"

3. User with no timezone creates schedule:
   - Should default to UTC
   - Stored cron should only have RTF offset

4. Weekly schedule (Monday 10 AM):
   - Day of week should be preserved in converted cron

5. Monthly schedule (15th at 2 PM):
   - Day of month should be preserved in converted cron

6. Invalid cron expression:
   - Should return 400 Bad Request

7. Existing schedules:
   - Should NOT be modified by F096 changes

Run commands:
cd backend && pytest tests/integration/api/test_schedule_timezone_f096.py -v

Create integration test report:
docs/reports/F096-integration-test-report.md

Include:
- Test scenarios and results
- Database verification queries
- Any issues found
```

---

## Execution Order

### Sequential Execution (Required for this feature)

```
Phase 1 → Phase 2 → Phase 3
```

**Note**: Parallel execution not applicable - this is a single-track backend feature.

---

## Pre-Launch Checklist

Before launching implementation agent:

- [ ] Design document reviewed and approved: `docs/design/DD-F096-Schedule-Timezone-RTF-Unification.md`
- [ ] RTF config exists in database:
  ```sql
  SELECT * FROM podforger_config
  WHERE module = 'global' AND config_key = 'rtf_schedule_value';
  ```
- [ ] User preferences table has timezone column:
  ```sql
  SELECT column_name FROM information_schema.columns
  WHERE table_name = 'user_preferences' AND column_name = 'timezone';
  ```
- [ ] Test user has timezone set:
  ```sql
  UPDATE user_preferences SET timezone = 'America/New_York'
  WHERE user_id = (SELECT user_id FROM users WHERE email = 'test@example.com');
  ```
- [ ] Docker environment is working
- [ ] Backend API accessible at localhost:8000
- [ ] Database accessible

---

## Reference Documents

| Document | Purpose |
|----------|---------|
| `docs/design/DD-F096-Schedule-Timezone-RTF-Unification.md` | Full design specification |
| `docs/prompts/F096-backend-implementation-prompt.md` | Backend implementation guide |
| `docs/prompts/F096-backend-review-prompt.md` | Backend code review checklist |
| `CLAUDE.md` | Project conventions and guidelines |
| `docs/AI_DEVELOPMENT_GUIDELINE.md` | TDD and quality requirements |

---

## Reference Source Files

### Backend (To Create)
- `backend/app/services/schedule_utils.py` - NEW: Timezone/RTF utility functions
- `backend/tests/unit/services/test_schedule_utils.py` - NEW: Unit tests
- `backend/tests/unit/api/test_podcast_schedules_f096.py` - NEW: API unit tests
- `backend/tests/integration/api/test_schedule_timezone_f096.py` - NEW: Integration tests

### Backend (To Modify)
- `backend/app/api/v1/podcast_schedules.py` - Add timezone conversion and RTF
- `backend/app/models/podcast.py` - Ensure `get_calculated_duration_minutes()` exists

### No Changes Required
- Frontend - No changes (timezone read from user profile)
- Database schema - No migrations (uses existing columns)
- API contracts - No changes (internal logic fix)

---

## Success Criteria

F096 is complete when:

1. **Timezone Conversion**: New schedules have cron converted to UTC
   - EST user's 9 AM → stored as ~14:00 UTC (DST dependent)
   - UTC user's 9 AM → stored as 09:00 UTC (unchanged)

2. **RTF Offset Applied**: Generation starts before publication time
   - 15-min podcast with RTF=1.0 → 15 min offset
   - 9:00 AM publication → 8:45 AM generation

3. **User Timezone Stored**: `scheduled_tasks.user_timezone` populated

4. **Backward Compatible**: Existing schedules unchanged

5. **All Tests Pass**: Unit and integration tests at 100%

6. **Coverage Met**: >= 95% for new code

7. **Code Review PASSED**: No CRITICAL or HIGH issues

---

## Rollback Plan

If issues occur during deployment:

1. **Revert Code Changes**:
   ```bash
   git revert <f096-commit-sha>
   git push origin main
   ```

2. **No Database Rollback Needed**: No schema changes were made

3. **Verify**:
   - Schedule creation works
   - Existing schedules unaffected
   - No errors in logs

**Note**: This feature is additive - existing schedules are not modified, so rollback is safe.

---

## Post-Launch Verification

After deploying to production:

1. **Set Test User Timezone**:
   ```sql
   UPDATE user_preferences SET timezone = 'America/New_York'
   WHERE user_id = '<your-user-id>';
   ```

2. **Create Test Schedule**:
   - Via UI or API, create a daily 9:00 AM schedule
   - Podcast should have known duration (e.g., 15 min)

3. **Verify Stored Cron**:
   ```sql
   SELECT task_id, cron_expression, user_timezone, created_at
   FROM scheduled_tasks
   ORDER BY created_at DESC
   LIMIT 1;
   ```
   - cron_expression should NOT be `0 9 * * *`
   - cron_expression should be ~`45 13 * * *` or `45 14 * * *`
   - user_timezone should be `America/New_York`

4. **Check Logs**:
   ```bash
   docker logs podforger-backend 2>&1 | grep f096
   ```
   - Should see `f096_cron_transformed` log entries

5. **Verify Execution** (next day):
   - Wait for schedule to trigger
   - Verify episode generation starts at correct UTC time
   - Verify user receives episode at correct local time

---

## Test Data Requirements

Ensure test database has:

1. **RTF Config Value**:
   ```sql
   INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable, created_date, updated_date)
   VALUES ('global', 'rtf_schedule_value', '1.0', 'float', 'RTF multiplier for schedule offset', true, CURRENT_DATE, CURRENT_DATE)
   ON CONFLICT (module, config_key) DO UPDATE SET config_value = '1.0';
   ```

2. **User with Timezone**:
   ```sql
   UPDATE user_preferences SET timezone = 'America/New_York'
   WHERE user_id = '<test-user-id>';
   ```

3. **Podcast with Known Duration**:
   - Podcast with `segment_mix` that calculates to 15 minutes
   - Or podcast that defaults to 15 minutes

4. **Existing Schedule** (for backward compatibility test):
   - At least one existing schedule with old-format cron

---

## Timezone Reference

| Timezone | UTC Offset (Standard) | UTC Offset (DST) |
|----------|----------------------|------------------|
| America/New_York | UTC-5 (EST) | UTC-4 (EDT) |
| America/Los_Angeles | UTC-8 (PST) | UTC-7 (PDT) |
| America/Chicago | UTC-6 (CST) | UTC-5 (CDT) |
| Europe/London | UTC+0 (GMT) | UTC+1 (BST) |
| Europe/Paris | UTC+1 (CET) | UTC+2 (CEST) |
| Asia/Tokyo | UTC+9 (JST) | No DST |
| Australia/Sydney | UTC+10 (AEST) | UTC+11 (AEDT) |

**Note**: Current date determines which offset applies.

---

## Troubleshooting

### Schedule still executing at wrong time

1. Check stored cron is in UTC:
   ```sql
   SELECT cron_expression, user_timezone FROM scheduled_tasks WHERE task_id = <id>;
   ```

2. Verify APScheduler is running in UTC:
   ```python
   # In task_scheduler.py, should see:
   self.scheduler = AsyncIOScheduler(timezone="UTC")
   ```

3. Check RTF was applied (minute should not be 0 for :00 schedules):
   - If minute is 0, RTF may not be applied

### Timezone conversion not happening

1. Check user has timezone set:
   ```sql
   SELECT timezone FROM user_preferences WHERE user_id = '<user-id>';
   ```

2. Check logs for conversion:
   ```bash
   grep "f096_timezone_conversion" /var/log/podforger/backend.log
   ```

### RTF offset not applied

1. Check RTF config exists:
   ```sql
   SELECT * FROM podforger_config WHERE config_key = 'rtf_schedule_value';
   ```

2. Check podcast duration method:
   ```python
   podcast.get_calculated_duration_minutes()
   ```

---

**Document End**
