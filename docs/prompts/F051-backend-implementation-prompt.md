# Backend Implementation Prompt: F051 - Dynamic Pricing System

**Feature ID**: F051
**Design Document**: `docs/design/DD-F051-Dynamic-Pricing.md`
**Target Agent**: Backend Implementation Agent
**Created**: 2025-11-30
**Workflow**: Workflow A - Phase 3 (Implementation)

---

## AI Development Strategy Context

This implementation follows the **AI Development Strategy** specialized agent prompts:
- **Primary Agent**: `docs/prompts/agents/04_BACKEND_IMPLEMENTATION_AGENT.md`
- **Contract-First**: OpenAPI contract defined in Design Document Section 3.2
- **TDD Mandatory**: RED-GREEN-REFACTOR cycle required
- **Coverage Target**: 85%+ required

**Reference Documents**:
- Design Document: `docs/design/DD-F051-Dynamic-Pricing.md`
- OpenAPI Contract: Design Document Section 3.2
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A Phase 3: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md#phase-3-implementation`

---

## Mission

You are an **AI Backend Implementation Agent** tasked with implementing the Dynamic Pricing API for PodForger.

**Goal**: Create a new `GET /api/v1/pricing` endpoint that returns combined tier configuration and subscription pricing data with server-side caching.

---

## Required Reading (Read These FIRST)

Before writing any code, read these documents completely:

1. **Design Document**: `docs/design/DD-F051-Dynamic-Pricing.md` (ALL sections)
2. **PodForger Guidelines**: `CLAUDE.md`
3. **Database Schema**: `docs/db_datamodel.md` (tables: `tier_configurations`, `subscription_plans`)
4. **Existing Code Reference**:
   - `backend/app/api/v1/tiers.py` - Existing tier endpoints
   - `backend/app/services/tier_service.py` - Tier business logic
   - `backend/app/schemas/tier.py` - Tier Pydantic schemas
   - `backend/app/models/billing.py` - Billing models including SubscriptionPlan

---

## Implementation Tasks

### Task 1: Create Pricing Schemas (TDD)

**File**: `backend/app/schemas/pricing.py`

**Test File**: `backend/tests/unit/schemas/test_pricing_schema.py`

**Schema Requirements** (from OpenAPI contract):

```python
from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from humps import camelize

def to_camel(string: str) -> str:
    return camelize(string)

class PricingInfo(BaseModel):
    """Subscription pricing information"""
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel
    )

    price_cents: int
    currency: str = "USD"
    billing_interval: str = "month"  # 'month' or 'year'
    stripe_price_id: Optional[str] = None

class TierFeatures(BaseModel):
    """Tier feature flags"""
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel
    )

    can_publish_publicly: bool
    has_analytics: bool
    has_youtube_integration: bool
    has_rss_feeds: bool

class PricingTier(BaseModel):
    """Combined tier configuration with pricing"""
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel
    )

    tier_name: str
    display_name: str
    description: Optional[str] = None
    monthly_minutes_quota: int
    max_podcasts: Optional[int] = None  # None = unlimited
    max_episode_duration_minutes: int
    retention_days: int
    features: TierFeatures
    pricing: Optional[PricingInfo] = None  # None for tiers without paid plans
    is_highlighted: bool = False
    cta_text: str
    sort_order: int

class PricingResponse(BaseModel):
    """API response for pricing endpoint"""
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel
    )

    tiers: List[PricingTier]
    current_user_tier: Optional[str] = None  # None if unauthenticated
```

**TDD Workflow**:
1. **RED**: Write tests for schema validation, serialization, camelCase conversion
2. **GREEN**: Implement schemas to pass tests
3. **REFACTOR**: Clean up and add docstrings

**Required Tests**:
```python
# backend/tests/unit/schemas/test_pricing_schema.py
def test_pricing_info_schema_valid():
    """Test PricingInfo with valid data"""

def test_pricing_info_defaults():
    """Test PricingInfo default values (USD, month)"""

def test_tier_features_schema():
    """Test TierFeatures boolean fields"""

def test_pricing_tier_schema_complete():
    """Test PricingTier with all fields"""

def test_pricing_tier_nullable_fields():
    """Test PricingTier with null maxPodcasts and pricing"""

def test_pricing_response_camel_case():
    """Test response uses camelCase aliases"""

def test_pricing_response_empty_tiers():
    """Test response with empty tiers array"""
```

---

### Task 2: Create Pricing Service (TDD)

**File**: `backend/app/services/pricing_service.py`

**Test File**: `backend/tests/unit/services/test_pricing_service.py`

**Service Requirements**:

```python
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.models.tier import TierConfiguration
from app.models.billing import SubscriptionPlan
from app.schemas.pricing import PricingResponse, PricingTier, PricingInfo, TierFeatures

# Cache configuration
CACHE_TTL_MINUTES = 5

class PricingService:
    """Service for fetching combined tier and pricing data with caching"""

    _cache: Optional[PricingResponse] = None
    _cache_expires: Optional[datetime] = None

    async def get_pricing(
        self,
        db: AsyncSession,
        current_user_tier: Optional[str] = None
    ) -> PricingResponse:
        """
        Get combined tier and pricing data with caching.

        Args:
            db: Database session
            current_user_tier: Current user's tier name (None if unauthenticated)

        Returns:
            PricingResponse with all tiers and optional user context
        """
        # Check cache
        if self._is_cache_valid():
            return self._get_cached_response(current_user_tier)

        # Fetch fresh data
        tiers = await self._fetch_pricing_from_db(db)

        # Update cache
        self._update_cache(tiers)

        return PricingResponse(
            tiers=tiers,
            current_user_tier=current_user_tier
        )

    def invalidate_cache(self) -> None:
        """Manually invalidate pricing cache (call after admin updates)"""
        self._cache = None
        self._cache_expires = None

    def _is_cache_valid(self) -> bool:
        """Check if cache is valid and not expired"""
        if self._cache is None or self._cache_expires is None:
            return False
        return datetime.utcnow() < self._cache_expires

    def _get_cached_response(self, current_user_tier: Optional[str]) -> PricingResponse:
        """Return cached tiers with current user context"""
        return PricingResponse(
            tiers=self._cache.tiers if self._cache else [],
            current_user_tier=current_user_tier
        )

    def _update_cache(self, tiers: list[PricingTier]) -> None:
        """Update cache with new tiers data"""
        self._cache = PricingResponse(tiers=tiers, current_user_tier=None)
        self._cache_expires = datetime.utcnow() + timedelta(minutes=CACHE_TTL_MINUTES)

    async def _fetch_pricing_from_db(self, db: AsyncSession) -> list[PricingTier]:
        """Fetch tier configurations with pricing from database"""
        # Query tier configurations
        tier_query = select(TierConfiguration).where(
            TierConfiguration.is_active == True
        ).order_by(TierConfiguration.sort_order)

        tier_result = await db.execute(tier_query)
        tier_configs = tier_result.scalars().all()

        # Query subscription plans
        plan_query = select(SubscriptionPlan).where(
            SubscriptionPlan.is_active == True
        )
        plan_result = await db.execute(plan_query)
        plans_by_tier = {p.tier_name: p for p in plan_result.scalars().all()}

        # Combine tier configs with pricing
        pricing_tiers = []
        for config in tier_configs:
            plan = plans_by_tier.get(config.tier_name)

            pricing_info = None
            if plan:
                pricing_info = PricingInfo(
                    price_cents=plan.price_cents,
                    currency=plan.currency,
                    billing_interval=plan.billing_interval,
                    stripe_price_id=plan.stripe_price_id
                )

            tier = PricingTier(
                tier_name=config.tier_name,
                display_name=config.display_name,
                description=config.description,
                monthly_minutes_quota=config.monthly_minutes_quota,
                max_podcasts=config.max_podcasts,
                max_episode_duration_minutes=config.max_episode_duration_minutes,
                retention_days=config.retention_days,
                features=TierFeatures(
                    can_publish_publicly=config.can_publish_publicly,
                    has_analytics=config.has_analytics,
                    has_youtube_integration=config.has_youtube_integration,
                    has_rss_feeds=config.has_rss_feeds
                ),
                pricing=pricing_info,
                is_highlighted=config.tier_name == "pro",  # Highlight Pro tier
                cta_text=self._get_cta_text(config.tier_name),
                sort_order=config.sort_order
            )
            pricing_tiers.append(tier)

        return pricing_tiers

    def _get_cta_text(self, tier_name: str) -> str:
        """Get call-to-action text for tier"""
        cta_map = {
            "free": "Get Started Free",
            "pro": "Upgrade to Pro",
            "creator": "Contact Sales",
        }
        return cta_map.get(tier_name, "Get Started")


# Singleton instance
pricing_service = PricingService()
```

**TDD Workflow**:
1. **RED**: Write tests for service methods
2. **GREEN**: Implement service
3. **REFACTOR**: Optimize and add type hints

**Required Tests**:
```python
# backend/tests/unit/services/test_pricing_service.py
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta

class TestPricingService:
    @pytest.fixture
    def service(self):
        """Fresh service instance for each test"""
        from app.services.pricing_service import PricingService
        return PricingService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return AsyncMock()

    async def test_get_pricing_returns_all_tiers(self, service, mock_db):
        """Verify all active tiers are returned"""

    async def test_get_pricing_includes_pricing_info(self, service, mock_db):
        """Verify pricing data from subscription_plans included"""

    async def test_get_pricing_with_user_tier(self, service, mock_db):
        """Verify currentUserTier populated when provided"""

    async def test_get_pricing_without_user_tier(self, service, mock_db):
        """Verify currentUserTier is None when not provided"""

    async def test_tiers_sorted_by_sort_order(self, service, mock_db):
        """Verify tiers returned in correct order"""

    async def test_cache_hit_skips_db_query(self, service, mock_db):
        """Verify cache hit returns cached data without DB query"""

    async def test_cache_miss_queries_database(self, service, mock_db):
        """Verify cache miss triggers DB query"""

    async def test_cache_invalidation(self, service):
        """Verify manual cache invalidation works"""

    async def test_tier_without_subscription_plan(self, service, mock_db):
        """Verify tiers without pricing show null pricing field"""

    def test_get_cta_text_free(self, service):
        """Verify CTA text for free tier"""
        assert service._get_cta_text("free") == "Get Started Free"

    def test_get_cta_text_pro(self, service):
        """Verify CTA text for pro tier"""
        assert service._get_cta_text("pro") == "Upgrade to Pro"
```

---

### Task 3: Create Pricing API Endpoint (TDD)

**File**: `backend/app/api/v1/pricing.py`

**Test File**: `backend/tests/integration/api/test_pricing_api.py`

**Endpoint Requirements**:

```python
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.core.database import get_db
from app.core.dependencies import get_optional_current_user
from app.models.user import User
from app.schemas.pricing import PricingResponse
from app.services.pricing_service import pricing_service

router = APIRouter(prefix="/pricing", tags=["Pricing"])


@router.get(
    "",
    response_model=PricingResponse,
    summary="Get pricing information",
    description="""
    Returns combined tier configuration and pricing data.
    Public endpoint - authentication optional for user context.

    **Response includes:**
    - All active tiers with quotas and features
    - Subscription pricing from database
    - Current user's tier (if authenticated)

    **Caching:**
    - Server-side: 5 minute TTL
    - Client recommendation: 1 hour staleTime
    """
)
async def get_pricing(
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
) -> PricingResponse:
    """
    Get pricing information for all tiers.

    Public endpoint - authentication optional for user context.
    """
    user_tier = None
    if current_user:
        # Get user's current tier from their subscription or default to 'free'
        user_tier = current_user.tier or "free"

    return await pricing_service.get_pricing(db, user_tier)
```

**Register Router** in `backend/app/api/v1/__init__.py`:
```python
from app.api.v1.pricing import router as pricing_router

# Add to router list
api_router.include_router(pricing_router)
```

**Required Integration Tests**:
```python
# backend/tests/integration/api/test_pricing_api.py
import pytest
from httpx import AsyncClient

class TestPricingAPI:
    @pytest.mark.asyncio
    async def test_get_pricing_public_access(self, async_client: AsyncClient):
        """Verify public access without authentication"""
        response = await async_client.get("/api/v1/pricing")
        assert response.status_code == 200
        data = response.json()
        assert "tiers" in data
        assert "currentUserTier" in data
        assert data["currentUserTier"] is None

    @pytest.mark.asyncio
    async def test_get_pricing_authenticated(
        self, async_client: AsyncClient, auth_headers: dict
    ):
        """Verify authenticated user gets their tier info"""
        response = await async_client.get(
            "/api/v1/pricing",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["currentUserTier"] is not None

    @pytest.mark.asyncio
    async def test_get_pricing_response_structure(self, async_client: AsyncClient):
        """Verify response matches OpenAPI schema"""
        response = await async_client.get("/api/v1/pricing")
        assert response.status_code == 200
        data = response.json()

        # Verify structure
        assert isinstance(data["tiers"], list)

        if data["tiers"]:
            tier = data["tiers"][0]
            assert "tierName" in tier
            assert "displayName" in tier
            assert "monthlyMinutesQuota" in tier
            assert "features" in tier
            assert "isHighlighted" in tier
            assert "ctaText" in tier
            assert "sortOrder" in tier

    @pytest.mark.asyncio
    async def test_get_pricing_includes_free_tier(self, async_client: AsyncClient):
        """Verify free tier is included"""
        response = await async_client.get("/api/v1/pricing")
        data = response.json()

        tier_names = [t["tierName"] for t in data["tiers"]]
        assert "free" in tier_names

    @pytest.mark.asyncio
    async def test_get_pricing_includes_pro_tier(self, async_client: AsyncClient):
        """Verify pro tier is included with pricing"""
        response = await async_client.get("/api/v1/pricing")
        data = response.json()

        pro_tier = next((t for t in data["tiers"] if t["tierName"] == "pro"), None)
        assert pro_tier is not None
        assert pro_tier["pricing"] is not None
        assert pro_tier["pricing"]["priceCents"] > 0

    @pytest.mark.asyncio
    async def test_get_pricing_camel_case_response(self, async_client: AsyncClient):
        """Verify response uses camelCase"""
        response = await async_client.get("/api/v1/pricing")
        data = response.json()

        # Check camelCase keys (not snake_case)
        assert "currentUserTier" in data  # Not current_user_tier
        if data["tiers"]:
            tier = data["tiers"][0]
            assert "tierName" in tier  # Not tier_name
            assert "monthlyMinutesQuota" in tier  # Not monthly_minutes_quota
```

---

### Task 4: Create Optional Current User Dependency

If not already exists, create `get_optional_current_user`:

**File**: `backend/app/core/dependencies.py` (or similar)

```python
from typing import Optional
from fastapi import Depends
from app.models.user import User

async def get_optional_current_user(
    # Your existing auth logic here, but catching exceptions
) -> Optional[User]:
    """
    Get current user if authenticated, None otherwise.
    Does not raise 401 for unauthenticated requests.
    """
    try:
        return await get_current_user(...)  # Your existing function
    except:
        return None
```

---

## Implementation Workflow

### Step 1: Create Feature Branch
```bash
git checkout -b feature/F051-dynamic-pricing-backend
```

### Step 2: RED Phase - Write Failing Tests
```bash
# Create test files first
# Run tests to see them fail
pytest backend/tests/unit/schemas/test_pricing_schema.py -v
pytest backend/tests/unit/services/test_pricing_service.py -v
pytest backend/tests/integration/api/test_pricing_api.py -v
```

### Step 3: GREEN Phase - Implement to Pass Tests
```bash
# Implement schemas, service, and endpoint
# Run tests again
pytest backend/tests/ -v --cov=backend/app/schemas/pricing --cov=backend/app/services/pricing_service --cov=backend/app/api/v1/pricing
```

### Step 4: REFACTOR Phase - Clean Up
- Add docstrings
- Optimize queries
- Add type hints
- Run linting

### Step 5: Verify Coverage
```bash
pytest --cov=backend --cov-report=term-missing --cov-fail-under=85
```

### Step 6: Run Linting & Type Checking
```bash
ruff check backend/app/schemas/pricing.py backend/app/services/pricing_service.py backend/app/api/v1/pricing.py
mypy backend/app/schemas/pricing.py backend/app/services/pricing_service.py backend/app/api/v1/pricing.py
```

### Step 7: Run Security Scan
```bash
bandit -r backend/app/schemas/pricing.py backend/app/services/pricing_service.py backend/app/api/v1/pricing.py
```

### Step 8: Verify API Works
```bash
# Start backend
cd backend && uvicorn app.main:app --reload

# Test endpoint
curl http://localhost:8000/api/v1/pricing | python -m json.tool

# Check OpenAPI docs
open http://localhost:8000/docs#/Pricing/get_pricing_api_v1_pricing_get
```

---

## Critical Requirements Checklist

### Must Complete (AUTO-FAIL if missing):
- [ ] Tests written BEFORE implementation (TDD)
- [ ] Test coverage >= 85% for new code
- [ ] All tests passing
- [ ] No linting errors (ruff check passes)
- [ ] No type errors (mypy passes)
- [ ] No security issues (bandit scan clean)
- [ ] Response matches OpenAPI schema in Design Document Section 3.2
- [ ] CamelCase serialization works correctly

### Database (Not Required):
- [x] No database changes needed
- [x] Uses existing `tier_configurations` and `subscription_plans` tables

### API Documentation:
- [ ] Update `docs/api-design.md` with new endpoint
- [ ] Verify OpenAPI docs auto-generated at `/docs`

---

## Forbidden Practices (DO NOT DO)

- Skip writing tests
- Write implementation before tests
- Leave TODO comments
- Hardcode pricing values
- Create N+1 queries
- Skip cache implementation
- Use string SQL queries (use ORM)
- Commit broken tests

---

## Output Deliverables

When implementation is complete, deliver:

1. **New Files Created**:
   - `backend/app/schemas/pricing.py`
   - `backend/app/services/pricing_service.py`
   - `backend/app/api/v1/pricing.py`
   - `backend/tests/unit/schemas/test_pricing_schema.py`
   - `backend/tests/unit/services/test_pricing_service.py`
   - `backend/tests/integration/api/test_pricing_api.py`

2. **Files Modified**:
   - `backend/app/api/v1/__init__.py` (router registration)

3. **Verification Results**:
   - pytest output showing all tests pass
   - Coverage report showing >= 85%
   - ruff check output (no errors)
   - mypy check output (no errors)
   - bandit scan output (no issues)

4. **Implementation Report**:
   - Generate report at: `docs/reports/F051-backend-implementation-report.md`

---

## Success Criteria

Your implementation is successful if:

- All tests pass (100% pass rate)
- Test coverage >= 85%
- No linting errors
- No type errors
- No security issues
- `GET /api/v1/pricing` returns valid response
- Response matches OpenAPI schema exactly
- Cache works (second request faster)
- API accessible without authentication
- Authenticated requests include user tier

---

**Prompt End**
