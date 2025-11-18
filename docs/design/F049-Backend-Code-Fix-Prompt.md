# F049-Backend-Code-Fix-Prompt

**Task**: Fix backend issues for F049: Usage Tracking and Quota Enforcement
**Component**: Backend (FastAPI Services, API Endpoints)
**Agent Type**: Code Fix Agent
**Workflow**: Workflow A - Phase 4: Code Review Fixes

---

## Context

Address issues found during F049 backend code review.

**Review Report**: Read `claudedocs/F049-Backend-Code-Review-Report.md` for issues to fix

---

## Common Issues & Fixes

### Issue 1: Idempotency Check Not Working

**Problem**: `track_consumption()` creates duplicate records for same episode

**Root Cause**: Missing or incorrect idempotency check

**Fix**:
```python
# ❌ WRONG: No idempotency check
async def track_consumption(self, user_id: UUID, episode_id: UUID, minutes: float):
    usage_record = UsageRecord(
        user_id=user_id,
        episode_id=episode_id,
        record_type="consumption",
        minutes=-int(minutes)
    )
    self.db.add(usage_record)
    await self.db.commit()
    return usage_record

# ✅ CORRECT: Check for existing record first
async def track_consumption(self, user_id: UUID, episode_id: UUID, minutes: float):
    # Check if already tracked
    existing = await self.db.execute(
        select(UsageRecord).where(
            and_(
                UsageRecord.episode_id == episode_id,
                UsageRecord.record_type == "consumption"
            )
        )
    )
    existing_record = existing.scalar_one_or_none()

    if existing_record:
        return existing_record  # Return existing, don't create new

    # Create consumption record
    usage_record = UsageRecord(
        user_id=user_id,
        episode_id=episode_id,
        record_type="consumption",
        minutes=-int(minutes),
        expires_at=None,
        description=f"Episode generation: {int(minutes)} minutes"
    )
    self.db.add(usage_record)
    await self.db.commit()
    await self.db.refresh(usage_record)
    return usage_record
```

**Test to Verify**:
```python
@pytest.mark.asyncio
async def test_track_consumption_idempotent(db_session, test_user, test_episode):
    usage_service = UsageService(db_session)

    record1 = await usage_service.track_consumption(test_user.id, test_episode.id, 10)
    record2 = await usage_service.track_consumption(test_user.id, test_episode.id, 10)

    assert record1.usage_record_id == record2.usage_record_id

    # Verify only 1 record exists
    count = await db_session.scalar(
        select(func.count()).select_from(UsageRecord).where(
            UsageRecord.episode_id == test_episode.id
        )
    )
    assert count == 1
```

---

### Issue 2: Monthly Usage Calculation Ignores Billing Period

**Problem**: Monthly usage includes consumption from previous billing periods

**Root Cause**: Not filtering by `current_period_start` and `current_period_end`

**Fix**:
```python
# ❌ WRONG: Uses calendar month boundaries
async def get_monthly_usage(self, user_id: UUID) -> int:
    now = datetime.utcnow()
    period_start = now.replace(day=1, hour=0, minute=0, second=0)

    result = await self.db.execute(
        select(func.coalesce(func.sum(func.abs(UsageRecord.minutes)), 0))
        .where(
            and_(
                UsageRecord.user_id == user_id,
                UsageRecord.record_type == "consumption",
                UsageRecord.created_at >= period_start
            )
        )
    )
    return result.scalar() or 0

# ✅ CORRECT: Uses subscription billing period
async def get_monthly_usage(self, user_id: UUID) -> int:
    subscription = await self._get_active_subscription(user_id)

    if not subscription:
        # Free user: use current month as fallback
        now = datetime.utcnow()
        period_start = now.replace(day=1, hour=0, minute=0, second=0)
        period_end = now
    else:
        period_start = subscription.current_period_start
        period_end = subscription.current_period_end

    result = await self.db.execute(
        select(func.coalesce(func.sum(func.abs(UsageRecord.minutes)), 0))
        .where(
            and_(
                UsageRecord.user_id == user_id,
                UsageRecord.record_type == "consumption",
                UsageRecord.created_at >= period_start,
                UsageRecord.created_at <= period_end
            )
        )
    )
    return result.scalar() or 0
```

---

### Issue 3: Pre-Check Only Validates Monthly Quota (Ignores A La Carte)

**Problem**: Pre-check rejects episode generation even when user has a la carte minutes

**Root Cause**: Checking `monthly_quota_remaining` instead of `total_available`

**Fix**:
```python
# ❌ WRONG: Only checks monthly quota
async def pre_check_quota(self, user_id: UUID, estimated_duration_minutes: int):
    balance = await self.usage_service.get_quota_balance(user_id)

    if balance["monthly_quota_remaining"] < estimated_duration_minutes:
        return {"allowed": False, "reason": "Insufficient quota"}

    return {"allowed": True}

# ✅ CORRECT: Checks total available (monthly + a la carte)
async def pre_check_quota(self, user_id: UUID, estimated_duration_minutes: int):
    balance = await self.usage_service.get_quota_balance(user_id)

    monthly_remaining = balance["monthly_quota_remaining"]
    alacarte_balance = balance["alacarte_balance"]
    total_available = balance["total_available"]

    if total_available < estimated_duration_minutes:
        return {
            "allowed": False,
            "reason": f"Insufficient quota. You have {total_available} minutes available.",
            "monthly_quota_remaining": monthly_remaining,
            "alacarte_balance": alacarte_balance,
            "total_available": total_available,
            "will_use_alacarte": False
        }

    # Determine if will use a la carte
    will_use_alacarte = estimated_duration_minutes > monthly_remaining

    return {
        "allowed": True,
        "reason": None,
        "monthly_quota_remaining": monthly_remaining,
        "alacarte_balance": alacarte_balance,
        "total_available": total_available,
        "will_use_alacarte": will_use_alacarte
    }
```

---

### Issue 4: Fail-Safe Check Returns Dict Instead of Raising Exception

**Problem**: Fail-safe check returns `{"allowed": False}` instead of raising exception

**Root Cause**: Misunderstanding of fail-safe pattern (should fail loudly, not return status)

**Fix**:
```python
# ❌ WRONG: Returns dict
async def fail_safe_check(self, user_id: UUID, estimated_duration_minutes: int):
    balance = await self.usage_service.get_quota_balance(user_id)

    if balance["total_available"] < estimated_duration_minutes:
        return {"allowed": False, "reason": "Insufficient quota"}

    return {"allowed": True}

# ✅ CORRECT: Raises exception
async def fail_safe_check(self, user_id: UUID, estimated_duration_minutes: int):
    """
    Fail-safe quota check before TTS job submission.

    Raises:
        InsufficientQuotaError: If quota is insufficient
    """
    balance = await self.usage_service.get_quota_balance(user_id)

    if balance["total_available"] < estimated_duration_minutes:
        raise InsufficientQuotaError(
            f"Insufficient quota. You have {balance['total_available']} minutes available, "
            f"but this episode requires approximately {estimated_duration_minutes} minutes."
        )

    # If we get here, quota is sufficient (no return needed)
```

---

### Issue 5: Missing Exception Definitions

**Problem**: `InsufficientQuotaError` or `TooManyRequestsError` not defined

**Fix**: Create custom exceptions in `backend/app/exceptions.py`:

```python
class InsufficientQuotaError(Exception):
    """Raised when user has insufficient quota to perform an action."""
    pass


class TooManyRequestsError(Exception):
    """Raised when user exceeds rate limits or concurrent operation limits."""
    pass
```

---

### Issue 6: Episode Generation Not Handling 402/429 Errors

**Problem**: Episode generation endpoint doesn't catch quota exceptions

**Fix**:
```python
# ❌ WRONG: No quota enforcement
@router.post("/{podcast_id}/episodes/generate")
async def generate_episode(podcast_id: UUID, current_user = Depends(get_current_user), db = Depends(get_db)):
    # ... existing logic ...
    pass

# ✅ CORRECT: Enforce quota checks with proper error handling
@router.post("/{podcast_id}/episodes/generate")
async def generate_episode(
    podcast_id: UUID,
    estimated_duration_minutes: int = 15,
    current_user = Depends(get_current_user),
    db = Depends(get_db)
):
    # Verify podcast ownership
    podcast = await get_user_podcast_or_404(db, podcast_id, current_user.id)

    # Initialize services
    usage_service = UsageService(db)
    tier_service = TierService(db)
    enforcement_service = QuotaEnforcementService(db, usage_service, tier_service)

    # Enforce all quota checks
    try:
        await enforcement_service.enforce_all_checks(
            user_id=current_user.id,
            estimated_duration_minutes=estimated_duration_minutes
        )
    except InsufficientQuotaError as e:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=str(e)
        )
    except TooManyRequestsError as e:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(e)
        )

    # Proceed with episode generation
    # ... existing episode generation logic ...
```

---

### Issue 7: Low Test Coverage (<90%)

**Problem**: Test coverage below 90% threshold

**Common Missing Tests**:

1. **Edge case: Free user with no subscription**
2. **Edge case: Expired a la carte minutes**
3. **Error handling: Exception paths**
4. **Integration: End-to-end quota enforcement flow**

**Fix**: Add missing tests:

```python
# Missing test: Free user with no subscription
@pytest.mark.asyncio
async def test_get_quota_balance_free_user_no_subscription(db_session, test_user, free_tier_config):
    """Free user with no subscription should still get quota balance."""
    usage_service = UsageService(db_session)
    balance = await usage_service.get_quota_balance(test_user.id)

    assert balance["monthly_quota_total"] == 30
    assert balance["tier"] == "free"

# Missing test: Expired a la carte minutes
@pytest.mark.asyncio
async def test_alacarte_balance_excludes_expired(db_session, test_user):
    """A la carte balance should exclude expired minutes."""
    # Create expired purchase
    expired = UsageRecord(
        user_id=test_user.id,
        record_type="purchase",
        minutes=10,
        expires_at=datetime.utcnow() - timedelta(days=1)
    )
    db_session.add(expired)
    await db_session.commit()

    usage_service = UsageService(db_session)
    balance = await usage_service.get_alacarte_balance(test_user.id)

    assert balance == 0  # Expired should not count

# Missing test: Integration test for quota enforcement
@pytest.mark.asyncio
async def test_episode_generation_quota_enforcement_e2e(client, auth_headers, test_podcast, mocker):
    """End-to-end test: Quota enforcement blocks episode generation."""
    # Mock quota exhausted
    mocker.patch.object(
        UsageService,
        'get_quota_balance',
        return_value={"total_available": 0}
    )

    response = await client.post(
        f"/api/v1/podcasts/{test_podcast.id}/episodes/generate",
        headers=auth_headers,
        params={"estimated_duration_minutes": 15}
    )

    assert response.status_code == 402
    assert "Insufficient quota" in response.json()["detail"]
```

---

## Testing Fixes

After applying fixes:

```bash
# Run tests with coverage
pytest backend/tests -v --cov=backend/app/services --cov=backend/app/api/v1/quota.py --cov-report=term-missing

# Verify coverage meets threshold
pytest backend/tests --cov=backend/app --cov-fail-under=90

# Run specific failing tests
pytest backend/tests/unit/services/test_usage_service.py::test_track_consumption_idempotent -v
```

---

## Expected Deliverables

1. **Fixed Services**: Updated files in `backend/app/services/`
2. **Fixed API Endpoints**: Updated files in `backend/app/api/v1/`
3. **New Tests**: Added missing test cases to achieve 90%+ coverage
4. **Verification Report**: `claudedocs/F049-Backend-Fix-Verification-Report.md`

---

## Acceptance Criteria

- ✅ All issues from code review report resolved
- ✅ All tests pass: `pytest backend/tests -v`
- ✅ Coverage ≥90%: `pytest --cov-fail-under=90`
- ✅ No new issues introduced
- ✅ No breaking changes to F047/F048
