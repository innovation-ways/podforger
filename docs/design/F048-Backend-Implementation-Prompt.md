# F048-Backend-Implementation-Prompt

**Task**: Implement backend services and API endpoints for F048: Subscription Tier Implementation
**Component**: Backend (FastAPI Services, API Endpoints, Feature Gates)
**Agent Type**: Implementation Agent
**Workflow**: Workflow A (Full Pipeline) - Phase 2: Implementation

---

## Context

You are implementing the backend services for F048: Subscription Tier Implementation. This includes tier determination logic, quota enforcement, feature gates, and webhook integration.

**Design Documents**:
- Read `docs/design/DD-F048-Overview.md` for business requirements
- Read `docs/design/DD-F048-Backend.md` for detailed backend specifications
- Read `docs/design/DD-F048-Database.md` for database schema

**Prerequisites**:
- F048 Database implementation complete (`tier_configurations` table exists)
- F047 Stripe integration complete (`subscriptions` table exists)

---

## Your Task

Implement the backend layer specified in DD-F048-Backend.md using TDD (Test-Driven Development).

### TDD Workflow (RED-GREEN-REFACTOR)

#### 🔴 RED: Write Failing Tests First

1. **Service tests**:
   - `backend/tests/unit/services/test_tier_service.py`
   - `backend/tests/unit/services/test_quota_service.py`
   - `backend/tests/unit/services/test_downgrade_service.py`

2. **API tests**:
   - `backend/tests/integration/api/test_tiers_api.py`
   - `backend/tests/integration/api/test_admin_tiers_api.py`

3. **Feature gate tests**:
   - `backend/tests/unit/core/test_feature_gates.py`

#### 🟢 GREEN: Minimal Implementation

1. **Core Services**:
   - `backend/app/services/tier_service.py`
   - `backend/app/services/quota_service.py`
   - `backend/app/services/downgrade_service.py`

2. **API Endpoints**:
   - `backend/app/api/v1/tiers.py`
   - `backend/app/api/v1/admin/tiers.py`

3. **Feature Gates**:
   - `backend/app/core/feature_gates.py`

4. **Webhook Integration**:
   - Update `backend/app/api/v1/stripe_webhooks.py`

#### 🔵 REFACTOR: Optimize and Clean

1. **Request-level caching** for tier determination
2. **Error handling** with custom exceptions
3. **Performance optimization** (query efficiency)
4. **Documentation** (docstrings, OpenAPI schemas)

---

## Detailed Implementation Steps

### Step 1: Write Service Tests (RED)

**File**: `backend/tests/unit/services/test_tier_service.py`

```python
import pytest
from datetime import datetime, timedelta
from backend.app.services.tier_service import TierService
from backend.app.models.subscription import Subscription
from backend.app.models.tier_configuration import TierConfiguration


@pytest.mark.asyncio
async def test_get_user_tier_active_subscription(db_session, test_user, pro_subscription):
    """Test tier determination with active Pro subscription."""
    tier_service = TierService(db_session)
    tier = await tier_service.get_user_tier(test_user.id)

    assert tier == "pro"


@pytest.mark.asyncio
async def test_get_user_tier_expired_subscription(db_session, test_user):
    """Test tier determination with expired subscription defaults to free."""
    # Create expired subscription
    subscription = Subscription(
        user_id=test_user.id,
        tier="pro",
        status="active",
        current_period_start=datetime.utcnow() - timedelta(days=60),
        current_period_end=datetime.utcnow() - timedelta(days=30)  # Expired
    )
    db_session.add(subscription)
    await db_session.commit()

    tier_service = TierService(db_session)
    tier = await tier_service.get_user_tier(test_user.id)

    assert tier == "free"


@pytest.mark.asyncio
async def test_get_user_tier_no_subscription(db_session, test_user):
    """Test tier determination with no subscription defaults to free."""
    tier_service = TierService(db_session)
    tier = await tier_service.get_user_tier(test_user.id)

    assert tier == "free"


@pytest.mark.asyncio
async def test_check_feature_access_pro_user(db_session, test_user, pro_subscription, pro_tier_config):
    """Test feature access check for Pro user."""
    tier_service = TierService(db_session)
    has_access = await tier_service.check_feature_access(
        user_id=test_user.id,
        feature="can_publish_publicly"
    )

    assert has_access == True


@pytest.mark.asyncio
async def test_check_feature_access_free_user(db_session, test_user, free_tier_config):
    """Test feature access check for Free user."""
    tier_service = TierService(db_session)
    has_access = await tier_service.check_feature_access(
        user_id=test_user.id,
        feature="can_publish_publicly"
    )

    assert has_access == False


@pytest.mark.asyncio
async def test_get_all_tiers(db_session, free_tier_config, pro_tier_config):
    """Test fetching all active tiers."""
    tier_service = TierService(db_session)
    tiers = await tier_service.get_all_tiers()

    assert len(tiers) >= 2
    tier_names = {t.tier_name for t in tiers}
    assert "free" in tier_names
    assert "pro" in tier_names
```

**File**: `backend/tests/unit/services/test_quota_service.py`

```python
import pytest
from backend.app.services.quota_service import QuotaService
from backend.app.services.tier_service import TierService
from backend.app.models.podcast import Podcast


@pytest.mark.asyncio
async def test_can_create_podcast_within_limit(db_session, test_user, free_tier_config):
    """Test podcast creation allowed when within Free tier limit."""
    # Create 2 podcasts (Free tier limit is 3)
    podcast1 = Podcast(user_id=test_user.id, name="Podcast 1")
    podcast2 = Podcast(user_id=test_user.id, name="Podcast 2")
    db_session.add_all([podcast1, podcast2])
    await db_session.commit()

    tier_service = TierService(db_session)
    quota_service = QuotaService(db_session, tier_service)

    result = await quota_service.can_create_podcast(test_user.id)

    assert result["allowed"] == True
    assert result["current_count"] == 2
    assert result["max_allowed"] == 3


@pytest.mark.asyncio
async def test_can_create_podcast_at_limit(db_session, test_user, free_tier_config):
    """Test podcast creation blocked when at Free tier limit."""
    # Create 3 podcasts (Free tier limit)
    podcasts = [Podcast(user_id=test_user.id, name=f"Podcast {i}") for i in range(3)]
    db_session.add_all(podcasts)
    await db_session.commit()

    tier_service = TierService(db_session)
    quota_service = QuotaService(db_session, tier_service)

    result = await quota_service.can_create_podcast(test_user.id)

    assert result["allowed"] == False
    assert "maximum of 3 podcasts" in result["reason"]
    assert result["current_count"] == 3


@pytest.mark.asyncio
async def test_can_create_podcast_unlimited(db_session, test_user, pro_subscription, pro_tier_config):
    """Test podcast creation always allowed for Pro users (unlimited)."""
    # Create 10 podcasts (Pro has unlimited)
    podcasts = [Podcast(user_id=test_user.id, name=f"Podcast {i}") for i in range(10)]
    db_session.add_all(podcasts)
    await db_session.commit()

    tier_service = TierService(db_session)
    quota_service = QuotaService(db_session, tier_service)

    result = await quota_service.can_create_podcast(test_user.id)

    assert result["allowed"] == True
    assert result["max_allowed"] is None  # Unlimited


@pytest.mark.asyncio
async def test_can_generate_episode_with_alacarte(db_session, test_user, free_tier_config, mocker):
    """Test episode generation with a la carte minutes overrides duration limit."""
    # Mock a la carte balance (60 minutes)
    mocker.patch.object(
        QuotaService,
        '_get_alacarte_balance',
        return_value=60
    )

    # Mock monthly usage (0 minutes used)
    mocker.patch.object(
        QuotaService,
        '_get_monthly_usage',
        return_value=0
    )

    # Request 30-minute episode (exceeds Free tier 15-min limit)
    tier_service = TierService(db_session)
    quota_service = QuotaService(db_session, tier_service)

    result = await quota_service.can_generate_episode(
        user_id=test_user.id,
        requested_duration_minutes=30
    )

    assert result["allowed"] == True
    assert result["will_use_alacarte"] == True


@pytest.mark.asyncio
async def test_can_generate_episode_exceeds_tier_limit(db_session, test_user, free_tier_config, mocker):
    """Test episode generation blocked when exceeding Free tier duration limit."""
    # No a la carte minutes
    mocker.patch.object(QuotaService, '_get_alacarte_balance', return_value=0)
    # No monthly usage
    mocker.patch.object(QuotaService, '_get_monthly_usage', return_value=0)

    # Request 30-minute episode (exceeds Free tier 15-min limit)
    tier_service = TierService(db_session)
    quota_service = QuotaService(db_session, tier_service)

    result = await quota_service.can_generate_episode(
        user_id=test_user.id,
        requested_duration_minutes=30
    )

    assert result["allowed"] == False
    assert "exceeds your tier limit" in result["reason"]


@pytest.mark.asyncio
async def test_can_generate_episode_insufficient_monthly_quota(db_session, test_user, free_tier_config, mocker):
    """Test episode generation blocked when monthly quota exhausted."""
    # No a la carte
    mocker.patch.object(QuotaService, '_get_alacarte_balance', return_value=0)
    # 28 minutes used (Free tier has 30 min/month)
    mocker.patch.object(QuotaService, '_get_monthly_usage', return_value=28)

    # Request 10-minute episode (within duration limit, but exceeds remaining quota)
    tier_service = TierService(db_session)
    quota_service = QuotaService(db_session, tier_service)

    result = await quota_service.can_generate_episode(
        user_id=test_user.id,
        requested_duration_minutes=10
    )

    assert result["allowed"] == False
    assert "Insufficient monthly minutes" in result["reason"]
```

**File**: `backend/tests/unit/services/test_downgrade_service.py`

```python
import pytest
from datetime import datetime, timedelta
from backend.app.services.downgrade_service import DowngradeService
from backend.app.services.tier_service import TierService
from backend.app.models.podcast import Podcast


@pytest.mark.asyncio
async def test_execute_downgrade_marks_excess_readonly(db_session, test_user, free_tier_config, mock_notification_service):
    """Test downgrade marks oldest 2 podcasts as read-only."""
    # Create 5 podcasts (Free tier limit is 3)
    podcasts = []
    for i in range(5):
        podcast = Podcast(
            user_id=test_user.id,
            name=f"Podcast {i}",
            created_at=datetime.utcnow() - timedelta(days=5-i)  # Oldest first
        )
        podcasts.append(podcast)

    db_session.add_all(podcasts)
    await db_session.commit()

    tier_service = TierService(db_session)
    downgrade_service = DowngradeService(db_session, tier_service, mock_notification_service)

    result = await downgrade_service.execute_downgrade(
        user_id=test_user.id,
        from_tier="pro",
        to_tier="free"
    )

    assert result["marked_readonly"] == 2  # 5 - 3 = 2 excess
    assert len(result["affected_podcasts"]) == 2

    # Verify oldest 2 are read-only
    await db_session.refresh(podcasts[0])
    await db_session.refresh(podcasts[1])
    await db_session.refresh(podcasts[2])

    assert podcasts[0].read_only == True  # Oldest
    assert podcasts[1].read_only == True
    assert podcasts[2].read_only == False  # Within limit


@pytest.mark.asyncio
async def test_execute_downgrade_unpublishes_public_podcasts(db_session, test_user, free_tier_config, mock_notification_service):
    """Test downgrade unpublishes excess public podcasts."""
    # Create 5 podcasts, 2 are public
    podcasts = []
    for i in range(5):
        podcast = Podcast(
            user_id=test_user.id,
            name=f"Podcast {i}",
            is_public=(i < 2),  # First 2 are public
            created_at=datetime.utcnow() - timedelta(days=5-i)
        )
        podcasts.append(podcast)

    db_session.add_all(podcasts)
    await db_session.commit()

    tier_service = TierService(db_session)
    downgrade_service = DowngradeService(db_session, tier_service, mock_notification_service)

    result = await downgrade_service.execute_downgrade(
        user_id=test_user.id,
        from_tier="pro",
        to_tier="free"
    )

    assert result["unpublished"] == 2  # Both excess podcasts were public

    # Verify unpublished
    await db_session.refresh(podcasts[0])
    await db_session.refresh(podcasts[1])

    assert podcasts[0].is_public == False
    assert podcasts[1].is_public == False


@pytest.mark.asyncio
async def test_execute_downgrade_no_action_within_limit(db_session, test_user, free_tier_config, mock_notification_service):
    """Test downgrade does nothing when user has <= 3 podcasts."""
    # Create 2 podcasts (within Free tier limit)
    podcast1 = Podcast(user_id=test_user.id, name="Podcast 1")
    podcast2 = Podcast(user_id=test_user.id, name="Podcast 2")
    db_session.add_all([podcast1, podcast2])
    await db_session.commit()

    tier_service = TierService(db_session)
    downgrade_service = DowngradeService(db_session, tier_service, mock_notification_service)

    result = await downgrade_service.execute_downgrade(
        user_id=test_user.id,
        from_tier="pro",
        to_tier="free"
    )

    assert result["marked_readonly"] == 0
    assert result["unpublished"] == 0
    assert len(result["affected_podcasts"]) == 0


@pytest.mark.asyncio
async def test_get_affected_podcasts_preview(db_session, test_user, free_tier_config):
    """Test downgrade preview shows which podcasts will be affected."""
    # Create 5 podcasts
    podcasts = [
        Podcast(
            user_id=test_user.id,
            name=f"Podcast {i}",
            is_public=(i < 2),
            created_at=datetime.utcnow() - timedelta(days=5-i)
        )
        for i in range(5)
    ]
    db_session.add_all(podcasts)
    await db_session.commit()

    tier_service = TierService(db_session)
    downgrade_service = DowngradeService(db_session, tier_service, None)

    preview = await downgrade_service.get_affected_podcasts_preview(
        user_id=test_user.id,
        target_tier="free"
    )

    assert len(preview) == 2  # 2 oldest will be affected
    assert preview[0]["will_be_readonly"] == True
    assert preview[0]["will_be_unpublished"] == True  # First is public
    assert preview[1]["will_be_readonly"] == True
    assert preview[1]["will_be_unpublished"] == True  # Second is public
```

**Run tests** - they should FAIL ❌ (services don't exist yet)

---

### Step 2: Implement Core Services (GREEN)

Implement the services exactly as specified in DD-F048-Backend.md sections 3.1, 3.2, and 3.3.

**Files to create**:
- `backend/app/services/tier_service.py` (copy from DD-F048-Backend.md)
- `backend/app/services/quota_service.py` (copy from DD-F048-Backend.md)
- `backend/app/services/downgrade_service.py` (copy from DD-F048-Backend.md)

**Run tests** - they should PASS ✅

---

### Step 3: Write API Tests (RED)

**File**: `backend/tests/integration/api/test_tiers_api.py`

```python
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_tiers_endpoint(async_client: AsyncClient, free_tier_config, pro_tier_config):
    """Test GET /api/v1/tiers returns tier comparison."""
    response = await async_client.get("/api/v1/tiers")

    assert response.status_code == 200
    data = response.json()

    assert "tiers" in data
    assert len(data["tiers"]) >= 2

    # Verify Free tier
    free_tier = next(t for t in data["tiers"] if t["tier_name"] == "free")
    assert free_tier["monthly_minutes_quota"] == 30
    assert free_tier["max_podcasts"] == 3
    assert free_tier["features"]["can_publish_publicly"] == False

    # Verify Pro tier
    pro_tier = next(t for t in data["tiers"] if t["tier_name"] == "pro")
    assert pro_tier["monthly_minutes_quota"] == 240
    assert pro_tier["max_podcasts"] is None  # Unlimited
    assert pro_tier["features"]["can_publish_publicly"] == True


@pytest.mark.asyncio
async def test_get_my_tier_free_user(async_client: AsyncClient, test_user_token, free_tier_config):
    """Test GET /api/v1/users/me/tier for Free user."""
    headers = {"Authorization": f"Bearer {test_user_token}"}
    response = await async_client.get("/api/v1/users/me/tier", headers=headers)

    assert response.status_code == 200
    data = response.json()

    assert data["tier"] == "free"
    assert data["podcasts"]["max"] == 3
    assert data["monthly_minutes"]["quota"] == 30
    assert data["features"]["can_publish_publicly"] == False


@pytest.mark.asyncio
async def test_get_my_tier_pro_user(async_client: AsyncClient, pro_user_token, pro_subscription, pro_tier_config):
    """Test GET /api/v1/users/me/tier for Pro user."""
    headers = {"Authorization": f"Bearer {pro_user_token}"}
    response = await async_client.get("/api/v1/users/me/tier", headers=headers)

    assert response.status_code == 200
    data = response.json()

    assert data["tier"] == "pro"
    assert data["podcasts"]["max"] is None  # Unlimited
    assert data["monthly_minutes"]["quota"] == 240
    assert data["features"]["can_publish_publicly"] == True


@pytest.mark.asyncio
async def test_get_downgrade_preview(async_client: AsyncClient, pro_user_token, test_user, db_session):
    """Test GET /api/v1/users/me/downgrade-preview."""
    # Create 5 podcasts for Pro user
    from backend.app.models.podcast import Podcast
    from datetime import datetime, timedelta

    podcasts = [
        Podcast(
            user_id=test_user.id,
            name=f"Podcast {i}",
            is_public=(i < 2),
            created_at=datetime.utcnow() - timedelta(days=5-i)
        )
        for i in range(5)
    ]
    db_session.add_all(podcasts)
    await db_session.commit()

    headers = {"Authorization": f"Bearer {pro_user_token}"}
    response = await async_client.get(
        "/api/v1/users/me/downgrade-preview?target_tier=free",
        headers=headers
    )

    assert response.status_code == 200
    data = response.json()

    assert data["current_tier"] == "pro"
    assert data["target_tier"] == "free"
    assert data["total_affected"] == 2  # 5 - 3 = 2
    assert len(data["affected_podcasts"]) == 2


@pytest.mark.asyncio
async def test_get_tiers_unauthenticated(async_client: AsyncClient, free_tier_config):
    """Test unauthenticated users can view pricing."""
    response = await async_client.get("/api/v1/tiers")

    assert response.status_code == 200  # Public endpoint
```

**Run tests** - they should FAIL ❌ (endpoints don't exist yet)

---

### Step 4: Implement API Endpoints (GREEN)

Implement the API endpoints exactly as specified in DD-F048-Backend.md sections 4.1 and 4.2.

**Files to create**:
- `backend/app/api/v1/tiers.py` (copy from DD-F048-Backend.md)
- `backend/app/api/v1/admin/tiers.py` (copy from DD-F048-Backend.md)

**Update**: `backend/app/api/v1/__init__.py` to register routes

```python
from backend.app.api.v1 import tiers

app.include_router(tiers.router, prefix="/api/v1", tags=["tiers"])
```

**Run tests** - they should PASS ✅

---

### Step 5: Implement Feature Gates (GREEN)

**File**: `backend/app/core/feature_gates.py`

Copy the decorators from DD-F048-Backend.md section 5.1.

**File**: `backend/tests/unit/core/test_feature_gates.py`

```python
import pytest
from fastapi import HTTPException
from backend.app.core.feature_gates import require_tier, require_feature, check_quota


@pytest.mark.asyncio
async def test_require_tier_allows_pro_user(db_session, test_user, pro_subscription):
    """Test @require_tier allows Pro user access."""

    @require_tier("pro")
    async def protected_endpoint(current_user=test_user, db=db_session):
        return {"message": "success"}

    result = await protected_endpoint()
    assert result["message"] == "success"


@pytest.mark.asyncio
async def test_require_tier_blocks_free_user(db_session, test_user):
    """Test @require_tier blocks Free user from Pro endpoint."""

    @require_tier("pro")
    async def protected_endpoint(current_user=test_user, db=db_session):
        return {"message": "success"}

    with pytest.raises(HTTPException) as exc_info:
        await protected_endpoint()

    assert exc_info.value.status_code == 403
    assert "TIER_UPGRADE_REQUIRED" in str(exc_info.value.detail)


@pytest.mark.asyncio
async def test_require_feature_allows_pro_user(db_session, test_user, pro_subscription, pro_tier_config):
    """Test @require_feature allows Pro user with feature access."""

    @require_feature("can_publish_publicly")
    async def protected_endpoint(current_user=test_user, db=db_session):
        return {"message": "success"}

    result = await protected_endpoint()
    assert result["message"] == "success"


@pytest.mark.asyncio
async def test_require_feature_blocks_free_user(db_session, test_user, free_tier_config):
    """Test @require_feature blocks Free user from Pro feature."""

    @require_feature("can_publish_publicly")
    async def protected_endpoint(current_user=test_user, db=db_session):
        return {"message": "success"}

    with pytest.raises(HTTPException) as exc_info:
        await protected_endpoint()

    assert exc_info.value.status_code == 403
    assert "FEATURE_NOT_AVAILABLE" in str(exc_info.value.detail)


@pytest.mark.asyncio
async def test_check_quota_allows_within_limit(db_session, test_user, free_tier_config):
    """Test @check_quota allows podcast creation within limit."""
    from backend.app.models.podcast import Podcast

    # Create 2 podcasts (Free tier limit is 3)
    podcast1 = Podcast(user_id=test_user.id, name="Podcast 1")
    podcast2 = Podcast(user_id=test_user.id, name="Podcast 2")
    db_session.add_all([podcast1, podcast2])
    await db_session.commit()

    @check_quota("podcast_creation")
    async def create_podcast_endpoint(current_user=test_user, db=db_session):
        return {"message": "success"}

    result = await create_podcast_endpoint()
    assert result["message"] == "success"


@pytest.mark.asyncio
async def test_check_quota_blocks_at_limit(db_session, test_user, free_tier_config):
    """Test @check_quota blocks podcast creation at limit."""
    from backend.app.models.podcast import Podcast

    # Create 3 podcasts (Free tier limit)
    podcasts = [Podcast(user_id=test_user.id, name=f"Podcast {i}") for i in range(3)]
    db_session.add_all(podcasts)
    await db_session.commit()

    @check_quota("podcast_creation")
    async def create_podcast_endpoint(current_user=test_user, db=db_session):
        return {"message": "success"}

    with pytest.raises(HTTPException) as exc_info:
        await create_podcast_endpoint()

    assert exc_info.value.status_code == 403
    assert "QUOTA_EXCEEDED" in str(exc_info.value.detail)
```

---

### Step 6: Update Webhook Handler (GREEN)

**File**: `backend/app/api/v1/stripe_webhooks.py`

Add downgrade handling to existing F047 webhook handler:

```python
# Add to existing webhook handler

elif event_type == "customer.subscription.deleted":
    # User cancelled subscription or trial ended
    subscription_id = event_data["id"]

    # Get subscription from DB
    stmt = select(Subscription).where(
        Subscription.stripe_subscription_id == subscription_id
    )
    result = await db.execute(stmt)
    subscription = result.scalar_one_or_none()

    if subscription:
        # Store previous tier before updating
        previous_tier = subscription.tier

        # Update subscription status
        subscription.status = "canceled"
        subscription.canceled_at = datetime.fromtimestamp(event_data["canceled_at"])

        await db.commit()

        # Execute downgrade side effects
        tier_service = TierService(db)
        notification_service = NotificationService(db)
        downgrade_service = DowngradeService(db, tier_service, notification_service)

        downgrade_result = await downgrade_service.execute_downgrade(
            user_id=subscription.user_id,
            from_tier=previous_tier,
            to_tier="free"
        )

        logger.info(
            f"Downgrade executed for user {subscription.user_id}: "
            f"{downgrade_result['marked_readonly']} podcasts marked read-only, "
            f"{downgrade_result['unpublished']} podcasts unpublished"
        )
```

---

### Step 7: Apply Feature Gates to Existing Endpoints (REFACTOR)

Update existing podcast and episode endpoints to enforce tier restrictions.

**File**: `backend/app/api/v1/podcasts.py`

```python
from backend.app.core.feature_gates import require_feature, check_quota

# Add to podcast creation endpoint
@router.post("/")
@check_quota("podcast_creation")
async def create_podcast(...):
    ...

# Add to publish endpoint
@router.patch("/{podcast_id}/publish")
@require_feature("can_publish_publicly")
async def publish_podcast(...):
    ...

# Add read-only check to update endpoint
@router.patch("/{podcast_id}")
async def update_podcast(podcast_id: int, ...):
    # ... existing code ...

    # Check read-only
    if podcast.read_only:
        raise HTTPException(
            status_code=403,
            detail={
                "error": "PODCAST_READONLY",
                "message": "This podcast is read-only. Upgrade to Pro to unlock editing.",
                "podcast_id": podcast_id,
                "upgrade_required": True
            }
        )

    # ... rest of update logic ...
```

---

## Validation Checklist

Before marking this task complete, verify:

### Core Services
- [ ] `TierService` implemented with all methods
- [ ] `QuotaService` implemented with quota enforcement logic
- [ ] `DowngradeService` implemented with side effect execution
- [ ] Request-level caching for tier determination
- [ ] All service methods have docstrings

### API Endpoints
- [ ] `GET /api/v1/tiers` returns tier comparison
- [ ] `GET /api/v1/users/me/tier` returns user tier and quota
- [ ] `GET /api/v1/users/me/downgrade-preview` returns affected podcasts
- [ ] `POST /api/v1/admin/users/{id}/grant-pro` grants free Pro access
- [ ] `POST /api/v1/admin/users/{id}/extend-subscription` extends subscription
- [ ] All endpoints registered in FastAPI router

### Feature Gates
- [ ] `@require_tier` decorator implemented
- [ ] `@require_feature` decorator implemented
- [ ] `@check_quota` decorator implemented
- [ ] Feature gates return 403 with proper error format
- [ ] Feature gates applied to all relevant endpoints

### Webhook Integration
- [ ] `customer.subscription.deleted` handler added
- [ ] Downgrade side effects execute on cancellation
- [ ] Notification sent to user

### Business Logic
- [ ] Episode generation enforces quotas
- [ ] Podcast CRUD respects read-only flag
- [ ] A la carte minute consumption logic implemented

### Tests
- [ ] All service tests pass (90%+ coverage)
- [ ] All API tests pass (85%+ coverage)
- [ ] All feature gate tests pass (100% coverage)
- [ ] Webhook tests pass with mocked Stripe events

### Error Handling
- [ ] Custom exceptions created
- [ ] Consistent error response format
- [ ] User-friendly error messages

---

## Completion Criteria

This task is complete when:

1. ✅ All tests pass (service + API + feature gate tests)
2. ✅ Test coverage ≥ 80% for backend
3. ✅ All API endpoints work via `/docs` (OpenAPI)
4. ✅ Feature gates correctly block unauthorized access
5. ✅ Downgrade side effects execute successfully
6. ✅ Code review passes (next phase)

---

## Next Steps

After implementation:
1. Run backend code review agent (F048-Backend-Code-Review-Prompt.md)
2. If issues found, run code fix agent (F048-Backend-Code-Fix-Prompt.md)
3. Proceed to frontend implementation (F048-Frontend-Implementation-Prompt.md)

---

**Agent**: Follow TDD strictly - RED → GREEN → REFACTOR
**Quality**: 80%+ test coverage required
**Performance**: Tier determination < 50ms with caching
