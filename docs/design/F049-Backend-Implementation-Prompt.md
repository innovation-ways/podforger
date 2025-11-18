# F049-Backend-Implementation-Prompt

**Task**: Implement backend services and APIs for F049: Usage Tracking and Quota Enforcement
**Component**: Backend (FastAPI Services, API Endpoints)
**Agent Type**: Implementation Agent
**Workflow**: Workflow A - Phase 2: Implementation

---

## Context

Implement backend for F049 using TDD (Test-Driven Development). This includes quota balance calculation, consumption tracking, dual enforcement (pre-check + fail-safe), and API endpoints.

**Design Documents**:
- Read `docs/design/DD-F049-Backend.md` for complete backend specifications (1,850 lines)
- Read `docs/design/DD-F049-Database.md` for database schema

**Prerequisites**:
- F047 Stripe integration complete (`usage_records`, `subscriptions` tables exist)
- F048 Tier implementation complete (`TierService` exists)
- Database verification complete

---

## Implementation Order (TDD: RED-GREEN-REFACTOR)

### Phase 1: UsageService (Days 1-2)

#### 🔴 RED: Write Tests First

**File**: `backend/tests/unit/services/test_usage_service.py`

```python
import pytest
from datetime import datetime, timedelta
from backend.app.services.usage_service import UsageService

@pytest.mark.asyncio
async def test_get_quota_balance_free_user(db_session, test_user, free_tier_config, test_subscription):
    """Free user with no consumption should have full quota."""
    usage_service = UsageService(db_session)
    balance = await usage_service.get_quota_balance(test_user.id)

    assert balance["monthly_quota_total"] == 30
    assert balance["monthly_quota_used"] == 0
    assert balance["monthly_quota_remaining"] == 30
    assert balance["alacarte_balance"] == 0
    assert balance["total_available"] == 30

@pytest.mark.asyncio
async def test_track_consumption_idempotent(db_session, test_user, test_episode):
    """Consumption tracking should be idempotent (no double-charging)."""
    usage_service = UsageService(db_session)

    # First call creates record
    record1 = await usage_service.track_consumption(
        user_id=test_user.id,
        episode_id=test_episode.id,
        minutes=10
    )

    # Second call returns existing record
    record2 = await usage_service.track_consumption(
        user_id=test_user.id,
        episode_id=test_episode.id,
        minutes=10
    )

    assert record1.usage_record_id == record2.usage_record_id

# Add 10+ more test cases from DD-F049-Backend.md Section 9.1
```

#### 🟢 GREEN: Implement Service

**File**: `backend/app/services/usage_service.py`

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from typing import Dict, Any
from uuid import UUID
from datetime import datetime

class UsageService:
    """Service for quota balance calculation and consumption tracking."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_quota_balance(self, user_id: UUID) -> Dict[str, Any]:
        """Get user's complete quota balance."""
        # Implementation from DD-F049-Backend.md Section 3.1
        pass

    async def track_consumption(self, user_id: UUID, episode_id: UUID, minutes: float):
        """Track episode consumption (idempotent)."""
        # Check if already tracked
        existing = await self.db.execute(
            select(UsageRecord).where(
                and_(
                    UsageRecord.episode_id == episode_id,
                    UsageRecord.record_type == "consumption"
                )
            )
        )
        if existing.scalar_one_or_none():
            return existing.scalar_one_or_none()

        # Create consumption record
        # Implementation from DD-F049-Backend.md Section 3.2
        pass

    # Implement remaining methods from DD-F049-Backend.md Section 3
```

#### 🔵 REFACTOR: Optimize

- Add caching for tier configuration
- Extract common queries into helper methods
- Add comprehensive docstrings

---

### Phase 2: QuotaEnforcementService (Days 2-3)

#### 🔴 RED: Write Tests First

**File**: `backend/tests/unit/services/test_quota_enforcement_service.py`

```python
@pytest.mark.asyncio
async def test_pre_check_quota_sufficient(db_session, test_user, free_tier_config):
    """Pre-check should allow when quota is sufficient."""
    enforcement_service = QuotaEnforcementService(db_session, usage_service, tier_service)

    result = await enforcement_service.pre_check_quota(
        user_id=test_user.id,
        estimated_duration_minutes=10
    )

    assert result["allowed"] is True
    assert result["total_available"] >= 10

@pytest.mark.asyncio
async def test_fail_safe_check_raises_exception(db_session, test_user, mocker):
    """Fail-safe should raise InsufficientQuotaError when exhausted."""
    mocker.patch.object(UsageService, 'get_quota_balance', return_value={"total_available": 0})

    enforcement_service = QuotaEnforcementService(db_session, usage_service, tier_service)

    with pytest.raises(InsufficientQuotaError):
        await enforcement_service.fail_safe_check(test_user.id, 10)

# Add 8+ more test cases from DD-F049-Backend.md Section 9.2
```

#### 🟢 GREEN: Implement Service

**File**: `backend/app/services/quota_enforcement_service.py`

```python
class QuotaEnforcementService:
    """Service for quota enforcement (pre-check + fail-safe)."""

    async def pre_check_quota(self, user_id: UUID, estimated_duration_minutes: int):
        """Pre-check quota before episode generation."""
        # Implementation from DD-F049-Backend.md Section 4.1
        pass

    async def fail_safe_check(self, user_id: UUID, estimated_duration_minutes: int):
        """Fail-safe check before TTS job submission."""
        # Implementation from DD-F049-Backend.md Section 4.2
        pass

    async def check_single_episode_limit(self, user_id: UUID):
        """Check single episode generation limit."""
        # Implementation from DD-F049-Backend.md Section 4.3
        pass
```

---

### Phase 3: API Endpoints (Days 3-4)

#### 🔴 RED: Write API Tests First

**File**: `backend/tests/integration/api/test_quota_api.py`

```python
@pytest.mark.asyncio
async def test_get_quota_balance(client, auth_headers, test_user):
    """GET /api/v1/users/me/quota/balance returns quota data."""
    response = await client.get("/api/v1/users/me/quota/balance", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()
    assert "monthly_quota_total" in data
    assert "total_available" in data

@pytest.mark.asyncio
async def test_generate_episode_insufficient_quota(client, auth_headers, test_podcast, mocker):
    """Episode generation should return 402 when quota exhausted."""
    mocker.patch.object(UsageService, 'get_quota_balance', return_value={"total_available": 0})

    response = await client.post(
        f"/api/v1/podcasts/{test_podcast.id}/episodes/generate",
        headers=auth_headers
    )

    assert response.status_code == 402
    assert "Insufficient quota" in response.json()["detail"]

# Add 6+ more API test cases from DD-F049-Backend.md Section 9.3
```

#### 🟢 GREEN: Implement API Endpoints

**File**: `backend/app/api/v1/quota.py`

```python
from fastapi import APIRouter, Depends
from backend.app.core.deps import get_current_user, get_db

router = APIRouter(prefix="/users/me/quota", tags=["quota"])

@router.get("/balance")
async def get_quota_balance(current_user = Depends(get_current_user), db = Depends(get_db)):
    """Get current user's quota balance."""
    usage_service = UsageService(db)
    balance = await usage_service.get_quota_balance(current_user.id)
    return balance

@router.get("/history")
async def get_consumption_history(limit: int = 20, current_user = Depends(get_current_user), db = Depends(get_db)):
    """Get consumption history."""
    # Implementation from DD-F049-Backend.md Section 5.2
    pass

# Implement remaining endpoints from DD-F049-Backend.md Section 5
```

**File**: `backend/app/api/v1/episodes.py` (UPDATE EXISTING)

```python
@router.post("/{podcast_id}/episodes/generate")
async def generate_episode(
    podcast_id: UUID,
    estimated_duration_minutes: int = 15,
    current_user = Depends(get_current_user),
    db = Depends(get_db)
):
    """Generate episode with quota enforcement."""
    # Verify podcast ownership
    podcast = await get_user_podcast_or_404(db, podcast_id, current_user.id)

    # Enforce quota checks
    enforcement_service = QuotaEnforcementService(db, usage_service, tier_service)
    try:
        await enforcement_service.enforce_all_checks(current_user.id, estimated_duration_minutes)
    except InsufficientQuotaError as e:
        raise HTTPException(status_code=402, detail=str(e))
    except TooManyRequestsError as e:
        raise HTTPException(status_code=429, detail=str(e))

    # Proceed with episode generation
    # ... existing logic ...
```

---

### Phase 4: Webhook Integration (Day 4)

**File**: `backend/app/api/v1/stripe_webhooks.py` (UPDATE EXISTING)

```python
async def handle_invoice_payment_succeeded(event_data: dict, db: AsyncSession):
    """Handle invoice.payment_succeeded - Grant monthly quota."""
    # Existing F047 logic for subscription activation
    # ... existing code ...

    # NEW: Grant monthly quota
    subscription = await get_subscription_by_stripe_id(db, subscription_id)
    if subscription:
        tier_config = await tier_service.get_tier_config(subscription.tier)

        # Create monthly quota grant record
        quota_record = UsageRecord(
            user_id=subscription.user_id,
            invoice_id=invoice.id,
            record_type="monthly_quota",
            minutes=tier_config.monthly_minutes_quota,
            expires_at=None,  # Monthly quota doesn't expire
            description=f"Monthly quota grant: {tier_config.tier_name}"
        )
        db.add(quota_record)
        await db.commit()
```

---

### Phase 5: Schemas (Day 5)

**File**: `backend/app/schemas/quota.py`

```python
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class QuotaBalanceResponse(BaseModel):
    monthly_quota_total: int = Field(..., description="Total monthly minutes quota")
    monthly_quota_used: int = Field(..., description="Minutes used this billing period")
    monthly_quota_remaining: int = Field(..., description="Minutes remaining this period")
    alacarte_balance: int = Field(..., description="A la carte minutes balance")
    total_available: int = Field(..., description="Total available minutes")
    percentage_used: float = Field(..., description="Percentage of monthly quota used")
    billing_period_start: str = Field(..., description="Billing period start date")
    billing_period_end: str = Field(..., description="Billing period end date")
    tier: str = Field(..., description="User's current tier")

# Add remaining schemas from DD-F049-Backend.md Section 8
```

---

## Expected Deliverables

**Services**:
- `backend/app/services/usage_service.py` (~200 lines)
- `backend/app/services/quota_enforcement_service.py` (~150 lines)
- `backend/app/services/notification_service.py` (~100 lines)
- `backend/app/services/expiration_service.py` (~80 lines)

**API Endpoints**:
- `backend/app/api/v1/quota.py` (~150 lines)
- Updated `backend/app/api/v1/episodes.py` (+30 lines)
- Updated `backend/app/api/v1/stripe_webhooks.py` (+20 lines)

**Schemas**:
- `backend/app/schemas/quota.py` (~100 lines)

**Tests** (90%+ coverage):
- `backend/tests/unit/services/test_usage_service.py` (12+ tests)
- `backend/tests/unit/services/test_quota_enforcement_service.py` (8+ tests)
- `backend/tests/integration/api/test_quota_api.py` (6+ tests)

---

## Acceptance Criteria

- ✅ All services implemented with 90%+ test coverage
- ✅ All API endpoints return correct responses
- ✅ Quota enforcement blocks episode generation when exhausted (402 error)
- ✅ Single episode limit enforced (429 error)
- ✅ Consumption tracking is idempotent (no double-charging)
- ✅ Monthly quota granted via webhook on `invoice.payment_succeeded`
- ✅ All tests pass: `pytest backend/tests -v --cov=backend/app/services --cov-report=term-missing`
- ✅ OpenAPI docs updated: `http://localhost:8000/docs`
- ✅ No breaking changes to F047 or F048 functionality

---

## Running Tests

```bash
# Unit tests
pytest backend/tests/unit/services/test_usage_service.py -v

# Integration tests
pytest backend/tests/integration/api/test_quota_api.py -v

# All tests with coverage
pytest backend/tests -v --cov=backend/app/services --cov=backend/app/api/v1/quota.py --cov-report=term-missing

# Coverage threshold (must be >90%)
pytest backend/tests --cov=backend/app --cov-report=term --cov-fail-under=90
```

---

## Common Issues & Solutions

**Issue**: `InsufficientQuotaError` not defined
**Solution**: Create custom exception in `backend/app/exceptions.py`:
```python
class InsufficientQuotaError(Exception):
    """Raised when user has insufficient quota."""
    pass
```

**Issue**: Circular import between services
**Solution**: Use dependency injection - pass services as constructor parameters

**Issue**: Query performance slow (>10ms)
**Solution**: Verify indexes exist on `usage_records` table, run `ANALYZE usage_records`
