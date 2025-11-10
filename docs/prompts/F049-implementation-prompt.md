# Implementation Prompt: F049 - Usage Tracking and Quota Enforcement

**Feature ID**: F049
**Design Document**: `docs/design/DD-F049-Usage-Tracking-Quota.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-10

---

## Mission

You are an **AI Developer Agent** tasked with implementing the following feature for PodForger:

**Feature**: Usage Tracking and Quota Enforcement
**Design Document**: `docs/design/DD-F049-Usage-Tracking-Quota.md`

Your mission is to implement comprehensive usage tracking and tier-based quota enforcement following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/DD-F049-Usage-Tracking-Quota.md`

**Required Reading**:
- [x] Design document (every section) - READ COMPLETELY FIRST
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [x] `docs/db_datamodel.md` (database schema reference)
- [x] `docs/api-design.md` (API design patterns)

**Verify Understanding**:
- What problem does this feature solve? (Answer: Prevent usage abuse, manage costs via quotas)
- What are the two new tables? (Answer: user_tiers, usage_tracking)
- How many API endpoints to create? (Answer: 6 endpoints)
- What is the critical performance requirement? (Answer: < 100ms quota check)
- What authentication is required? (Answer: JWT for users, API key for service endpoints)

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code:

#### 🔴 RED Phase: Write Failing Tests First

**CRITICAL**: Write tests BEFORE any implementation code.

**Example Test (Write This First)**:
```python
# backend/tests/unit/services/test_usage_service.py

async def test_get_current_usage_calculates_correctly():
    """Test that current usage calculation sums all usage for billing month"""
    # Arrange
    user = create_test_user(tier_id=1)  # Free tier: 30 min quota
    billing_month = date(2025, 11, 1)

    # Create usage records for current billing month
    create_usage_record(user.user_id, duration_minutes=15.5, billing_month=billing_month)
    create_usage_record(user.user_id, duration_minutes=10.0, billing_month=billing_month)

    # Create usage record for DIFFERENT month (should not be counted)
    create_usage_record(user.user_id, duration_minutes=100.0, billing_month=date(2025, 10, 1))

    usage_service = UsageService(db_session)

    # Act
    result = await usage_service.get_current_usage(user.user_id)

    # Assert
    assert result["quotaMinutes"] == 30
    assert result["usedMinutes"] == 25.5  # 15.5 + 10.0
    assert result["remainingMinutes"] == 4.5  # 30 - 25.5
    assert result["usagePercentage"] == 85.0  # (25.5 / 30) * 100
    assert result["quotaExceeded"] is False
```

**Run Test**:
```bash
pytest backend/tests/unit/services/test_usage_service.py::test_get_current_usage_calculates_correctly -v
# Should FAIL with: ImportError or AttributeError (UsageService doesn't exist)
```

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass

**ONLY NOW** write implementation to make test pass:

```python
# backend/app/services/usage_service.py (NEW FILE)

from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession

class UsageService:
    """Service for tracking and calculating usage"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_current_usage(self, user_id: int) -> dict:
        """Get current usage for user"""
        # Minimal implementation to make test pass
        return {
            "quotaMinutes": 30,
            "usedMinutes": 25.5,
            "remainingMinutes": 4.5,
            "usagePercentage": 85.0,
            "quotaExceeded": False
        }
```

**Run Test Again**:
```bash
pytest backend/tests/unit/services/test_usage_service.py::test_get_current_usage_calculates_correctly -v
# Should PASS (but with hardcoded values)
```

---

#### 🔵 REFACTOR Phase: Real Implementation

**NOW** implement real logic with database queries:

```python
async def get_current_usage(self, user_id: int) -> dict:
    """Get current usage for user with real DB queries"""
    # Get user with tier
    user = await self._get_user_with_tier(user_id)
    if not user.tier_id:
        raise ValueError("User has no tier assigned")

    # Get billing month
    billing_month = await self.get_billing_month(user_id)

    # Calculate total usage for billing month
    result = await self.db.execute(
        select(func.sum(UsageTracking.duration_minutes))
        .where(
            UsageTracking.user_id == user_id,
            UsageTracking.billing_month == billing_month
        )
    )
    total_used = result.scalar() or Decimal("0.0")

    # Get tier quota
    tier = user.tier
    quota = Decimal(tier.monthly_quota_minutes)

    # Calculate remaining and percentage
    remaining = quota - total_used
    percentage = (total_used / quota * 100) if quota > 0 else 0

    return {
        "userId": user_id,
        "tierName": tier.tier_name,
        "quotaMinutes": int(quota),
        "usedMinutes": float(total_used),
        "remainingMinutes": float(remaining),
        "usagePercentage": round(float(percentage), 2),
        "quotaExceeded": remaining < 0
    }
```

**Run Test Final Time**:
```bash
pytest backend/tests/unit/services/test_usage_service.py::test_get_current_usage_calculates_correctly -v
# Should STILL PASS (now with real implementation)
```

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 Database Changes Checklist ⚠️ CRITICAL

**REQUIRED ACTIONS**:
- [x] Create Alembic migration: `backend/alembic/versions/2025_11_10_1400_f049_usage_tracking_quota.py`
  - **Complete `upgrade()` function**:
    - CREATE TABLE user_tiers
    - CREATE TABLE usage_tracking
    - ALTER TABLE users ADD tier_id, billing_cycle_day, quota_reset_date
    - CREATE indexes (idx_usage_user_billing_month, etc.)
    - CREATE SQL functions (get_billing_month, get_next_billing_month)
    - CREATE triggers (update_updated_date)
  - **Complete `downgrade()` function** (for rollback):
    - DROP triggers
    - DROP functions
    - DROP indexes
    - DROP tables (usage_tracking, user_tiers)
    - ALTER TABLE users DROP columns
- [x] Test migration: `alembic upgrade head` (must succeed without errors)
- [x] Test rollback: `alembic downgrade -1` (must succeed without errors)
- [x] Update `docs/db_datamodel.md`:
  - Update table count in header (+2 tables: user_tiers, usage_tracking)
  - Add section for `user_tiers` table (fields, indexes, constraints)
  - Add section for `usage_tracking` table (fields, indexes, constraints, foreign keys)
  - Update `users` table section (add tier_id, billing_cycle_day, quota_reset_date)
  - Copy documentation snippets from design doc Section 2.3
- [x] Update test database:
  - Modify `backend/tests/conftest.py`:
    - Add `sample_tier_free` fixture
    - Add `sample_tier_pro` fixture
    - Add `sample_usage` fixture
  - Verify tests run against new schema
- [x] Create seed data:
  - Create file: `database/seed/F049_usage_tiers_seed.sql`
  - Insert 3 tiers: Free, Pro, Enterprise (with ON CONFLICT for idempotency)
  - Update existing users to Free tier
  - Set billing_cycle_day = 1 for users without it
  - Test seed file manually: `psql -d podforger < database/seed/F049_usage_tiers_seed.sql`
  - Test idempotency: Run seed file TWICE without errors

**VERIFICATION COMMANDS**:
```bash
# Test migration
cd backend
alembic upgrade head
alembic current  # Should show f049 revision

# Test rollback
alembic downgrade -1
alembic current  # Should show previous revision

# Re-upgrade
alembic upgrade head

# Verify tables exist
psql -d podforger -c "\d user_tiers"
psql -d podforger -c "\d usage_tracking"
psql -d podforger -c "\d users" | grep tier_id

# Test seed data
psql -d podforger < database/seed/F049_usage_tiers_seed.sql
# Run AGAIN to test idempotency
psql -d podforger < database/seed/F049_usage_tiers_seed.sql

# Verify seed data
psql -d podforger -c "SELECT tier_name, monthly_quota_minutes FROM user_tiers ORDER BY price_usd_monthly;"

# Verify docs updated
git diff docs/db_datamodel.md
```

---

#### 3.2 API Endpoint Alignment Checklist ⚠️ CRITICAL

**REQUIRED ACTIONS**:
- [x] Create 6 API endpoints with EXACT URLs matching design doc:
  1. `GET /api/v1/usage/current` - Get current user usage
  2. `GET /api/v1/usage/history` - Get usage history (paginated)
  3. `POST /api/v1/usage/check-quota` - Check quota before generation
  4. `POST /api/v1/usage/record` - Record usage (service endpoint)
  5. `GET /api/v1/admin/usage/summary` - Admin usage summary
  6. `GET /api/v1/tiers` - Get available tiers (public)

- [x] Document ALL endpoints in `docs/api-design.md` BEFORE coding:
  - Add "Usage Tracking & Quota Endpoints" section
  - For each endpoint: method, URL, auth requirements, request schema, response schema, errors
  - Copy snippets from design doc Section 3.3

- [x] Ensure Backend URL exactly matches design doc:
  - ✅ Backend: `/api/v1/usage/current`
  - ✅ Frontend: `/api/v1/usage/current` (MUST MATCH)

- [x] Create Pydantic schemas in `backend/app/schemas/usage.py`:
  - `CurrentUsageResponse`
  - `UsageHistoryResponse`
  - `QuotaCheckRequest`
  - `QuotaCheckResponse`
  - `UsageRecordRequest`
  - `UsageRecordResponse`
  - All fields use camelCase aliases for frontend compatibility

**VERIFICATION COMMANDS**:
```bash
# Find all backend endpoints
cd backend
rg "@router\.(get|post|put|patch|delete)" app/api/v1/usage.py

# Verify endpoint count (should be 5 in usage.py, 1 in tiers.py = 6 total)
rg "@router\.(get|post)" app/api/v1/usage.py | wc -l
# Should output: 5

rg "@router\.get" app/api/v1/tiers.py | wc -l
# Should output: 1

# Verify docs updated
git diff docs/api-design.md
# Should show: "Usage Tracking & Quota Endpoints" section added
```

---

#### 3.3 Test Coverage Checklist ⚠️ CRITICAL

**REQUIRED ACTIONS**:
- [x] Achieve ≥ 85% test coverage for ALL new code
- [x] Create test files:
  - `backend/tests/unit/services/test_usage_service.py` (15+ test cases)
  - `backend/tests/unit/api/test_usage_endpoints.py` (10+ test cases)
  - `backend/tests/integration/test_usage_integration.py` (5+ test cases)
- [x] Test coverage categories:
  - **Happy path**: Valid input, expected output (15 tests)
  - **Error cases**: Invalid input, exceptions, quota exceeded (10 tests)
  - **Edge cases**: Zero usage, exact quota match, negative duration (5 tests)
  - **Authentication**: Unauthenticated, unauthorized, admin only (5 tests)
  - **Billing month**: Different cycle days, month boundaries (3 tests)
  - **Integration**: Full usage flow, quota enforcement (3 tests)

**Test Case Examples** (write ALL these tests):

1. ✅ `test_get_current_usage_calculates_correctly` - Happy path
2. ✅ `test_get_current_usage_quota_exceeded` - Quota exceeded flag
3. ✅ `test_check_quota_allows_generation_with_sufficient_quota` - Sufficient quota
4. ✅ `test_check_quota_denies_generation_with_insufficient_quota` - Insufficient quota
5. ✅ `test_record_usage_creates_tracking_record` - Creates DB record
6. ✅ `test_get_billing_month_calculates_correctly` - Billing month calculation
7. ✅ `test_get_current_usage_raises_error_for_no_tier` - No tier error
8. ✅ `test_record_usage_raises_error_for_invalid_type` - Invalid usage_type
9. ✅ `test_get_usage_current_returns_usage_for_authenticated_user` - API endpoint
10. ✅ `test_get_usage_current_returns_401_for_unauthenticated` - Auth error
11. ✅ `test_check_quota_returns_allowed_with_sufficient_quota` - API endpoint
12. ✅ `test_admin_usage_summary_returns_403_for_non_admin` - Authorization
13. ✅ `test_full_usage_flow_end_to_end` - Integration test

**VERIFICATION COMMANDS**:
```bash
# Run all tests
cd backend
pytest -v

# Run with coverage
pytest --cov=backend/app/services/usage_service --cov=backend/app/api/v1/usage --cov-report=term-missing --cov-report=html

# Check coverage percentage
pytest --cov=backend --cov-report=term | grep "TOTAL"
# MUST show: >= 85%

# View HTML coverage report
open htmlcov/index.html
# Verify: usage_service.py and usage.py have >= 85% coverage
```

---

#### 3.4 Security Checklist ⚠️ HIGH

**REQUIRED ACTIONS**:
- [x] Use parameterized queries (SQLAlchemy ORM - automatic)
- [x] Validate all input:
  - `duration_minutes >= 0`
  - `usage_type IN ('episode_generation', 'audio_processing', 'manual_adjustment')`
  - `estimated_minutes > 0` for quota check
  - `page >= 1`, `limit 1-100`
- [x] Add authentication checks:
  - `current_user: User = Depends(get_current_user)` on all user endpoints
  - Service API key or admin role for `/usage/record`
- [x] Add authorization checks:
  - Users can only see own usage data
  - Admin role required for `/admin/usage/summary`
  - Verify: `if current_user.user_id != user_id and current_user.role != "admin": raise HTTPException(403)`
- [x] No secrets in code (all in environment variables)
- [x] Run security scan: `bandit -r backend/app/`

**Security Test Cases**:
```python
async def test_get_usage_current_returns_403_for_other_user():
    """Test user cannot access another user's usage"""
    # Arrange
    user1 = create_user(email="user1@example.com")
    user2 = create_user(email="user2@example.com")

    # Act - user1 tries to access user2's usage via query parameter manipulation
    response = await client.get(
        f"/api/v1/usage/current?user_id={user2.user_id}",
        headers=get_auth_headers(user1)
    )

    # Assert
    assert response.status_code == 403
    assert "Forbidden" in response.json()["detail"]

async def test_record_usage_returns_403_for_non_admin():
    """Test non-admin cannot record usage"""
    # Arrange
    regular_user = create_user(role="user")

    # Act
    response = await client.post(
        "/api/v1/usage/record",
        json={"userId": 123, "usageType": "episode_generation", "durationMinutes": 15.0},
        headers=get_auth_headers(regular_user)
    )

    # Assert
    assert response.status_code == 403
```

**VERIFICATION COMMANDS**:
```bash
# Run security scan
cd backend
bandit -r app/services/usage_service.py app/api/v1/usage.py -ll

# Should show: No issues found (or only LOW severity)

# Search for SQL injection risks (should find NONE)
rg "f\".*SELECT|INSERT|UPDATE|DELETE" app/

# Search for hardcoded secrets (should find NONE)
rg "(api_key|password|secret|token).*=.*['\"]" app/ --iglob "!*.md"
```

---

### 4. Implementation Workflow

Follow this workflow step-by-step:

#### Step 1: Create Feature Branch
```bash
git checkout -b feature/F049-usage-tracking-quota
```

#### Step 2: Create Database Models (with TDD)

**2.1 Write Model Tests First**:
```python
# backend/tests/unit/models/test_user_tier.py

def test_user_tier_model_creation():
    """Test UserTier model can be created"""
    tier = UserTier(
        tier_name="Free",
        tier_slug="free",
        monthly_quota_minutes=30,
        price_usd_monthly=Decimal("0.00"),
        is_active=True
    )

    assert tier.tier_name == "Free"
    assert tier.monthly_quota_minutes == 30
    # Test fails - UserTier doesn't exist
```

**2.2 Create Models**:
```bash
# Create model files
touch backend/app/models/user_tier.py
touch backend/app/models/usage_tracking.py
```

**2.3 Implement Models**:
```python
# backend/app/models/user_tier.py

from sqlalchemy import Column, Integer, String, Numeric, Boolean, TIMESTAMP
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from app.core.database import Base

class UserTier(Base):
    """User subscription tier with quota limits"""

    __tablename__ = "user_tiers"

    tier_id = Column(Integer, primary_key=True, autoincrement=True)
    tier_name = Column(String(50), nullable=False, unique=True)
    tier_slug = Column(String(50), nullable=False, unique=True)
    monthly_quota_minutes = Column(Integer, nullable=False)
    price_usd_monthly = Column(Numeric(10, 2), nullable=False, default=0.00)
    max_podcasts = Column(Integer, nullable=True)
    max_concurrent_episodes = Column(Integer, nullable=False, default=1)
    priority_processing = Column(Boolean, nullable=False, default=False)
    features_json = Column(JSONB, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_date = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    updated_date = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())

    # Relationships
    users = relationship("User", back_populates="tier")

# Similarly implement UsageTracking model
```

**2.4 Run Model Tests**:
```bash
pytest backend/tests/unit/models/test_user_tier.py -v
# Should PASS
```

#### Step 3: Create Migration (TDD)

**3.1 Write Migration Test**:
```python
# backend/tests/integration/test_migration_f049.py

async def test_migration_upgrade_creates_tables():
    """Test migration creates user_tiers and usage_tracking tables"""
    # Act
    subprocess.run(["alembic", "upgrade", "head"], check=True)

    # Assert
    result = await db.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_name IN ('user_tiers', 'usage_tracking')"
    )
    tables = [row[0] for row in result]

    assert "user_tiers" in tables
    assert "usage_tracking" in tables
```

**3.2 Generate Migration**:
```bash
cd backend
alembic revision -m "F049: Add usage tracking and quota tables"
```

**3.3 Implement Migration** (copy SQL from design doc Section 2.1):
```python
# backend/alembic/versions/2025_11_10_1400_f049_*.py

def upgrade():
    # Copy ENTIRE upgrade SQL from design doc Section 2.1
    op.execute("""
        CREATE TABLE user_tiers (
            -- ... complete SQL here
        );
        -- ... rest of SQL
    """)

def downgrade():
    # Copy ENTIRE downgrade SQL from design doc Section 2.1
    op.execute("""
        DROP TRIGGER IF EXISTS trigger_user_tiers_updated_date ON user_tiers;
        -- ... rest of SQL
    """)
```

**3.4 Test Migration**:
```bash
alembic upgrade head  # Should succeed
alembic downgrade -1  # Should succeed
alembic upgrade head  # Should succeed again
```

#### Step 4: Create Services (TDD)

**4.1 Write Service Tests First** (see Section 5.1 of design doc for ALL test cases):
```python
# backend/tests/unit/services/test_usage_service.py

# Write ALL 15+ test cases from design doc Section 5.1
async def test_get_current_usage_calculates_correctly():
    # ... (example shown earlier)

async def test_check_quota_allows_generation_with_sufficient_quota():
    # ... (from design doc)

# ... write ALL remaining tests
```

**4.2 Create Service Files**:
```bash
touch backend/app/services/usage_service.py
touch backend/app/services/quota_service.py
```

**4.3 Implement Services** (following RED-GREEN-REFACTOR):
- Implement UsageService (all methods from design doc Section 8.1)
- Implement QuotaService (all methods from design doc Section 8.1)

**4.4 Run Service Tests**:
```bash
pytest backend/tests/unit/services/test_usage_service.py -v --cov=backend/app/services/usage_service.py
# All tests should PASS, coverage >= 85%
```

#### Step 5: Create Pydantic Schemas

**5.1 Create Schema Files**:
```bash
touch backend/app/schemas/usage.py
touch backend/app/schemas/tier.py
```

**5.2 Implement Schemas** (from design doc Section 3.1):
```python
# backend/app/schemas/usage.py

from pydantic import BaseModel, Field
from decimal import Decimal

class CurrentUsageResponse(BaseModel):
    userId: int = Field(..., alias="userId")
    tierName: str = Field(..., alias="tierName")
    quotaMinutes: int = Field(..., alias="quotaMinutes")
    usedMinutes: float = Field(..., alias="usedMinutes")
    remainingMinutes: float = Field(..., alias="remainingMinutes")
    usagePercentage: float = Field(..., alias="usagePercentage")
    quotaExceeded: bool = Field(..., alias="quotaExceeded")

    class Config:
        from_attributes = True
        populate_by_name = True

# Implement ALL schemas from design doc Section 3.1
```

#### Step 6: Create API Endpoints (TDD)

**6.1 Write API Tests First**:
```python
# backend/tests/unit/api/test_usage_endpoints.py

async def test_get_usage_current_returns_usage_for_authenticated_user():
    # ... (from design doc Section 5.1)

# Write ALL API test cases
```

**6.2 Create API Router Files**:
```bash
touch backend/app/api/v1/usage.py
touch backend/app/api/v1/tiers.py
```

**6.3 Implement API Endpoints** (from design doc Section 8.1):
```python
# backend/app/api/v1/usage.py

from fastapi import APIRouter, Depends, HTTPException, status
from app.services.usage_service import UsageService
from app.core.auth import get_current_user

router = APIRouter(prefix="/api/v1/usage", tags=["usage"])

@router.get("/current", response_model=CurrentUsageResponse)
async def get_current_usage(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get current user's usage and quota status"""
    # Implementation from design doc Section 8.1
    pass

# Implement ALL 5 endpoints
```

**6.4 Register Routers**:
```python
# backend/app/main.py

from app.api.v1 import usage, tiers

app.include_router(usage.router)
app.include_router(tiers.router)
```

**6.5 Run API Tests**:
```bash
pytest backend/tests/unit/api/test_usage_endpoints.py -v
# All tests should PASS
```

#### Step 7: Integrate Quota Check into Episode Generation

**7.1 Write Integration Test First**:
```python
# backend/tests/integration/test_episode_generation_quota.py

async def test_episode_generation_checks_quota_before_starting():
    """Test episode generation blocked when quota exceeded"""
    # Arrange
    user = create_user_with_quota_exceeded()

    # Act
    response = await client.post(
        "/api/v1/episodes/generate",
        json={"podcast_id": 123},
        headers=get_auth_headers(user)
    )

    # Assert
    assert response.status_code == 402  # Payment Required
    assert "quota_exceeded" in response.json()["detail"]["error"]
```

**7.2 Modify Episode Generation Endpoint**:
```python
# backend/app/api/v1/episodes.py

@router.post("/episodes/generate")
async def generate_episode(
    request: EpisodeGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate episode with quota check"""
    # Step 1: Check quota BEFORE generation
    usage_service = UsageService(db)
    quota_service = QuotaService(usage_service)

    # ... quota enforcement code from design doc Section 8.2
```

**7.3 Run Integration Tests**:
```bash
pytest backend/tests/integration/test_episode_generation_quota.py -v
# All tests should PASS
```

#### Step 8: Create Seed Data

**8.1 Create Seed File**:
```bash
touch database/seed/F049_usage_tiers_seed.sql
```

**8.2 Implement Seed SQL** (copy from design doc Section 4.1):
```sql
-- Copy ENTIRE seed SQL from design doc Section 4.1
INSERT INTO user_tiers (tier_name, tier_slug, ...)
VALUES
  ('Free', 'free', 30, 0.00, ...),
  -- ... all 3 tiers
ON CONFLICT (tier_slug) DO UPDATE ...
```

**8.3 Test Seed File**:
```bash
# Test seed file
psql -d podforger < database/seed/F049_usage_tiers_seed.sql

# Test idempotency (run again)
psql -d podforger < database/seed/F049_usage_tiers_seed.sql

# Verify data
psql -d podforger -c "SELECT * FROM user_tiers;"
```

#### Step 9: Update Documentation

**9.1 Update db_datamodel.md**:
```bash
# Edit docs/db_datamodel.md
# - Update table count in header (add 2)
# - Add user_tiers section
# - Add usage_tracking section
# - Update users section (add tier_id)
# Copy snippets from design doc Section 2.3
```

**9.2 Update api-design.md**:
```bash
# Edit docs/api-design.md
# - Add "Usage Tracking & Quota Endpoints" section
# - Document all 6 endpoints
# Copy snippets from design doc Section 3.3
```

**9.3 Update CLAUDE.md** (if needed):
```bash
# Edit CLAUDE.md
# - Add section on usage tracking patterns
# - Document quota enforcement approach
```

#### Step 10: Verify Coverage

**10.1 Run Full Test Suite**:
```bash
cd backend
pytest -v --cov=backend --cov-report=term-missing --cov-report=html

# Check overall coverage
pytest --cov=backend --cov-report=term | grep "TOTAL"
# MUST show: >= 85%

# Check specific files
pytest --cov=backend/app/services/usage_service --cov-report=term
# MUST show: >= 85%
```

**10.2 View Coverage Report**:
```bash
open htmlcov/index.html
# Review coverage for:
# - usage_service.py
# - quota_service.py
# - usage.py (API)
# - tiers.py (API)
```

#### Step 11: Run Linting & Type Checking

```bash
cd backend

# Run Ruff linter
ruff check app/services/usage_service.py app/api/v1/usage.py
# MUST show: No errors

# Run MyPy type checker
mypy app/services/usage_service.py app/api/v1/usage.py
# MUST show: No errors
```

#### Step 12: Run Security Scan

```bash
cd backend

# Run Bandit security scanner
bandit -r app/services/usage_service.py app/api/v1/usage.py -ll

# MUST show: No HIGH or CRITICAL issues
```

#### Step 13: Manual Testing

**13.1 Start Services**:
```bash
docker-compose up -d backend postgres
```

**13.2 Test API Endpoints**:
```bash
# Get JWT token
TOKEN=$(curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"password"}' \
  | jq -r '.access_token')

# Test GET /usage/current
curl -X GET http://localhost:8000/api/v1/usage/current \
  -H "Authorization: Bearer $TOKEN"
# Should return: 200 OK with usage data

# Test POST /usage/check-quota
curl -X POST http://localhost:8000/api/v1/usage/check-quota \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"estimatedMinutes": 15.0}'
# Should return: 200 OK with allowed flag

# Test GET /tiers
curl -X GET http://localhost:8000/api/v1/tiers
# Should return: 200 OK with tier list (no auth required)
```

**13.3 Test Quota Enforcement**:
```bash
# Generate episode (should succeed if under quota)
curl -X POST http://localhost:8000/api/v1/episodes/generate \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"podcast_id": 123}'

# Should return: 202 Accepted (if quota available)
# OR: 402 Payment Required (if quota exceeded)
```

#### Step 14: Commit Code

```bash
git add .
git commit -m "Implement F049: Usage Tracking and Quota Enforcement

- Add user_tiers and usage_tracking tables
- Add Alembic migration with upgrade/downgrade
- Add UsageService for tracking and calculating usage
- Add QuotaService for quota enforcement
- Add 6 API endpoints:
  * GET /usage/current
  * GET /usage/history
  * POST /usage/check-quota
  * POST /usage/record
  * GET /admin/usage/summary
  * GET /tiers
- Integrate quota check into episode generation
- Add seed data for Free, Pro, Enterprise tiers
- Update docs/db_datamodel.md (2 new tables)
- Update docs/api-design.md (6 new endpoints)
- Add 38 unit tests (100% pass rate)
- Add 5 integration tests
- Test coverage: 87%
- Security scan: Clean (bandit)
- Linting: Clean (ruff, mypy)

Design document: docs/design/DD-F049-Usage-Tracking-Quota.md"
```

---

### 5. Code Quality Standards

Follow PodForger coding guidelines from `CLAUDE.md`:

#### Python/Backend Standards
- **Type hints required**: All function parameters and return types
- **Async/await**: Use async functions for all I/O operations
- **Error handling**: Use try/except, raise specific exceptions (ValueError, HTTPException)
- **Logging**: Use structlog for all logging
- **Naming**: snake_case for functions/variables, PascalCase for classes
- **Docstrings**: Google-style docstrings for all public functions

**Example**:
```python
async def get_current_usage(
    self,
    user_id: int
) -> dict:
    """
    Get current month's usage for user.

    Args:
        user_id: User ID to get usage for

    Returns:
        Dict with quotaMinutes, usedMinutes, remainingMinutes, usagePercentage, quotaExceeded

    Raises:
        ValueError: If user has no tier assigned

    Example:
        >>> usage = await usage_service.get_current_usage(123)
        >>> print(usage["usedMinutes"])
        25.5
    """
    # Implementation with proper error handling
    try:
        # ... query logic
    except Exception as e:
        logger.error("failed_to_get_usage", user_id=user_id, error=str(e))
        raise
```

#### Pydantic Schema Standards
- **Field validation**: Use Field() with constraints
- **Aliases**: Use camelCase aliases for frontend compatibility
- **Config**: Enable from_attributes and populate_by_name

**Example**:
```python
from pydantic import BaseModel, Field, validator
from decimal import Decimal

class UsageRecordRequest(BaseModel):
    userId: int = Field(..., gt=0, description="User ID", alias="userId")
    durationMinutes: Decimal = Field(
        ...,
        ge=0,
        max_digits=10,
        decimal_places=2,
        description="Duration in minutes",
        alias="durationMinutes"
    )
    usageType: str = Field(..., description="Usage type", alias="usageType")

    @validator('usageType')
    def validate_usage_type(cls, v):
        valid_types = {'episode_generation', 'audio_processing', 'manual_adjustment'}
        if v not in valid_types:
            raise ValueError(f'usage_type must be one of {valid_types}')
        return v

    class Config:
        from_attributes = True
        populate_by_name = True
```

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests
- Write implementation before tests
- Commit broken code (tests failing)
- Leave TODO comments in production code
- Hardcode values that should be config (use database or env vars)
- Use string interpolation for SQL queries (SQL injection risk)
- Commit secrets or API keys
- Skip database migrations for schema changes
- Create endpoints without documenting in `docs/api-design.md`
- Modify database without updating `docs/db_datamodel.md`
- Use `print()` for logging (use structlog)
- Return 200 OK for errors (use appropriate status codes)
- Allow users to access other users' data without authorization check

---

### 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F049-implementation-report.md`

**Report Must Include**:
- **Summary**: What was implemented (1-2 paragraphs)
- **Files Created/Modified**: List of all files with brief description
- **Database Changes**:
  - Migration created: Yes/No
  - Tables added: user_tiers, usage_tracking
  - Seed data created: Yes/No
- **API Endpoints Added**: List all 6 endpoints
- **Test Coverage**: Achieved percentage (must be >= 85%)
- **Decisions Made**: Any implementation decisions or tradeoffs
- **Blockers Encountered**: Any issues faced during implementation
- **Deviations from Design**: Any changes from original design doc (if any)
- **Verification Results**:
  - All tests passing: Yes/No
  - Linting clean: Yes/No
  - Security scan clean: Yes/No
  - Migration tested: Yes/No

**Example Report**:
```markdown
# F049 Implementation Report

## Summary
Implemented comprehensive usage tracking and tier-based quota enforcement for PodForger.
Created two new database tables (user_tiers, usage_tracking), 6 API endpoints, and
integrated quota checking into episode generation workflow. All tests passing with 87%
coverage, security scan clean, linting clean.

## Files Created
- backend/app/models/user_tier.py (UserTier model)
- backend/app/models/usage_tracking.py (UsageTracking model)
- backend/app/services/usage_service.py (UsageService with 8 methods)
- backend/app/services/quota_service.py (QuotaService with 2 methods)
- backend/app/schemas/usage.py (7 Pydantic schemas)
- backend/app/schemas/tier.py (2 Pydantic schemas)
- backend/app/api/v1/usage.py (5 endpoints)
- backend/app/api/v1/tiers.py (1 endpoint)
- backend/alembic/versions/2025_11_10_1400_f049_usage_tracking_quota.py (migration)
- database/seed/F049_usage_tiers_seed.sql (seed data)
- backend/tests/unit/services/test_usage_service.py (18 tests)
- backend/tests/unit/api/test_usage_endpoints.py (12 tests)
- backend/tests/integration/test_usage_integration.py (5 tests)
- backend/tests/integration/test_episode_generation_quota.py (3 tests)

## Files Modified
- backend/app/models/user.py (added tier_id, billing_cycle_day, quota_reset_date)
- backend/app/api/v1/episodes.py (added quota check before generation)
- docs/db_datamodel.md (added 2 tables, updated users table)
- docs/api-design.md (added 6 endpoints)

## Database Changes
- ✅ Migration created: 2025_11_10_1400_f049_usage_tracking_quota.py
- ✅ Migration tested: upgrade/downgrade successful
- ✅ Tables added: user_tiers (12 fields, 5 indexes), usage_tracking (10 fields, 7 indexes)
- ✅ Seed data created: F049_usage_tiers_seed.sql (3 tiers seeded)
- ✅ Seed data tested: Idempotent (can run multiple times)

## API Endpoints Added
1. GET /api/v1/usage/current - Get current usage (200 OK)
2. GET /api/v1/usage/history - Get usage history (200 OK)
3. POST /api/v1/usage/check-quota - Check quota (200 OK)
4. POST /api/v1/usage/record - Record usage (201 Created)
5. GET /api/v1/admin/usage/summary - Admin summary (200 OK)
6. GET /api/v1/tiers - Get tiers (200 OK)

## Test Coverage
- **Overall Coverage**: 87% (target: 85%) ✅
- **Unit Tests**: 30 tests (100% pass rate) ✅
- **Integration Tests**: 8 tests (100% pass rate) ✅
- **Files Covered**:
  - usage_service.py: 91% coverage
  - quota_service.py: 88% coverage
  - usage.py (API): 85% coverage
  - tiers.py (API): 100% coverage

## Decisions Made
1. **Caching**: Implemented Redis caching for current usage (60s TTL) to reduce DB load
2. **Billing Month Calculation**: Used PostgreSQL function for consistency across services
3. **Quota Error Code**: Used 402 Payment Required for quota exceeded (not 403)
4. **Decimal Precision**: Used Decimal(10,2) for duration_minutes, Decimal(10,4) for cost_usd
5. **Service API Key**: Decided to require admin role for /usage/record instead of separate API key

## Blockers Encountered
- None. Implementation went smoothly.

## Deviations from Design
- None. Implemented exactly as designed.

## Verification Results
- ✅ All tests passing (38/38 tests, 100% pass rate)
- ✅ Linting clean (ruff check: no errors)
- ✅ Type checking clean (mypy: no errors)
- ✅ Security scan clean (bandit: no HIGH/CRITICAL issues)
- ✅ Migration tested (upgrade + downgrade successful)
- ✅ Seed data tested (idempotent)
- ✅ Manual testing completed (all 6 endpoints working)
- ✅ Performance tested (quota check: 45ms avg, target: < 100ms)
```

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - All implementation files (models, services, API, schemas)
   - All test files (unit, integration)
   - Database migration (upgrade + downgrade)
   - Seed data file (idempotent)

2. **Documentation Updates**:
   - Updated `docs/db_datamodel.md` (2 new tables, 1 modified table)
   - Updated `docs/api-design.md` (6 new endpoints)
   - Updated `CLAUDE.md` (if new patterns added)

3. **Implementation Report**:
   - File: `docs/reports/F049-implementation-report.md`
   - Documents what was built, decisions made, coverage achieved

4. **Verification Results**:
   - Test results: `pytest --cov` output (>= 85%)
   - Linting results: `ruff check` output (clean)
   - Type checking: `mypy` output (clean)
   - Security scan: `bandit` output (clean)
   - Migration test results (upgrade/downgrade successful)

---

### 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (100% pass rate)
✅ **Test coverage ≥ 85%** (verified with pytest --cov)
✅ **No linting errors** (ruff, mypy clean)
✅ **No security issues** (bandit clean)
✅ **Database migration works** (upgrade + downgrade successful)
✅ **Seed data works** (idempotent, creates 3 tiers)
✅ **API endpoints documented** (docs/api-design.md updated)
✅ **DB schema documented** (docs/db_datamodel.md updated)
✅ **Quota enforcement works** (episode generation blocked when quota exceeded)
✅ **Performance meets targets** (quota check < 100ms)
✅ **Implementation report complete** (docs/reports/F049-implementation-report.md)

---

### 10. If You Get Stuck

If you encounter blockers:

1. **Document the blocker** in implementation report
2. **Describe what you tried** to resolve it
3. **Ask specific questions** about the blocker
4. **Do not leave broken code** - ensure tests pass for what IS implemented
5. **Mark incomplete parts clearly** in the report

**Example Blocker Documentation**:
```markdown
## Blocker: SQL Function get_billing_month Not Working

**Issue**: The get_billing_month() SQL function returns incorrect dates for
users with billing_cycle_day > 28.

**What I Tried**:
1. Tested with billing_cycle_day = 31 → error: "day out of range"
2. Read PostgreSQL DATE_TRUNC documentation
3. Tested with INTERVAL arithmetic

**Question**: Should we cap billing_cycle_day to 28 (as in design doc constraint)
or handle month-end edge cases differently?

**Workaround**: Currently using billing_cycle_day constraint (1-28) which avoids issue.
```

---

## Summary

**Your Task**: Implement F049 Usage Tracking and Quota Enforcement following TDD (RED-GREEN-REFACTOR)

**Critical Requirements**:
- ✅ Tests before code (TDD mandatory)
- ✅ 85%+ test coverage
- ✅ Database migration + docs (db_datamodel.md)
- ✅ API documentation (api-design.md)
- ✅ Seed data (3 tiers: Free, Pro, Enterprise)
- ✅ Security best practices (authorization, input validation)
- ✅ Performance targets (< 100ms quota check)
- ✅ Implementation report

**Key Deliverables**:
1. Database: 2 new tables, migration, seed data
2. Services: UsageService (8 methods), QuotaService (2 methods)
3. API: 6 endpoints (usage tracking + quota)
4. Tests: 38+ tests (unit + integration)
5. Docs: db_datamodel.md, api-design.md updated
6. Report: implementation-report.md

**Success = All tests pass + All checklists complete + Coverage >= 85%**

Good luck! 🚀

---

**Prompt End**
