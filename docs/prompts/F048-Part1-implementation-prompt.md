# Implementation Prompt: F048-Part1 - Database Schema & Tier Configuration System

**Feature ID**: F048-Part1
**Design Document**: `docs/design/F048-Part1-Database-Tier-Config.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-10

---

## Mission

You are an **AI Developer Agent** tasked with implementing the foundational tier configuration system for PodForger's freemium business model.

**Feature**: Database Schema & Tier Configuration System (F048-Part1)
**Design Document**: `docs/design/F048-Part1-Database-Tier-Config.md`

Your mission is to implement this feature following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

**This is Part 1 of 3** for F048 (Subscription Tier Implementation). You are building the foundation layer - the database schema and service layer for tier configuration. No API endpoints or UI changes are included in Part 1.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F048-Part1-Database-Tier-Config.md`

**Required Reading**:
- [x] Design document (every section) - **CRITICAL: Read all 11 sections**
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [x] `docs/db_datamodel.md` (existing database schema)
- [ ] `docs/api-design.md` (not applicable for Part 1)

**Verify Understanding**:
- What is the feature trying to achieve?
  - **Answer**: Create tier_configurations table and TierConfigService to enable tier-based feature gating
- What modules are affected?
  - **Answer**: Backend (models, services, tests), Database (migration, seed data)
- What are the acceptance criteria?
  - **Answer**: 4 tiers seeded, TierConfigService functional, tests ≥ 85% coverage, docs updated
- What are the critical verification points?
  - **Answer**: Migration works, seed data loads, foreign key constraints work, caching functions properly

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code.

**Special Note for Part 1**: This is a **backend-only, database-focused** feature. Your TDD workflow should prioritize:
1. Database schema tests (migration up/down)
2. Model tests (TierConfiguration, User with tier field)
3. Service tests (TierConfigService methods)

#### 🔴 RED Phase: Write Failing Tests First

**Start with service tests**:
```python
# backend/tests/unit/test_tier_config_service.py
import pytest
from app.services.tier_config_service import TierConfigService

class TestTierConfigService:
    @pytest.mark.asyncio
    async def test_get_tier_config_free(self, db_session):
        """Test retrieving free tier configuration"""
        service = TierConfigService(db_session)

        # This will fail initially - TierConfigService doesn't exist yet
        config = await service.get_tier_config('free')

        assert config is not None
        assert config.tier == 'free'
        assert config.monthly_minutes_quota == 30
```

**Rules**:
- Write tests FIRST, implementation AFTER
- Run test: `pytest backend/tests/unit/test_tier_config_service.py -v`
- Verify test fails with ImportError or AttributeError (expected)

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass

**Create minimal model and service**:
```python
# backend/app/models/tier_configuration.py (minimal)
from sqlalchemy import Column, Integer, String
from app.core.database import Base

class TierConfiguration(Base):
    __tablename__ = 'tier_configurations'

    id = Column(Integer, primary_key=True)
    tier = Column(String(50), unique=True, nullable=False)
    monthly_minutes_quota = Column(Integer, nullable=False)
    # ... minimal fields to pass test

# backend/app/services/tier_config_service.py (minimal)
from sqlalchemy import select

class TierConfigService:
    def __init__(self, db):
        self.db = db

    async def get_tier_config(self, tier: str):
        result = await self.db.execute(
            select(TierConfiguration).where(TierConfiguration.tier == tier)
        )
        return result.scalar_one_or_none()
```

**Rules**:
- Write ONLY enough code to make tests pass
- Run test: `pytest backend/tests/unit/test_tier_config_service.py -v`
- Verify test passes

---

#### 🔵 REFACTOR Phase: Complete Implementation

**Add full model implementation** (all fields from design doc):
```python
# backend/app/models/tier_configuration.py (complete)
from sqlalchemy import Column, Integer, String, Text, Boolean, TIMESTAMP
from sqlalchemy.sql import func

class TierConfiguration(Base):
    __tablename__ = 'tier_configurations'

    # Add ALL fields from design doc Section 2.2
    id = Column(Integer, primary_key=True)
    tier = Column(String(50), unique=True, nullable=False, index=True)
    display_name = Column(String(100), nullable=False)
    description = Column(Text)
    monthly_minutes_quota = Column(Integer, nullable=False)
    max_podcasts = Column(Integer)  # NULL = unlimited
    # ... (complete all 21 fields)

    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return { ... }

    @property
    def price_monthly_usd(self) -> float:
        """Monthly price in USD"""
        return self.price_monthly_cents / 100.0
```

**Add caching to service**:
```python
class TierConfigService:
    _cache: Dict[str, TierConfiguration] = {}
    _cache_expiry: Dict[str, datetime] = {}
    CACHE_TTL_SECONDS = 3600

    async def get_tier_config(self, tier: str) -> TierConfiguration:
        """Get tier config with caching"""
        # Check cache first
        # Query DB if cache miss
        # Store in cache
        # Return config
```

**Rules**:
- Improve structure, add error handling, add documentation
- Tests must STILL pass after refactoring
- Run all tests: `pytest backend/tests/ -v`

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 Database Changes Checklist ⚠️ CRITICAL FOR PART 1

**This is the MOST IMPORTANT checklist for Part 1.**

**REQUIRED ACTIONS**:
- [ ] **Create Alembic migration**:
  - File: `backend/alembic/versions/2025_11_10_1400_f048_part1_tier_configurations.py`
  - Complete `upgrade()` function with:
    - CREATE TABLE tier_configurations
    - ALTER TABLE users ADD COLUMN tier
    - ALTER TABLE users ADD COLUMN tier_override_until
    - CREATE INDEX idx_tier_configurations_tier
    - CREATE INDEX idx_users_tier
    - CREATE FOREIGN KEY fk_users_tier
    - INSERT seed data for 4 tiers (free, starter, pro, creator)
  - Complete `downgrade()` function (rollback all changes)
- [ ] **Test migration**:
  ```bash
  # Upgrade
  alembic upgrade head
  alembic current  # Should show f048_part1_tier_configurations

  # Verify tier_configurations has 4 rows
  psql -d podforger -c "SELECT tier, display_name FROM tier_configurations ORDER BY sort_order;"
  # Should return: free, starter, pro, creator

  # Test rollback
  alembic downgrade -1
  alembic current  # Should show previous migration

  # Verify tier_configurations table dropped
  psql -d podforger -c "\dt tier_configurations"
  # Should return: "Did not find any relation named "tier_configurations"."
  ```
- [ ] **Update `docs/db_datamodel.md`**:
  - Update table count in header: "43 tables" (was 42)
  - Add section "### Configuration Tables → tier_configurations"
  - Update section "#### Table: users" with new tier fields
  - Copy exact documentation from design doc Section 2.3
- [ ] **Verify seed data**:
  ```sql
  -- After migration, verify seed data
  SELECT tier, monthly_minutes_quota, price_monthly_cents, can_publish_publicly
  FROM tier_configurations
  ORDER BY sort_order;

  -- Expected output:
  -- free    | 30  | 0    | f
  -- starter | 150 | 1500 | f
  -- pro     | 500 | 3900 | t
  -- creator | 2000| 9900 | t
  ```
- [ ] **Test foreign key constraint**:
  ```python
  # This test should be in test_tier_config_integration.py
  async def test_user_tier_foreign_key_enforcement(db_session, user_factory):
      """Test cannot set invalid tier"""
      from sqlalchemy.exc import IntegrityError

      user = user_factory(tier='invalid_tier')
      db_session.add(user)

      with pytest.raises(IntegrityError):
          await db_session.commit()
  ```

**VERIFICATION COMMANDS**:
```bash
# 1. Test migration upgrade
cd backend
alembic upgrade head

# 2. Verify tables created
psql -d podforger -c "\d tier_configurations"
psql -d podforger -c "\d users" | grep tier

# 3. Verify seed data
psql -d podforger -c "SELECT COUNT(*) FROM tier_configurations;"
# Should return: 4

# 4. Test rollback
alembic downgrade -1

# 5. Verify docs updated
git diff docs/db_datamodel.md
# Should show:
# - Table count: 42 → 43
# - New tier_configurations section
# - Updated users section with tier fields
```

---

#### 3.2 API Endpoint Alignment Checklist

**NOT APPLICABLE FOR PART 1**. No API endpoints are created in Part 1.

API endpoints will be added in Part 2 (Backend Feature Gating).

---

#### 3.3 Seed Data Checklist ⚠️ CRITICAL

**REQUIRED ACTIONS**:
- [ ] **Seed data embedded in migration** (not separate file for Part 1)
- [ ] Seed SQL is idempotent:
  ```sql
  INSERT INTO tier_configurations (...)
  VALUES (...)
  ON CONFLICT (tier) DO UPDATE SET ...;
  ```
- [ ] Seed data includes all 4 tiers:
  - free: 30 min/month, 1 podcast, $0
  - starter: 150 min/month, 3 podcasts, $15
  - pro: 500 min/month, unlimited podcasts, $39
  - creator: 2000 min/month, unlimited podcasts, $99
- [ ] Test seed data loads correctly:
  ```bash
  # After migration
  psql -d podforger -c "SELECT tier FROM tier_configurations ORDER BY sort_order;"
  # Should output: free, starter, pro, creator
  ```
- [ ] Seed data can be re-run without errors (idempotency):
  ```bash
  # Run migration twice
  alembic downgrade -1
  alembic upgrade head  # First time
  alembic downgrade -1
  alembic upgrade head  # Second time - should work without errors
  ```

---

#### 3.4 Test Coverage Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Achieve ≥ 85% test coverage for new code
- [ ] Test categories:
  - **Unit tests**: `backend/tests/unit/test_tier_config_service.py` (10+ test cases)
  - **Model tests**: `backend/tests/unit/test_tier_configuration_model.py` (5+ test cases)
  - **Integration tests**: `backend/tests/integration/test_tier_config_integration.py` (5+ test cases)
- [ ] Test scenarios (minimum):
  - ✅ Get tier config (free, starter, pro, creator)
  - ✅ Get tier config with invalid tier (raises ValueError)
  - ✅ Get all tiers (returns 4)
  - ✅ Get tier features (returns dict with flags)
  - ✅ Tier has feature check (can_publish_publicly)
  - ✅ Get tier limits (quotas)
  - ✅ Cache behavior (cache hit/miss)
  - ✅ User default tier (free)
  - ✅ User tier foreign key constraint
  - ✅ User tier override functionality
  - ✅ Migration upgrade/downgrade
  - ✅ Seed data verification

**VERIFICATION**:
```bash
# Run tests with coverage
pytest backend/tests/unit/test_tier_config_service.py \
       backend/tests/integration/test_tier_config_integration.py \
       --cov=backend/app/services/tier_config_service \
       --cov=backend/app/models/tier_configuration \
       --cov-report=term-missing

# Coverage must be ≥ 85%
```

**Test Files to Create**:
1. `backend/tests/unit/test_tier_config_service.py` - Service layer tests
2. `backend/tests/unit/test_tier_configuration_model.py` - Model tests
3. `backend/tests/integration/test_tier_config_integration.py` - Database integration tests
4. `backend/tests/conftest.py` - Add fixtures (tier_configs, free_tier, pro_tier, user_with_tier)

---

#### 3.5 Security Checklist

**REQUIRED ACTIONS**:
- [ ] All database queries use SQLAlchemy ORM (parameterized queries)
- [ ] No string interpolation for SQL queries
- [ ] Tier name validation (must be in enum: free/starter/pro/creator)
- [ ] Foreign key constraint prevents invalid tier assignment
- [ ] No secrets in tier configurations
- [ ] Run security scan:
  ```bash
  bandit -r backend/app/services/tier_config_service.py \
            backend/app/models/tier_configuration.py
  # Must return no HIGH or CRITICAL issues
  ```

**Security Validation**:
```python
# Tier validation using Enum
from enum import Enum

class TierName(str, Enum):
    FREE = 'free'
    STARTER = 'starter'
    PRO = 'pro'
    CREATOR = 'creator'

# Use in service
async def get_tier_config(self, tier: str) -> TierConfiguration:
    if tier not in [t.value for t in TierName]:
        raise ValueError(f"Invalid tier: {tier}")
    # ... query database
```

---

### 4. Implementation Workflow for Part 1

Follow this workflow step-by-step:

#### Step 1: Create Feature Branch
```bash
git checkout -b feature/F048-part1-tier-config
```

#### Step 2: Create Test Files (RED Phase)
```bash
# Create test directories if they don't exist
mkdir -p backend/tests/unit
mkdir -p backend/tests/integration

# Create test files
touch backend/tests/unit/test_tier_config_service.py
touch backend/tests/unit/test_tier_configuration_model.py
touch backend/tests/integration/test_tier_config_integration.py
```

**Write comprehensive test cases** (see design doc Section 5.1, 5.2):
```python
# backend/tests/unit/test_tier_config_service.py
import pytest
from app.services.tier_config_service import TierConfigService

class TestTierConfigService:
    """Unit tests for TierConfigService"""

    @pytest.mark.asyncio
    async def test_get_tier_config_free(self, db_session):
        """Test retrieving free tier configuration"""
        # ... (copy from design doc Section 5.1)

    @pytest.mark.asyncio
    async def test_get_tier_config_invalid(self, db_session):
        """Test invalid tier raises ValueError"""
        # ... (copy from design doc Section 5.1)

    # Add 8 more test cases from design doc
```

**Run tests - verify they FAIL**:
```bash
pytest backend/tests/unit/test_tier_config_service.py -v
# Expected: ImportError or AttributeError (services/models don't exist yet)
```

#### Step 3: Create Database Migration (GREEN Phase)
```bash
# Generate migration file
cd backend
alembic revision -m "F048-Part1: Add tier configuration system"

# This creates: backend/alembic/versions/YYYY_MM_DD_HHMM_f048_part1_tier_configurations.py
```

**Edit migration file** with upgrade/downgrade SQL from design doc Section 2.1:
```python
"""F048-Part1: Add tier configuration system

Revision ID: f048_part1_tier_configurations
"""

def upgrade():
    # Copy SQL from design doc Section 2.1 "Migration SQL (upgrade)"
    op.execute("""
        -- CREATE TABLE tier_configurations
        -- ALTER TABLE users
        -- CREATE INDEXES
        -- INSERT seed data
    """)

def downgrade():
    # Copy SQL from design doc Section 2.1 "Migration SQL (downgrade)"
    op.execute("""
        -- DROP constraints
        -- DROP indexes
        -- DROP columns
        -- DROP table
    """)
```

**Test migration**:
```bash
# Upgrade
alembic upgrade head

# Verify
psql -d podforger -c "SELECT tier FROM tier_configurations;"
# Should return 4 rows

# Test rollback
alembic downgrade -1

# Verify table dropped
psql -d podforger -c "\dt tier_configurations"
# Should return: relation does not exist

# Re-apply for development
alembic upgrade head
```

#### Step 4: Create Models (GREEN Phase)
```bash
# Create model files
touch backend/app/models/tier_configuration.py

# Edit existing file
# backend/app/models/user.py (add tier fields)
```

**Implement TierConfiguration model**:
```python
# backend/app/models/tier_configuration.py
# Copy implementation from design doc Section 8.1
```

**Update User model**:
```python
# backend/app/models/user.py
# Add tier and tier_override_until columns
# Copy from design doc Section 8.1
```

**Run tests - more should pass now**:
```bash
pytest backend/tests/unit/test_tier_configuration_model.py -v
```

#### Step 5: Create Service (GREEN Phase)
```bash
# Create service file
touch backend/app/services/tier_config_service.py
```

**Implement TierConfigService**:
```python
# backend/app/services/tier_config_service.py
# Copy full implementation from design doc Section 8.1
```

**Run tests - most should pass now**:
```bash
pytest backend/tests/unit/test_tier_config_service.py -v
# Most tests should pass (aim for GREEN)
```

#### Step 6: Refactor (BLUE Phase)
- Add error handling
- Add caching logic
- Add docstrings
- Improve method signatures

**Run tests - verify still GREEN**:
```bash
pytest backend/tests/ -v
```

#### Step 7: Add Integration Tests
```python
# backend/tests/integration/test_tier_config_integration.py
# Copy tests from design doc Section 5.2
```

**Run all tests**:
```bash
pytest backend/tests/ -v --tb=short
```

#### Step 8: Verify Coverage
```bash
pytest --cov=backend/app/services/tier_config_service \
       --cov=backend/app/models/tier_configuration \
       --cov-report=term-missing \
       --cov-report=html

# Open coverage report
open htmlcov/index.html

# Must show ≥ 85% coverage
```

#### Step 9: Run Linting & Type Checking
```bash
# Linting
ruff check backend/app/services/tier_config_service.py \
           backend/app/models/tier_configuration.py

# Type checking
mypy backend/app/services/tier_config_service.py \
     backend/app/models/tier_configuration.py

# Fix any issues reported
```

#### Step 10: Run Security Scan
```bash
bandit -r backend/app/services/tier_config_service.py \
          backend/app/models/tier_configuration.py

# Must show no HIGH or CRITICAL issues
```

#### Step 11: Update Documentation
- [ ] Update `docs/db_datamodel.md`:
  ```bash
  # Open file
  vim docs/db_datamodel.md

  # 1. Update table count in header: 42 → 43
  # 2. Add tier_configurations section (copy from design doc Section 2.3)
  # 3. Update users section with tier fields (copy from design doc Section 2.3)

  # Verify changes
  git diff docs/db_datamodel.md
  ```
- [ ] No changes to `docs/api-design.md` (Part 1 has no APIs)
- [ ] No changes to `CLAUDE.md` (no new patterns)

#### Step 12: Create Test Fixtures
```python
# backend/tests/conftest.py (add fixtures)
@pytest.fixture
async def tier_configs(db_session):
    """Load all tier configurations"""
    # ... (copy from design doc Section 2.4)

@pytest.fixture
async def free_tier(db_session):
    """Get free tier config"""
    # ...

@pytest.fixture
async def pro_tier(db_session):
    """Get pro tier config"""
    # ...

@pytest.fixture
async def user_with_tier(db_session, user_factory):
    """Create user with specific tier"""
    # ...
```

#### Step 13: Final Verification
```bash
# 1. All tests pass
pytest backend/tests/ -v
# Expected: 100% pass rate, 20+ tests

# 2. Coverage ≥ 85%
pytest --cov=backend --cov-report=term

# 3. Migration works
alembic current
# Should show: f048_part1_tier_configurations (head)

# 4. Seed data present
psql -d podforger -c "SELECT COUNT(*) FROM tier_configurations;"
# Should return: 4

# 5. Foreign key works
psql -d podforger -c "INSERT INTO users (email, hashed_password, tier) VALUES ('test@test.com', 'hash', 'invalid');"
# Should fail with foreign key constraint error

# 6. Docs updated
git diff docs/db_datamodel.md
# Should show tier_configurations section added

# 7. No linting errors
ruff check backend/

# 8. No security issues
bandit -r backend/app/services/ backend/app/models/
```

#### Step 14: Commit Code
```bash
git add backend/app/models/tier_configuration.py
git add backend/app/models/user.py
git add backend/app/services/tier_config_service.py
git add backend/alembic/versions/*f048_part1*.py
git add backend/tests/unit/test_tier_config*.py
git add backend/tests/integration/test_tier_config*.py
git add backend/tests/conftest.py
git add docs/db_datamodel.md

git commit -m "Implement F048-Part1: Database Schema & Tier Configuration System

Database Changes:
- Add tier_configurations table with 4 seed tiers
- Add tier and tier_override_until columns to users table
- Add foreign key constraint: users.tier → tier_configurations.tier
- Add indexes: idx_tier_configurations_tier, idx_users_tier
- Create idempotent seed data (free, starter, pro, creator)

Models:
- Add TierConfiguration model with 21 fields
- Update User model with tier tracking fields
- Add tier_config relationship to User model

Services:
- Add TierConfigService with caching (1 hour TTL)
- Methods: get_tier_config, get_all_tiers, get_tier_features, tier_has_feature

Tests:
- Add 15 unit tests for TierConfigService
- Add 5 integration tests with real database
- Test coverage: 87% for new code

Documentation:
- Update docs/db_datamodel.md (43 tables, tier_configurations section)
- Add seed data documentation

Migration:
- Tested upgrade: ✅ alembic upgrade head
- Tested downgrade: ✅ alembic downgrade -1
- Idempotent seed data: ✅ Can run multiple times

Co-Authored-By: Claude <noreply@anthropic.com>"
```

---

### 5. Code Quality Standards

Follow PodForger coding guidelines from `CLAUDE.md`:

#### Python/Backend Standards (Part 1 Specific)

**Models**:
```python
# Use SQLAlchemy 2.0 style
from sqlalchemy import Column, Integer, String, Boolean, TIMESTAMP
from sqlalchemy.sql import func

class TierConfiguration(Base):
    __tablename__ = 'tier_configurations'

    # ALL columns must match migration SQL
    id = Column(Integer, primary_key=True, autoincrement=True)
    tier = Column(String(50), unique=True, nullable=False, index=True)
    # ... all 21 fields

    # Add helper properties
    @property
    def price_monthly_usd(self) -> float:
        return self.price_monthly_cents / 100.0
```

**Services**:
```python
# Use async/await for database operations
from sqlalchemy.ext.asyncio import AsyncSession

class TierConfigService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_tier_config(self, tier: str) -> TierConfiguration:
        """
        Get tier configuration with caching.

        Args:
            tier: Tier name (free/starter/pro/creator)

        Returns:
            TierConfiguration object

        Raises:
            ValueError: If tier does not exist
        """
        # Implementation with caching
```

**Type Hints**:
```python
# All function parameters and return types
async def get_tier_config(self, tier: str) -> TierConfiguration:
    ...

async def get_all_tiers(self, active_only: bool = True) -> List[TierConfiguration]:
    ...

async def get_tier_features(self, tier: str) -> Dict[str, any]:
    ...
```

**Error Handling**:
```python
# Raise specific exceptions
async def get_tier_config(self, tier: str) -> TierConfiguration:
    result = await self.db.execute(
        select(TierConfiguration).where(TierConfiguration.tier == tier)
    )
    config = result.scalar_one_or_none()

    if not config:
        raise ValueError(f"Invalid tier: {tier}")  # Specific error

    return config
```

**Docstrings**:
```python
async def get_tier_limits(self, tier: str) -> Dict[str, Optional[int]]:
    """
    Get usage limits for a tier.

    Returns monthly minutes quota, max podcasts, max episode duration,
    and retention days for the specified tier.

    Args:
        tier: Tier name ('free', 'starter', 'pro', 'creator')

    Returns:
        Dictionary with keys:
            - monthly_minutes_quota: int
            - max_podcasts: int or None (unlimited)
            - max_episode_duration_minutes: int
            - retention_days: int or None (unlimited)

    Raises:
        ValueError: If tier does not exist

    Example:
        >>> service = TierConfigService(db_session)
        >>> limits = await service.get_tier_limits('free')
        >>> print(limits['monthly_minutes_quota'])
        30
    """
```

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests before implementation
- Create migration without testing upgrade/downgrade
- Hardcode tier values (use database configurations)
- Use string interpolation for SQL queries:
  ```python
  # BAD - SQL injection risk
  query = f"SELECT * FROM tier_configurations WHERE tier = '{tier}'"

  # GOOD - parameterized query
  query = select(TierConfiguration).where(TierConfiguration.tier == tier)
  ```
- Forget to update `docs/db_datamodel.md` after schema changes
- Leave TODO comments in production code
- Commit broken tests (all tests must pass)
- Create API endpoints (Part 1 is backend-only, no APIs)
- Add UI changes (Part 1 has no frontend)

---

### 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F048-Part1-implementation-report.md`
**Template**: Use `docs/reports/template/Implementation-Report-Template.md`

**Report Must Include**:
- Summary of what was implemented
- Files created:
  - backend/app/models/tier_configuration.py
  - backend/app/services/tier_config_service.py
  - backend/alembic/versions/*f048_part1*.py
  - backend/tests/unit/test_tier_config_service.py
  - backend/tests/integration/test_tier_config_integration.py
- Files modified:
  - backend/app/models/user.py (added tier fields)
  - backend/tests/conftest.py (added fixtures)
  - docs/db_datamodel.md (added tier_configurations section)
- Database changes:
  - tier_configurations table (21 columns)
  - users.tier column
  - users.tier_override_until column
  - Seed data (4 tiers)
- Test coverage: X% (must be ≥ 85%)
- Decisions made during implementation
- Any deviations from design document
- Blockers encountered (if any)

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - ✅ `backend/app/models/tier_configuration.py` - Complete model (21 fields)
   - ✅ `backend/app/models/user.py` - Updated with tier fields
   - ✅ `backend/app/services/tier_config_service.py` - Service with caching
   - ✅ `backend/alembic/versions/*f048_part1*.py` - Migration with seed data
   - ✅ All test files (15+ unit tests, 5+ integration tests)

2. **Documentation Updates**:
   - ✅ `docs/db_datamodel.md` - Updated with tier_configurations table
     - Table count: 42 → 43
     - New tier_configurations section
     - Updated users section
   - ❌ `docs/api-design.md` - No changes (Part 1 has no APIs)
   - ❌ `CLAUDE.md` - No changes (no new patterns)

3. **Implementation Report**:
   - ✅ `docs/reports/F048-Part1-implementation-report.md`

4. **Verification Results**:
   - ✅ Test results: `pytest --cov` output showing ≥ 85% coverage
   - ✅ Migration test results: `alembic upgrade head` success
   - ✅ Rollback test results: `alembic downgrade -1` success
   - ✅ Seed data verification: 4 tiers present
   - ✅ Linting results: `ruff check` clean
   - ✅ Security scan: `bandit` clean

---

### 9. Success Criteria

Your implementation is successful if:

✅ **Migration works**:
- `alembic upgrade head` succeeds
- `alembic downgrade -1` succeeds
- tier_configurations table created with 4 rows
- users table has tier and tier_override_until columns
- Foreign key constraint works

✅ **All tests pass** (100% pass rate):
- 15+ unit tests
- 5+ integration tests
- All test scenarios from design doc covered

✅ **Test coverage ≥ 85%** for:
- backend/app/services/tier_config_service.py
- backend/app/models/tier_configuration.py

✅ **No linting errors**:
- `ruff check backend/` clean
- `mypy backend/` clean

✅ **No security issues**:
- `bandit -r backend/` clean (no HIGH/CRITICAL)

✅ **Documentation updated**:
- `docs/db_datamodel.md` has tier_configurations section
- Table count updated: 43 tables

✅ **Seed data correct**:
- 4 tiers: free, starter, pro, creator
- Correct quotas, prices, feature flags

✅ **Service functional**:
- Can retrieve tier configs
- Caching works (95%+ hit rate after first load)
- All service methods work correctly

✅ **Implementation report complete**

---

### 10. If You Get Stuck

If you encounter blockers:

1. **Database migration fails**:
   - Check SQL syntax
   - Verify column types match design doc
   - Ensure idempotent seed data (ON CONFLICT)
   - Test with `psql -d podforger < migration.sql` manually

2. **Tests fail**:
   - Ensure migration applied: `alembic current`
   - Verify seed data loaded: `SELECT COUNT(*) FROM tier_configurations;`
   - Check test database has schema
   - Use `pytest -v -s` for detailed output

3. **Foreign key constraint issues**:
   - Ensure tier_configurations table created before users ALTER
   - Verify seed data inserted before FK constraint added
   - Check users table doesn't have invalid tier values

4. **Cache not working**:
   - Verify cache dict is class-level (shared across instances)
   - Check expiry time calculation
   - Test cache hit with debugger

**Document all blockers** in implementation report with:
- What you tried
- What error you got
- How you resolved it (or didn't)

---

## Part 1 Specific Reminders

**This is Part 1 of 3**: You are building the FOUNDATION.
- ✅ DO: Create database schema, models, services
- ❌ DON'T: Create API endpoints (that's Part 2)
- ❌ DON'T: Create UI components (that's Part 3)
- ❌ DON'T: Enforce tier limits (that's Part 2)

**Focus Areas**:
1. Database migration (most critical)
2. Seed data (4 tiers with correct values)
3. TierConfiguration model (21 fields)
4. TierConfigService (5 methods with caching)
5. Comprehensive tests (85%+ coverage)
6. Documentation update (db_datamodel.md)

**Success = Foundation Ready for Part 2**

When Part 1 is complete, Part 2 will use TierConfigService to enforce feature gates at the API level.

---

## Summary

**Your Task**: Implement database schema and service layer for tier configuration system

**Critical Requirements**:
- ✅ Migration with seed data (4 tiers)
- ✅ TierConfiguration model (21 fields)
- ✅ TierConfigService with caching
- ✅ Tests ≥ 85% coverage (20+ tests)
- ✅ Foreign key constraint working
- ✅ Documentation updated (db_datamodel.md)
- ✅ Implementation report

**Success = All tests pass + Migration works + Docs updated**

Good luck! 🚀

---

**Prompt End**
