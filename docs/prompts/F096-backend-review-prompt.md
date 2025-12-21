# Code Review Prompt: F096 - Schedule Timezone Conversion & RTF Unification (Backend)

**Feature ID**: F096
**Design Document**: `docs/design/DD-F096-Schedule-Timezone-RTF-Unification.md`
**Implementation Report**: `docs/reports/F096-backend-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-12-21
**Workflow**: Workflow B - Phase 3 (Code Review)

---

## AI Development Strategy Context

This prompt follows the AI Development Strategy. For detailed agent behavior, reference:
- **Code Reviewer Agent**: `docs/prompts/agents/06_CODE_REVIEWER_AGENT.md`

**Key Review Areas**:
- Timezone conversion correctness
- RTF offset calculation accuracy
- Backward compatibility (existing schedules unchanged)
- Test coverage enforcement (95%+)
- Security (input validation, SQL injection prevention)

---

## Mission

You are an **AI Code Reviewer Agent** reviewing the backend implementation of F096.

**Read These Documents Completely**:
1. Design Document: `docs/design/DD-F096-Schedule-Timezone-RTF-Unification.md`
2. Implementation Report: `docs/reports/F096-backend-implementation-report.md`
3. AI Development Guideline: `docs/AI_DEVELOPMENT_GUIDELINE.md`

---

## Review Stages

### Stage 1: New Utility Module Verification (CRITICAL)

**Verify schedule_utils.py exists and has correct structure**:

```bash
# Check file exists
ls -la backend/app/services/schedule_utils.py

# Verify exports
grep -E "^def |^async def |^class " backend/app/services/schedule_utils.py
```

**Checklist**:
- [ ] File exists at `backend/app/services/schedule_utils.py`
- [ ] `ParsedCronExpression` dataclass exists with correct fields
- [ ] `parse_cron_expression()` function exists
- [ ] `apply_rtf_offset()` function exists
- [ ] `convert_local_hour_to_utc()` function exists
- [ ] `build_cron_expression()` function exists
- [ ] `get_user_timezone()` async function exists
- [ ] `get_rtf_value()` async function exists
- [ ] All functions have docstrings with examples
- [ ] Proper type hints on all functions

**Critical Issues (FAIL if found)**:
- Missing any of the required functions
- Incorrect function signatures
- Missing type hints

---

### Stage 2: Cron Parsing Verification (CRITICAL)

**Verify parse_cron_expression() logic**:

```bash
# Check parse function implementation
grep -A30 "def parse_cron_expression" backend/app/services/schedule_utils.py
```

**Checklist**:
- [ ] Validates 5-part cron format (minute hour day_of_month month day_of_week)
- [ ] Raises `ValueError` for invalid format
- [ ] Correctly identifies daily frequency (both day fields are "*")
- [ ] Correctly identifies weekly frequency (day_of_week is set)
- [ ] Correctly identifies monthly frequency (day_of_month is set)
- [ ] Handles edge cases (Sunday = 0, day 31, etc.)

**Test Edge Cases**:
- [ ] `"0 9 * * *"` -> daily, hour=9, minute=0
- [ ] `"30 10 * * 1"` -> weekly, Monday, hour=10, minute=30
- [ ] `"0 14 15 * *"` -> monthly, day 15, hour=14
- [ ] `"0 9 *"` -> ValueError (too few parts)
- [ ] `"0 9 * * * *"` -> ValueError (too many parts)

---

### Stage 3: RTF Offset Verification (CRITICAL)

**Verify apply_rtf_offset() logic**:

```bash
# Check RTF offset implementation
grep -A25 "def apply_rtf_offset" backend/app/services/schedule_utils.py
```

**Checklist**:
- [ ] Correctly subtracts offset from time
- [ ] Handles midnight wraparound (e.g., 0:30 - 60min = 23:30)
- [ ] Returns tuple of (hour, minute)
- [ ] Handles zero offset (returns unchanged)
- [ ] Handles large offsets (> 60 minutes)

**Test Cases**:
- [ ] `(9, 0, 15)` -> `(8, 45)` - Simple 15-min offset
- [ ] `(0, 30, 60)` -> `(23, 30)` - Midnight wrap
- [ ] `(10, 0, 120)` -> `(8, 0)` - 2-hour offset
- [ ] `(9, 0, 0)` -> `(9, 0)` - Zero offset

---

### Stage 4: Timezone Conversion Verification (CRITICAL)

**Verify convert_local_hour_to_utc() logic**:

```bash
# Check timezone conversion implementation
grep -A35 "def convert_local_hour_to_utc" backend/app/services/schedule_utils.py
```

**Checklist**:
- [ ] Uses `zoneinfo.ZoneInfo` for timezone handling
- [ ] Returns unchanged for UTC timezone
- [ ] Handles invalid timezone gracefully (returns unchanged)
- [ ] Uses current date for offset calculation
- [ ] Correctly handles positive offsets (e.g., Asia/Tokyo UTC+9)
- [ ] Correctly handles negative offsets (e.g., America/New_York UTC-5)
- [ ] Preserves minutes through conversion
- [ ] Logs warning for invalid timezones

**Test Cases**:
- [ ] `(9, 0, "UTC")` -> `(9, 0)` - No conversion
- [ ] `(9, 0, "America/New_York")` -> `(13 or 14, 0)` - EST/EDT
- [ ] `(18, 0, "Asia/Tokyo")` -> `(9, 0)` - JST UTC+9
- [ ] `(9, 0, "Invalid/Timezone")` -> `(9, 0)` - Fallback

---

### Stage 5: API Integration Verification (CRITICAL)

**Verify podcast_schedules.py modifications**:

```bash
# Check imports
grep -n "from app.services.schedule_utils import" backend/app/api/v1/podcast_schedules.py

# Check create_podcast_schedule modifications
grep -A100 "async def create_podcast_schedule" backend/app/api/v1/podcast_schedules.py
```

**Checklist**:
- [ ] Imports all required schedule_utils functions
- [ ] Calls `get_user_timezone()` to fetch user's timezone
- [ ] Calls `parse_cron_expression()` with error handling
- [ ] Calls `podcast.get_calculated_duration_minutes()` for RTF
- [ ] Calls `get_rtf_value()` to fetch RTF config
- [ ] Calls `apply_rtf_offset()` with calculated offset
- [ ] Calls `convert_local_hour_to_utc()` with user timezone
- [ ] Calls `build_cron_expression()` to create UTC cron
- [ ] Passes `utc_cron` (not original) to `create_scheduled_task()`
- [ ] Passes `user_timezone` to `create_scheduled_task()`
- [ ] Has appropriate logging at each step
- [ ] Returns 400 for invalid cron expression

**Critical Issues (FAIL if found)**:
- Still using original `request.cron_expression` directly
- Not applying RTF offset
- Not converting to UTC
- Not storing user_timezone

---

### Stage 6: Podcast Duration Method Verification (HIGH)

**Verify Podcast.get_calculated_duration_minutes() exists**:

```bash
# Check podcast model method
grep -A15 "def get_calculated_duration_minutes" backend/app/models/podcast.py
```

**Checklist**:
- [ ] Method exists on Podcast model
- [ ] Returns integer minutes
- [ ] Has sensible default (10-15 minutes)
- [ ] Handles missing segment_mix gracefully

---

### Stage 7: TDD Compliance Verification (CRITICAL)

**Run Tests**:

```bash
# Run unit tests for schedule_utils
pytest backend/tests/unit/services/test_schedule_utils.py -v

# Run unit tests for API changes
pytest backend/tests/unit/api/test_podcast_schedules_f096.py -v

# Run integration tests
pytest backend/tests/integration/api/test_schedule_timezone_f096.py -v

# Check coverage
pytest --cov=backend/app/services/schedule_utils --cov=backend/app/api/v1/podcast_schedules --cov-report=term-missing
```

**Checklist**:
- [ ] Unit test file exists: `tests/unit/services/test_schedule_utils.py`
- [ ] Unit test file exists: `tests/unit/api/test_podcast_schedules_f096.py`
- [ ] Integration test file exists: `tests/integration/api/test_schedule_timezone_f096.py`
- [ ] All unit tests pass (100% pass rate)
- [ ] All integration tests pass (100% pass rate)
- [ ] Test coverage >= 95% for new code

**Test Scenarios Verified**:
- [ ] Daily cron parsing
- [ ] Weekly cron parsing
- [ ] Monthly cron parsing
- [ ] RTF offset calculation
- [ ] Midnight wraparound
- [ ] UTC timezone (no conversion)
- [ ] EST timezone conversion
- [ ] PST timezone conversion
- [ ] Tokyo timezone conversion
- [ ] Invalid timezone handling
- [ ] No timezone preference (defaults to UTC)
- [ ] Weekly schedule preserves day of week
- [ ] Monthly schedule preserves day of month
- [ ] Invalid cron returns 400

---

### Stage 8: Backward Compatibility Verification (HIGH)

**Verify existing schedules are not affected**:

```bash
# Check no migration exists for F096
ls -la backend/alembic/versions/*f096*.py 2>/dev/null || echo "No migration (expected)"

# Check existing schedules still work
psql -d podforger -c "SELECT task_id, cron_expression, user_timezone FROM scheduled_tasks LIMIT 5;"
```

**Checklist**:
- [ ] No database migration created (as per design)
- [ ] Existing schedules retain original cron expressions
- [ ] Existing schedules can still be read and updated
- [ ] Only NEW schedules get UTC conversion applied

---

### Stage 9: Security Review (HIGH)

**Run Security Scan**:

```bash
bandit -r backend/app/services/schedule_utils.py -ll
bandit -r backend/app/api/v1/podcast_schedules.py -ll
```

**Checklist**:
- [ ] No CRITICAL issues
- [ ] No HIGH issues
- [ ] Uses parameterized queries (SQLAlchemy ORM)
- [ ] No SQL injection vulnerabilities
- [ ] Input validation for cron expressions
- [ ] Timezone validation (ZoneInfo validates)
- [ ] No arbitrary code execution from cron parsing

**Security Considerations**:
- [ ] Cron expression parsed safely (no eval)
- [ ] Invalid timezones don't crash (caught exception)
- [ ] Error messages don't leak sensitive info

---

### Stage 10: Code Quality Review (MEDIUM)

**Run Linting**:

```bash
ruff check backend/app/services/schedule_utils.py
ruff check backend/app/api/v1/podcast_schedules.py
mypy backend/app/services/schedule_utils.py
mypy backend/app/api/v1/podcast_schedules.py
```

**Checklist**:
- [ ] No linting errors
- [ ] No type errors
- [ ] Docstrings present on all functions
- [ ] Code follows project conventions
- [ ] Imports properly organized
- [ ] Logging follows project patterns (structlog)
- [ ] Comments explain non-obvious logic

---

### Stage 11: Performance Review (MEDIUM)

**Check for performance issues**:

```bash
# Look for potential N+1 queries
grep -n "await.*db\|await.*session" backend/app/services/schedule_utils.py
```

**Checklist**:
- [ ] Only 1 query for user timezone
- [ ] Only 1 query for RTF config value
- [ ] Timezone conversion is in-memory (fast)
- [ ] No unnecessary database queries
- [ ] No blocking I/O operations

---

## PASS/FAIL Criteria

**Decision Criteria**:
- **PASS**: Zero CRITICAL issues + Zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

**Critical Issues (auto-FAIL)**:
- Timezone conversion not applied
- RTF offset not applied
- Original cron used instead of UTC cron
- user_timezone not stored
- Tests not passing
- Coverage < 90%

**High Issues (require resolution)**:
- Missing edge case handling
- Incomplete error handling
- Security vulnerability
- Performance regression

---

## Output: Code Review Report

Generate report at: `docs/reports/F096-backend-code-review-report.md`

**Report Must Include**:
1. Review summary (all stages)
2. Issues found (categorized by severity)
3. PASS/FAIL decision
4. Test coverage percentage
5. Verification commands used
6. Recommendations

**Report Template**:

```markdown
# F096 Backend Code Review Report

**Feature**: F096 - Schedule Timezone Conversion & RTF Unification
**Reviewer**: AI Code Reviewer Agent
**Date**: YYYY-MM-DD
**Result**: PASS/FAIL

## Summary

[Overview of review findings]

## Stage Results

| Stage | Status | Issues |
|-------|--------|--------|
| 1. Utility Module | PASS/FAIL | [count] |
| 2. Cron Parsing | PASS/FAIL | [count] |
| 3. RTF Offset | PASS/FAIL | [count] |
| 4. Timezone Conversion | PASS/FAIL | [count] |
| 5. API Integration | PASS/FAIL | [count] |
| 6. Podcast Duration | PASS/FAIL | [count] |
| 7. TDD Compliance | PASS/FAIL | [count] |
| 8. Backward Compat | PASS/FAIL | [count] |
| 9. Security | PASS/FAIL | [count] |
| 10. Code Quality | PASS/FAIL | [count] |
| 11. Performance | PASS/FAIL | [count] |

## Issues Found

### Critical
[List or "None"]

### High
[List or "None"]

### Medium
[List or "None"]

### Low
[List or "None"]

## Test Coverage

- schedule_utils.py: XX%
- podcast_schedules.py (F096 changes): XX%
- Overall for new code: XX%

## Verification Commands Used

[List of commands run]

## Recommendations

[Suggestions for improvement]

## Decision

**PASS/FAIL**: [Decision with justification]
```

---

## Manual Verification Script

After code review, run this manual verification:

```bash
#!/bin/bash
# F096 Manual Verification Script

echo "=== F096 Manual Verification ==="

# 1. Set user timezone
psql -d podforger -c "
UPDATE user_preferences
SET timezone = 'America/New_York'
WHERE user_id = (SELECT user_id FROM users LIMIT 1);
"

# 2. Check RTF config exists
psql -d podforger -c "
SELECT * FROM podforger_config
WHERE module = 'global' AND config_key = 'rtf_schedule_value';
"

# 3. Create a test schedule via API (use curl or httpie)
# curl -X POST http://localhost:8000/api/v1/podcasts/{id}/schedules \
#   -H "Authorization: Bearer {token}" \
#   -H "Content-Type: application/json" \
#   -d '{"cronExpression": "0 9 * * *", "isActive": true}'

# 4. Check stored cron is NOT "0 9 * * *"
psql -d podforger -c "
SELECT task_id, cron_expression, user_timezone, created_at
FROM scheduled_tasks
ORDER BY created_at DESC
LIMIT 5;
"

echo "=== Verification Complete ==="
```

---

**Review Prompt End**
