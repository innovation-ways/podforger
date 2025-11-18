# F048-Backend-Code-Review-Prompt

**Task**: Code review for F048 backend implementation
**Component**: Backend (FastAPI Services, API Endpoints, Feature Gates)
**Agent Type**: Code Review Agent
**Workflow**: Workflow A (Full Pipeline) - Phase 4: Code Review

---

## Context

You are reviewing the backend implementation for F048: Subscription Tier Implementation. The implementation agent has completed services, API endpoints, and feature gates. Your job is to validate quality, correctness, and adherence to specifications.

**Design Documents**:
- Read `docs/design/DD-F048-Backend.md` for specifications
- Read `docs/design/DD-F048-Overview.md` for business rules

**Implementation Files to Review**:
- Services: `backend/app/services/tier_service.py`, `quota_service.py`, `downgrade_service.py`
- API Endpoints: `backend/app/api/v1/tiers.py`, `backend/app/api/v1/admin/tiers.py`
- Feature Gates: `backend/app/core/feature_gates.py`
- Webhooks: `backend/app/api/v1/stripe_webhooks.py` (modifications)
- Tests: `backend/tests/unit/services/*`, `backend/tests/integration/api/*`

---

## Review Checklist

### 1. Service Layer Quality (CRITICAL)

#### 1.1 TierService (`tier_service.py`)

**Verify** methods implemented:
- [ ] `get_user_tier(user_id)` - Determines tier from active subscription
- [ ] `get_tier_config(tier_name)` - Fetches tier configuration
- [ ] `get_user_tier_config(user_id)` - Gets user's tier config
- [ ] `check_feature_access(user_id, feature)` - Checks feature gate
- [ ] `get_all_tiers()` - Returns all active tiers
- [ ] `get_tier_comparison()` - Returns pricing page data

**Verify** business logic:
- [ ] Active subscription check: `status='active' AND current_period_end > now()`
- [ ] Default to 'free' if no active subscription
- [ ] Request-level caching implemented
- [ ] Performance: Tier determination < 50ms

**Issues to Flag**:
- ❌ Missing methods from spec
- ❌ Incorrect subscription status check (missing expiry check)
- ❌ No caching (performance risk)
- ❌ Incorrect SQL queries (N+1 queries, missing indexes)

#### 1.2 QuotaService (`quota_service.py`)

**Verify** methods implemented:
- [ ] `can_create_podcast(user_id)` - Checks podcast quota
- [ ] `can_generate_episode(user_id, duration)` - Checks episode quota
- [ ] `get_quota_summary(user_id)` - Returns quota usage summary
- [ ] `_get_alacarte_balance(user_id)` - Gets a la carte minutes
- [ ] `_get_monthly_usage(user_id)` - Calculates monthly usage

**Verify** business logic:
- [ ] A la carte minutes OVERRIDE episode duration limit
- [ ] A la carte minutes DO NOT override max podcasts limit
- [ ] Monthly usage calculated from billing period (not calendar month for Pro)
- [ ] Free users use calendar month for billing period
- [ ] Consumption order: A la carte first, then monthly quota

**Issues to Flag**:
- ❌ A la carte logic incorrect (doesn't override duration limit)
- ❌ Monthly usage calculation wrong (uses calendar month for Pro)
- ❌ Missing validation (negative durations allowed)
- ❌ No handling of NULL max_podcasts (unlimited)

#### 1.3 DowngradeService (`downgrade_service.py`)

**Verify** methods implemented:
- [ ] `execute_downgrade(user_id, from_tier, to_tier)` - Executes side effects
- [ ] `get_affected_podcasts_preview(user_id, target_tier)` - Preview for UI

**Verify** downgrade logic:
- [ ] Marks OLDEST podcasts as read-only (by created_at ASC)
- [ ] Auto-unpublishes public podcasts exceeding limit
- [ ] Sends notification to user
- [ ] Returns affected podcast IDs
- [ ] No action if within new tier limit

**Issues to Flag**:
- ❌ Marks NEWEST instead of OLDEST podcasts
- ❌ Doesn't unpublish public podcasts
- ❌ No notification sent
- ❌ Transaction not committed

---

### 2. API Endpoints (CRITICAL)

#### 2.1 Public Endpoints (`api/v1/tiers.py`)

**Verify** endpoints exist:
- [ ] `GET /api/v1/tiers` - Tier comparison (public, no auth)
- [ ] `GET /api/v1/users/me/tier` - Current user tier (requires auth)
- [ ] `GET /api/v1/users/me/downgrade-preview` - Downgrade preview (requires auth)

**Verify** response formats:
- [ ] `/tiers` returns `TierComparisonResponse` schema
- [ ] `/users/me/tier` returns `UserTierResponse` with quota data
- [ ] Error responses use consistent format (error, message, details)

**Verify** authentication:
- [ ] `/tiers` endpoint is PUBLIC (no auth required)
- [ ] Other endpoints require authentication

**Issues to Flag**:
- ❌ Missing endpoints
- ❌ `/tiers` requires auth (should be public)
- ❌ Incorrect response schema
- ❌ Missing error handling

#### 2.2 Admin Endpoints (`api/v1/admin/tiers.py`)

**Verify** endpoints exist:
- [ ] `POST /api/v1/admin/users/{user_id}/grant-pro` - Grant free Pro access
- [ ] `POST /api/v1/admin/users/{user_id}/extend-subscription` - Extend subscription

**Verify** admin authorization:
- [ ] Both endpoints require admin role (`@require_admin` decorator)
- [ ] Returns 403 for non-admin users

**Verify** business logic:
- [ ] Grant Pro creates subscription with `stripe_subscription_id = NULL`
- [ ] Grant Pro sets metadata `granted_by_admin = true`
- [ ] Extend adds months to `current_period_end`
- [ ] Extend updates metadata with admin info

**Issues to Flag**:
- ❌ Missing admin authorization
- ❌ Creates Stripe subscription instead of DB-only
- ❌ No metadata tracking
- ❌ Incorrect date calculation

---

### 3. Feature Gates (CRITICAL)

**Verify** decorators implemented:
- [ ] `@require_tier(tier_name)` - Requires minimum tier
- [ ] `@require_feature(feature_name)` - Requires feature access
- [ ] `@check_quota(quota_type)` - Checks quota before operation

**Verify** decorator behavior:
- [ ] Returns 403 Forbidden when access denied
- [ ] Error response includes error code, message, current tier, required tier
- [ ] Decorators work with FastAPI dependency injection
- [ ] Multiple decorators can be stacked

**Verify** tier hierarchy:
- [ ] `free < pro < creator` (0, 1, 2 numeric values)

**Verify** applied to existing endpoints:
- [ ] Podcast creation has `@check_quota("podcast_creation")`
- [ ] Public publishing has `@require_feature("can_publish_publicly")`
- [ ] Analytics has `@require_feature("has_analytics")`
- [ ] YouTube integration has `@require_feature("has_youtube_integration")`
- [ ] RSS feeds have `@require_feature("has_rss_feeds")`

**Issues to Flag**:
- ❌ Decorators not implemented correctly
- ❌ Returns 404 or 401 instead of 403
- ❌ Missing error details in response
- ❌ Feature gates not applied to existing endpoints
- ❌ Incorrect tier hierarchy

---

### 4. Webhook Integration (IMPORTANT)

**Verify** `customer.subscription.deleted` handler:
- [ ] Handler exists in `stripe_webhooks.py`
- [ ] Fetches subscription from DB by `stripe_subscription_id`
- [ ] Updates subscription status to "canceled"
- [ ] Stores previous tier before updating
- [ ] Calls `DowngradeService.execute_downgrade()`
- [ ] Logs downgrade result

**Issues to Flag**:
- ❌ Missing webhook handler
- ❌ Doesn't execute downgrade side effects
- ❌ No logging
- ❌ Transaction not committed

---

### 5. Tests (CRITICAL)

#### 5.1 Unit Tests

**Verify** service tests exist:
- [ ] `test_tier_service.py` (90%+ coverage)
- [ ] `test_quota_service.py` (90%+ coverage)
- [ ] `test_downgrade_service.py` (90%+ coverage)
- [ ] `test_feature_gates.py` (100% coverage - security critical)

**Verify** test scenarios:
- [ ] Tier determination: active subscription, expired subscription, no subscription
- [ ] Feature access: Pro user has access, Free user denied
- [ ] Podcast quota: within limit, at limit, unlimited (Pro)
- [ ] Episode quota: with a la carte, without a la carte, exceeds duration limit
- [ ] Downgrade: marks read-only, unpublishes, no action if within limit

**Run tests**:
```bash
cd backend
pytest backend/tests/unit/services/ -v --cov=backend/app/services --cov-report=term-missing
pytest backend/tests/unit/core/test_feature_gates.py -v --cov=backend/app/core/feature_gates --cov-report=term-missing
```

**Issues to Flag**:
- ❌ Test coverage < 80%
- ❌ Critical scenarios not tested
- ❌ Tests don't use mocks for external services (Stripe)
- ❌ Any test failures

#### 5.2 Integration Tests

**Verify** API tests exist:
- [ ] `test_tiers_api.py` - Tests all public tier endpoints
- [ ] `test_admin_tiers_api.py` - Tests admin endpoints

**Verify** test scenarios:
- [ ] `GET /api/v1/tiers` returns all tiers (unauthenticated)
- [ ] `GET /api/v1/users/me/tier` returns Free user data
- [ ] `GET /api/v1/users/me/tier` returns Pro user data
- [ ] `GET /api/v1/users/me/downgrade-preview` shows affected podcasts
- [ ] Admin grant Pro works
- [ ] Admin extend subscription works
- [ ] Non-admin gets 403 on admin endpoints

**Run tests**:
```bash
pytest backend/tests/integration/api/test_tiers_api.py -v
pytest backend/tests/integration/api/test_admin_tiers_api.py -v
```

**Issues to Flag**:
- ❌ Missing integration tests
- ❌ Tests don't verify response schemas
- ❌ No authorization tests
- ❌ Any test failures

---

### 6. Code Quality (RECOMMENDED)

**Run linters**:
```bash
ruff check backend/app/services/
ruff check backend/app/api/v1/tiers.py
ruff check backend/app/core/feature_gates.py
mypy backend/app/services/
mypy backend/app/api/v1/
```

**Verify**:
- [ ] No linting errors
- [ ] Type hints on all functions
- [ ] Docstrings on all classes and public methods
- [ ] Follows PEP 8 style guide
- [ ] No unused imports

**Issues to Flag**:
- ⚠️ Missing type hints
- ⚠️ Missing docstrings
- ⚠️ Style violations

---

### 7. Security (CRITICAL)

**Verify**:
- [ ] No hardcoded credentials or secrets
- [ ] SQL injection prevented (using SQLAlchemy ORM, no raw SQL)
- [ ] Input validation on all user inputs (Pydantic schemas)
- [ ] Authorization checks on all admin endpoints
- [ ] Feature gates correctly enforce access control
- [ ] No sensitive data in logs

**Issues to Flag**:
- ❌ Missing authorization checks
- ❌ SQL injection risk (raw SQL queries)
- ❌ No input validation
- ❌ Sensitive data in logs

---

### 8. Performance (RECOMMENDED)

**Verify**:
- [ ] Request-level caching for tier determination
- [ ] Database queries optimized (use indexes, no N+1 queries)
- [ ] Tier determination < 50ms (test with profiling)

**Test performance**:
```python
import time

start = time.time()
tier = await tier_service.get_user_tier(user_id)
elapsed = time.time() - start

assert elapsed < 0.05  # < 50ms
```

**Issues to Flag**:
- ⚠️ No caching (repeated DB queries)
- ⚠️ N+1 queries (fetching tier config for each user in loop)
- ⚠️ Tier determination > 50ms

---

## Review Report Template

```markdown
# F048 Backend Implementation Code Review Report

**Reviewed By**: [Agent Name]
**Review Date**: 2025-11-18
**Status**: APPROVED / CHANGES REQUIRED / BLOCKED

---

## Executive Summary

[Brief 2-3 sentence summary of implementation quality]

**Test Results**:
- Service unit tests: X/Y passing (XX% coverage)
- API integration tests: X/Y passing
- Feature gate tests: X/Y passing (100% required)
- Overall coverage: XX% (80% required)

---

## Critical Issues (MUST FIX)

[List critical issues with specific locations and fixes]

---

## Important Issues (SHOULD FIX)

[List important issues]

---

## Recommended Improvements

[List recommended improvements]

---

## What Went Well ✅

[Positive aspects]

---

## Approval Status

- ✅ **APPROVED**: Zero critical issues, <3 important issues, 80%+ coverage
- ⚠️ **CHANGES REQUIRED**: 1-2 critical OR 3-5 important issues
- ❌ **BLOCKED**: 3+ critical issues OR <80% coverage

---

## Next Steps

1. [Action items for fixes if needed]
2. Proceed to Code Fix Agent if changes required
3. Proceed to Frontend Implementation if approved
```

---

## Approval Criteria

**APPROVED** if:
- Zero critical issues
- <3 important issues
- Test coverage ≥ 80%
- All tests pass
- Security validated

**CHANGES REQUIRED** if:
- 1-2 critical issues
- 3-5 important issues
- Test coverage 70-80%

**BLOCKED** if:
- 3+ critical issues
- Test coverage < 70%
- Major security issues

---

## Output Instructions

1. Review all files systematically using checklist
2. Run all tests and verify coverage
3. Run linters (ruff, mypy)
4. Test API endpoints via `/docs` (OpenAPI)
5. Generate review report
6. Provide specific fixes for all issues

---

**Agent**: Focus on correctness, security, and test coverage - these are critical for billing features
**Priority**: Business logic correctness > Security > Performance
**Goal**: Ensure backend services are production-ready and correctly implement tier system
