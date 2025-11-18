# F048-Backend-Code-Fix-Prompt

**Task**: Fix issues identified in F048 backend code review
**Component**: Backend (FastAPI Services, API Endpoints, Feature Gates)
**Agent Type**: Code Fix Agent
**Workflow**: Workflow A (Full Pipeline) - Phase 4: Code Review & Fix

---

## Context

You are fixing issues identified by the Code Review Agent for F048 backend implementation. You have received a code review report listing critical, important, and recommended issues.

**Input**: Code Review Report from F048-Backend-Code-Review-Prompt
**Goal**: Fix all critical and important issues, then re-run tests to verify fixes

---

## Your Task

Fix all issues systematically, starting with critical issues that block production deployment.

### Fix Process

1. Read review report and understand all issues
2. Fix critical issues first (business logic, security)
3. Fix important issues (performance, testing)
4. Fix recommended issues (code style)
5. Test after each fix
6. Verify with automated tests

---

## Fix Examples

### Critical: Incorrect Subscription Status Check

**Issue**: TierService doesn't check `current_period_end > now()`

**Fix**:
```python
# backend/app/services/tier_service.py

async def get_user_tier(self, user_id: int) -> str:
    stmt = (
        select(Subscription)
        .where(
            Subscription.user_id == user_id,
            Subscription.status == "active",
            Subscription.current_period_end > datetime.utcnow()  # ADD THIS LINE
        )
        .limit(1)
    )
    # ... rest of method
```

### Critical: A La Carte Logic Incorrect

**Issue**: QuotaService doesn't allow a la carte to override duration limit

**Fix**:
```python
# backend/app/services/quota_service.py

async def can_generate_episode(self, user_id: int, requested_duration_minutes: int) -> Dict[str, Any]:
    tier_config = await self.tier_service.get_user_tier_config(user_id)
    alacarte_minutes = await self._get_alacarte_balance(user_id)

    # If user has a la carte, OVERRIDE duration limit
    if alacarte_minutes > 0:
        total_available = alacarte_minutes + monthly_remaining
        if requested_duration_minutes > total_available:
            return {"allowed": False, "reason": "..."}
        return {"allowed": True, "will_use_alacarte": True}  # ALLOW ANY DURATION

    # If no a la carte, enforce tier's max_episode_duration
    if requested_duration_minutes > tier_config.max_episode_duration_minutes:
        return {"allowed": False, "reason": "..."}
    # ... rest of logic
```

### Critical: Downgrade Marks Newest Instead of Oldest

**Issue**: DowngradeService uses `created_at DESC` instead of `ASC`

**Fix**:
```python
# backend/app/services/downgrade_service.py

async def execute_downgrade(self, ...):
    stmt = (
        select(Podcast)
        .where(Podcast.user_id == user_id)
        .order_by(Podcast.created_at.asc())  # CHANGE FROM desc() TO asc()
    )
    # ... rest of method
```

### Critical: Missing Admin Authorization

**Issue**: Admin endpoints don't require admin role

**Fix**:
```python
# backend/app/api/v1/admin/tiers.py

from backend.app.core.auth import require_admin

@router.post("/{user_id}/grant-pro")
async def grant_free_pro_access(
    user_id: int,
    request: GrantProRequest,
    current_user: User = Depends(require_admin),  # ADD require_admin
    db: AsyncSession = Depends(get_db)
):
    # ... rest of endpoint
```

### Critical: Feature Gates Not Applied

**Issue**: Podcast publish endpoint missing `@require_feature`

**Fix**:
```python
# backend/app/api/v1/podcasts.py

from backend.app.core.feature_gates import require_feature

@router.patch("/{podcast_id}/publish")
@require_feature("can_publish_publicly")  # ADD THIS LINE
async def publish_podcast(
    podcast_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # ... rest of endpoint
```

### Important: Missing Request-Level Caching

**Issue**: No caching for tier determination

**Fix**:
```python
# backend/app/api/v1/dependencies.py

from functools import lru_cache
from fastapi import Request

async def get_cached_user_tier(
    request: Request,
    user_id: int,
    tier_service: TierService = Depends(get_tier_service)
) -> str:
    cache_key = f"user_tier_{user_id}"

    if hasattr(request.state, cache_key):
        return getattr(request.state, cache_key)

    tier = await tier_service.get_user_tier(user_id)
    setattr(request.state, cache_key, tier)

    return tier
```

### Important: Missing Test Coverage

**Issue**: No test for Pro user with unlimited podcasts

**Fix**:
```python
# backend/tests/unit/services/test_quota_service.py

@pytest.mark.asyncio
async def test_can_create_podcast_unlimited(db_session, test_user, pro_subscription, pro_tier_config):
    """Test Pro users can create unlimited podcasts."""
    # Create 100 podcasts
    podcasts = [Podcast(user_id=test_user.id, name=f"Podcast {i}") for i in range(100)]
    db_session.add_all(podcasts)
    await db_session.commit()

    tier_service = TierService(db_session)
    quota_service = QuotaService(db_session, tier_service)

    result = await quota_service.can_create_podcast(test_user.id)

    assert result["allowed"] == True
    assert result["max_allowed"] is None  # Unlimited
```

---

## Validation After Fixes

### 1. Run Service Tests

```bash
cd backend
pytest backend/tests/unit/services/ -v --cov=backend/app/services --cov-report=term-missing
```

**Verify**:
- All tests pass ✅
- Coverage ≥ 80%

### 2. Run API Tests

```bash
pytest backend/tests/integration/api/test_tiers_api.py -v
pytest backend/tests/integration/api/test_admin_tiers_api.py -v
```

**Verify**:
- All endpoints work ✅
- Authorization enforced ✅

### 3. Test Feature Gates

```bash
pytest backend/tests/unit/core/test_feature_gates.py -v
```

**Verify**: 100% coverage on feature gates

### 4. Manual API Testing

```bash
# Start server
uvicorn backend.app.main:app --reload

# Test endpoints via /docs
# Verify:
# - GET /api/v1/tiers (public, no auth)
# - GET /api/v1/users/me/tier (requires auth)
# - POST /api/v1/admin/users/{id}/grant-pro (requires admin)
```

### 5. Run Linters

```bash
ruff check backend/app/services/
ruff check backend/app/api/v1/
mypy backend/app/services/
```

**Verify**: No errors

---

## Completion Checklist

- [ ] All critical issues fixed
- [ ] All important issues fixed
- [ ] All tests pass
- [ ] Test coverage ≥ 80%
- [ ] Feature gates applied to all relevant endpoints
- [ ] Admin endpoints require authorization
- [ ] A la carte logic correct
- [ ] Downgrade logic marks oldest podcasts
- [ ] Linters pass

---

## Fix Report Template

```markdown
# F048 Backend Code Fix Report

**Fixed By**: [Agent Name]
**Fix Date**: 2025-11-18

## Issues Fixed

### Critical Issues
- [x] TierService subscription check
  - **Fix**: Added `current_period_end > now()` check
  - **Test**: test_get_user_tier_expired_subscription passes

- [x] QuotaService a la carte logic
  - **Fix**: A la carte overrides duration limit
  - **Test**: test_can_generate_episode_with_alacarte passes

[... more issues ...]

## Test Results

- Service tests: X/Y passing (XX% coverage)
- API tests: X/Y passing
- Feature gate tests: X/Y passing (100%)
- Overall: XX% coverage (≥80% required)

## Ready for Next Phase

All critical and important issues resolved. Ready for frontend implementation.
```

---

## Output Instructions

1. Read review report
2. Fix critical issues first
3. Test after each fix
4. Verify with automated tests and manual API testing
5. Generate fix report
6. Confirm ready for next phase

---

**Agent**: Preserve existing functionality - only fix identified issues
**Priority**: Business logic > Security > Performance > Style
**Goal**: Ensure backend services correctly implement tier system and are production-ready
