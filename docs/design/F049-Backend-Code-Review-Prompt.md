# F049-Backend-Code-Review-Prompt

**Task**: Review backend implementation for F049: Usage Tracking and Quota Enforcement
**Component**: Backend (FastAPI Services, API Endpoints)
**Agent Type**: Code Review Agent
**Workflow**: Workflow A - Phase 4: Code Review

---

## Context

Review the backend implementation for F049. Focus on service correctness, API compliance, error handling, and test coverage.

**Design Documents**:
- Read `docs/design/DD-F049-Backend.md` for implementation specifications
- Review implementation files in `backend/app/services/` and `backend/app/api/v1/`

---

## Review Checklist

### 1. UsageService Review

**File**: `backend/app/services/usage_service.py`

- [ ] **get_quota_balance()**: Returns all required fields (11 fields from schema)
- [ ] **Monthly usage calculation**: Respects billing period boundaries (current_period_start to current_period_end)
- [ ] **A la carte balance**: Excludes expired minutes (`expires_at > NOW()`)
- [ ] **track_consumption()**: Idempotent (checks for existing record before creating)
- [ ] **track_consumption()**: Rounds minutes down to integer
- [ ] **track_consumption()**: Uses negative value for consumption (`minutes = -X`)
- [ ] **Error handling**: Appropriate exceptions raised
- [ ] **Type hints**: All methods have return type annotations
- [ ] **Docstrings**: All public methods documented
- [ ] **Test coverage**: 90%+ coverage verified

**Critical Logic Checks**:
```python
# Monthly usage should filter by billing period
async def get_monthly_usage(self, user_id: UUID) -> int:
    # ✅ MUST use subscription.current_period_start and current_period_end
    # ❌ WRONG: Use current month (calendar boundaries)

# Idempotency check
async def track_consumption(self, user_id: UUID, episode_id: UUID, minutes: float):
    # ✅ MUST check if record already exists
    existing = await self.db.execute(
        select(UsageRecord).where(
            UsageRecord.episode_id == episode_id,
            UsageRecord.record_type == "consumption"
        )
    )
    if existing.scalar_one_or_none():
        return existing.scalar_one_or_none()  # Return existing, don't create new
```

---

### 2. QuotaEnforcementService Review

**File**: `backend/app/services/quota_enforcement_service.py`

- [ ] **pre_check_quota()**: Returns dict with all required fields (`allowed`, `reason`, `will_use_alacarte`, etc.)
- [ ] **pre_check_quota()**: Checks `total_available >= estimated_duration_minutes`
- [ ] **pre_check_quota()**: Sets `will_use_alacarte = True` when monthly quota insufficient
- [ ] **fail_safe_check()**: Raises `InsufficientQuotaError` when quota exhausted
- [ ] **check_single_episode_limit()**: Queries for episodes with status="processing"
- [ ] **check_single_episode_limit()**: Returns episode_id of processing episode
- [ ] **enforce_all_checks()**: Calls both single limit and quota checks
- [ ] **Test coverage**: 90%+ coverage verified

**Critical Logic Checks**:
```python
# Pre-check must validate total available
async def pre_check_quota(self, user_id: UUID, estimated_duration_minutes: int):
    balance = await self.usage_service.get_quota_balance(user_id)
    # ✅ CORRECT: Check total_available
    if balance["total_available"] < estimated_duration_minutes:
        return {"allowed": False, "reason": "Insufficient quota"}
    # ❌ WRONG: Only check monthly_quota_remaining (ignores a la carte)

# Fail-safe must raise exception
async def fail_safe_check(self, user_id: UUID, estimated_duration_minutes: int):
    # ✅ MUST raise InsufficientQuotaError
    # ❌ WRONG: Return False or dict (this is a fail-safe, not a check)
```

---

### 3. API Endpoints Review

**File**: `backend/app/api/v1/quota.py`

- [ ] **GET /users/me/quota/balance**: Returns `QuotaBalanceResponse` schema
- [ ] **GET /users/me/quota/history**: Accepts `limit` query parameter (max 100)
- [ ] **GET /users/me/quota/history**: Returns list of usage records with episode info
- [ ] **GET /users/me/quota/expiring**: Returns a la carte minutes expiring within 7 days
- [ ] **Error handling**: Appropriate HTTP status codes (404, 500)
- [ ] **Authentication**: All endpoints require `get_current_user`
- [ ] **OpenAPI docs**: All endpoints documented with descriptions

**File**: `backend/app/api/v1/episodes.py` (UPDATES)

- [ ] **Episode generation**: Added `estimated_duration_minutes` query parameter
- [ ] **Quota enforcement**: Calls `enforce_all_checks()` before generation
- [ ] **Error handling**: Returns 402 for `InsufficientQuotaError`
- [ ] **Error handling**: Returns 429 for `TooManyRequestsError`
- [ ] **No breaking changes**: Existing episode generation still works

---

### 4. Webhook Integration Review

**File**: `backend/app/api/v1/stripe_webhooks.py` (UPDATES)

- [ ] **invoice.payment_succeeded**: Grants monthly quota on subscription renewal
- [ ] **Quota grant record**: Uses `record_type="monthly_quota"`
- [ ] **Quota grant record**: Sets `expires_at=None` (monthly quota doesn't expire)
- [ ] **Quota grant record**: Associates with `invoice_id`
- [ ] **No breaking changes**: Existing F047 webhook logic preserved

---

### 5. Test Coverage Review

**Required Coverage**: 90%+ for all services, 85%+ for API endpoints

```bash
# Run coverage report
pytest backend/tests -v --cov=backend/app/services --cov=backend/app/api/v1/quota.py --cov-report=term-missing

# Check coverage thresholds
pytest backend/tests --cov=backend/app --cov-fail-under=90
```

**Review**:
- [ ] `UsageService`: 90%+ coverage
- [ ] `QuotaEnforcementService`: 90%+ coverage
- [ ] `quota.py` endpoints: 85%+ coverage
- [ ] `episodes.py` updates: 85%+ coverage
- [ ] Integration tests: Cover all critical flows

**Missing Coverage Common Issues**:
- Exception handling branches not tested
- Edge cases not covered (expired a la carte, free user with no subscription)
- Error responses not tested (402, 429 status codes)

---

### 6. Code Quality Review

- [ ] **Type safety**: All functions have type hints
- [ ] **No hardcoded values**: Configuration values from `tier_configurations` table
- [ ] **No SQL injection**: All queries use parameterized queries or ORM
- [ ] **No race conditions**: Idempotency checks prevent double-charging
- [ ] **Proper async/await**: All database calls use `await`
- [ ] **Error messages**: User-friendly, no sensitive data exposed
- [ ] **Logging**: Important operations logged (consumption tracking, quota exhaustion)

---

### 7. Security Review

- [ ] **Authentication**: All quota endpoints require authentication
- [ ] **Authorization**: Users can only access their own quota data
- [ ] **No information leakage**: Error messages don't expose system details
- [ ] **Input validation**: `estimated_duration_minutes` validated (positive integer)
- [ ] **SQL injection prevention**: Parameterized queries or ORM used

---

## Review Report Template

**File**: `claudedocs/F049-Backend-Code-Review-Report.md`

```markdown
# F049 Backend Code Review Report

**Date**: [Date]
**Reviewer**: [Agent]
**Status**: ✅ APPROVED | ⚠️ NEEDS CHANGES | ❌ REJECTED

## Summary
[Brief summary of review findings]

## Service Review

### UsageService
- [ ] ✅ All methods implemented correctly
- [ ] ✅ Idempotency check works
- [ ] ✅ 90%+ test coverage
- Issues: [List or "None"]

### QuotaEnforcementService
- [ ] ✅ Pre-check logic correct
- [ ] ✅ Fail-safe raises exception
- [ ] ✅ 90%+ test coverage
- Issues: [List or "None"]

## API Endpoints Review
- [ ] ✅ All endpoints implemented
- [ ] ✅ Correct HTTP status codes
- [ ] ✅ OpenAPI docs updated
- [ ] ✅ 85%+ test coverage
- Issues: [List or "None"]

## Test Coverage
- UsageService: [X]% (target: 90%)
- QuotaEnforcementService: [X]% (target: 90%)
- API endpoints: [X]% (target: 85%)

## Issues Found
[List all issues with severity: CRITICAL, MAJOR, MINOR]

1. **[SEVERITY]** Issue description
   - File: [file path]
   - Line: [line number]
   - Fix required: [description]

## Security Issues
[List or "None"]

## Performance Issues
[List or "None"]

## Recommendations
[List improvements or "None"]

## Approval Decision
- [ ] ✅ APPROVED - Ready for frontend implementation
- [ ] ⚠️ NEEDS CHANGES - Fixes required (see issues list)
- [ ] ❌ REJECTED - Major issues, needs reimplementation

## Next Steps
[What needs to happen next]
```

---

## Approval Criteria

**APPROVED** if:
- ✅ All services implemented correctly
- ✅ 90%+ test coverage achieved
- ✅ All API endpoints working
- ✅ No security issues
- ✅ No breaking changes to F047/F048

**NEEDS CHANGES** if:
- ⚠️ Minor bugs found (can be fixed quickly)
- ⚠️ Coverage 85-89% (close to target)
- ⚠️ Missing docstrings or type hints

**REJECTED** if:
- ❌ Major logic errors (idempotency broken, quota calculation wrong)
- ❌ Coverage <85%
- ❌ Security vulnerabilities found
- ❌ Breaking changes to existing functionality
