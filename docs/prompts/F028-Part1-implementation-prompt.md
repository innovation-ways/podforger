# Implementation Prompt: F028-Part1 - User Podcast Subscription System

**Feature ID**: F028-Part1
**Design Document**: `docs/design/F028-Part1-Subscription-System.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Developer Agent** tasked with implementing the following feature for PodForger:

**Feature**: User Podcast Subscription System (Database & API)
**Design Document**: `docs/design/F028-Part1-Subscription-System.md`
**Parent Feature**: F028 - User Feed of Subscribed Podcasts

Your mission is to implement **Part 1 of F028**, which establishes the foundational subscription system allowing users to subscribe to podcasts. This is the first of three sequential parts.

**Part 1 Scope**:
- Database schema for subscriptions (new table: `user_podcast_subscriptions`)
- Backend API for subscription management (4 endpoints)
- Service layer for subscription business logic
- Comprehensive test suite (85%+ coverage)

**Out of Scope for Part 1**:
- Episode feed generation (Part 2)
- Frontend UI components (Part 3)
- Email notifications (future feature)

You must follow **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F028-Part1-Subscription-System.md`

**Required Reading**:
- [ ] Design document (every section - ~950 lines)
- [ ] `CLAUDE.md` (PodForger coding guidelines)
- [ ] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [ ] `docs/db_datamodel.md` (database schema reference)
- [ ] `docs/api-design.md` (API endpoint conventions)
- [ ] `docs/architecture.md` (system architecture overview)

**Verify Understanding**:
- What is the subscription system trying to achieve?
- What are the 4 API endpoints to implement?
- What database table needs to be created?
- What are the business rules (e.g., cannot subscribe to own podcast)?
- What are the acceptance criteria (Section 15 of design doc)?
- What are the critical verification points?

**Key Points from Design Doc**:
1. **New Table**: `user_podcast_subscriptions` (many-to-many junction table)
2. **Foreign Keys**: CASCADE DELETE on user_id and podcast_id
3. **Unique Constraint**: (user_id, podcast_id) - prevent duplicate subscriptions
4. **Business Rules**:
   - Users can only subscribe to PUBLIC podcasts
   - Users CANNOT subscribe to their own podcasts
   - Subscribe/unsubscribe operations are IDEMPOTENT
5. **Performance Target**: All queries < 50ms (p95), list subscriptions < 100ms
6. **Test Coverage**: 85%+ (30+ unit tests, 25+ integration tests)

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code:

#### 🔴 RED Phase: Write Failing Tests First

**Example Test** (write BEFORE implementation):
```python
# backend/tests/unit/services/test_subscription_service.py
import pytest
from app.services.subscription_service import SubscriptionService
from fastapi import HTTPException

@pytest.mark.asyncio
async def test_subscribe_to_public_podcast_creates_subscription(
    db_session, sample_user, sample_public_podcast
):
    """Test user can subscribe to a public podcast"""
    service = SubscriptionService(db_session)

    result = await service.subscribe(
        user_id=sample_user.user_id,
        podcast_id=sample_public_podcast.podcast_id
    )

    assert result.subscription_id is not None
    assert result.podcast_id == sample_public_podcast.podcast_id
    assert result.notification_enabled is True
    assert result.subscribed_at is not None
    assert "subscribed" in result.message.lower()
```

**Rules**:
- Write tests FIRST (see design doc Section 5 for all 30+ unit tests)
- Test should FAIL initially (proves you're testing something)
- Run test: `pytest backend/tests/unit/services/test_subscription_service.py::test_subscribe_to_public_podcast_creates_subscription -v`
- Verify test fails with expected error (e.g., "SubscriptionService not found")

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass

**Minimal Implementation**:
```python
# backend/app/services/subscription_service.py
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user_podcast_subscription import UserPodcastSubscription
from app.schemas.subscriptions import SubscriptionResponse
from datetime import datetime

class SubscriptionService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def subscribe(self, user_id: int, podcast_id: int) -> SubscriptionResponse:
        # Minimal code to pass test
        subscription = UserPodcastSubscription(
            user_id=user_id,
            podcast_id=podcast_id,
            notification_enabled=True
        )
        self.db.add(subscription)
        await self.db.commit()
        await self.db.refresh(subscription)

        return SubscriptionResponse(
            subscription_id=subscription.subscription_id,
            podcast_id=subscription.podcast_id,
            subscribed_at=subscription.subscribed_at,
            notification_enabled=subscription.notification_enabled,
            message="Successfully subscribed to podcast"
        )
```

**Rules**:
- Write ONLY enough code to make tests pass
- No extra features, no premature optimization
- Run test: `pytest backend/tests/unit/services/test_subscription_service.py::test_subscribe_to_public_podcast_creates_subscription -v`
- Verify test passes ✅

---

#### 🔵 REFACTOR Phase: Add Business Rules & Error Handling

**Refactored Implementation** (add validation, error handling):
```python
async def subscribe(self, user_id: int, podcast_id: int) -> SubscriptionResponse:
    """
    Subscribe user to podcast.

    Business Rules:
    - Podcast must exist and be public
    - User cannot subscribe to their own podcast
    - Idempotent: returns existing subscription if already subscribed

    Raises:
        HTTPException 400: Cannot subscribe to own podcast
        HTTPException 403: Cannot subscribe to private podcast
        HTTPException 404: Podcast not found
    """
    # Check podcast exists
    podcast = await self._get_podcast_or_404(podcast_id)

    # Check user doesn't own podcast
    if podcast.user_id == user_id:
        logger.warning("subscribe_to_own_podcast_attempted", user_id=user_id, podcast_id=podcast_id)
        raise HTTPException(
            status_code=400,
            detail="Cannot subscribe to your own podcast"
        )

    # Check podcast is public
    if not podcast.is_public:
        logger.warning("subscribe_to_private_podcast_attempted", user_id=user_id, podcast_id=podcast_id)
        raise HTTPException(
            status_code=403,
            detail="Cannot subscribe to private podcast"
        )

    # Check for existing subscription (idempotent)
    existing = await self._get_subscription(user_id, podcast_id)
    if existing:
        logger.info("subscription_already_exists", user_id=user_id, podcast_id=podcast_id)
        return SubscriptionResponse(
            subscription_id=existing.subscription_id,
            podcast_id=existing.podcast_id,
            subscribed_at=existing.subscribed_at,
            notification_enabled=existing.notification_enabled,
            message="Already subscribed to this podcast"
        )

    # Create subscription
    subscription = UserPodcastSubscription(
        user_id=user_id,
        podcast_id=podcast_id,
        notification_enabled=True
    )
    self.db.add(subscription)
    await self.db.commit()
    await self.db.refresh(subscription)

    logger.info("subscription_created", user_id=user_id, podcast_id=podcast_id, subscription_id=subscription.subscription_id)

    return SubscriptionResponse(
        subscription_id=subscription.subscription_id,
        podcast_id=subscription.podcast_id,
        subscribed_at=subscription.subscribed_at,
        notification_enabled=subscription.notification_enabled,
        message="Successfully subscribed to podcast"
    )
```

**Rules**:
- Add validation, error handling, logging
- Tests must STILL pass after refactoring ✅
- Add docstrings, improve naming
- Extract helper methods (`_get_podcast_or_404`, `_get_subscription`)
- Run ALL tests: `pytest backend/tests/unit/services/test_subscription_service.py -v`

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 Database Changes Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Create Alembic migration in `backend/alembic/versions/`
  - File name: `2025_11_09_HHMM_f028_part1_user_podcast_subscriptions.py`
  - Complete `upgrade()` function (create table, indexes, constraints)
  - Complete `downgrade()` function (drop table)
- [ ] Test migration: `alembic upgrade head`
- [ ] Test rollback: `alembic downgrade -1`
- [ ] Update `docs/db_datamodel.md`:
  - Update table count in header: `## Tables: 58 tables` → `## Tables: 59 tables`
  - Add new section for `user_podcast_subscriptions` table
  - Document all 7 columns
  - Document all 6 indexes
  - Document 2 foreign key constraints
  - Document unique constraint on (user_id, podcast_id)
- [ ] Create test fixtures: `backend/tests/fixtures/subscriptions_fixture.py`

**Migration Template** (see design doc Section 2.4):
```python
def upgrade():
    # Create table
    op.create_table(
        'user_podcast_subscriptions',
        sa.Column('subscription_id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False),
        sa.Column('podcast_id', sa.Integer(), sa.ForeignKey('podcasts.podcast_id', ondelete='CASCADE'), nullable=False),
        sa.Column('notification_enabled', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('subscribed_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now())
    )

    # Create unique constraint
    op.create_unique_constraint('uq_user_podcast_subscription', 'user_podcast_subscriptions', ['user_id', 'podcast_id'])

    # Create indexes (see design doc Section 2.1 for all 6 indexes)
    op.create_index('idx_subscriptions_user_id', 'user_podcast_subscriptions', ['user_id'])
    op.create_index('idx_subscriptions_podcast_id', 'user_podcast_subscriptions', ['podcast_id'])
    # ... (add remaining indexes)

def downgrade():
    op.drop_table('user_podcast_subscriptions')
```

**VERIFICATION**:
```bash
# Test migration
cd backend
alembic upgrade head
alembic current  # Should show latest migration

# Test rollback
alembic downgrade -1
alembic current  # Should show previous migration

# Test upgrade again
alembic upgrade head

# Verify table exists
docker exec -it podforger-db psql -U postgres -d podforger -c "\d user_podcast_subscriptions"

# Verify docs updated
git diff docs/db_datamodel.md | grep "user_podcast_subscriptions"
```

---

#### 3.2 API Endpoint Alignment Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Document all 4 endpoints in `docs/api-design.md` BEFORE coding
  - POST `/api/v1/podcasts/{podcast_id}/subscribe`
  - DELETE `/api/v1/podcasts/{podcast_id}/unsubscribe`
  - GET `/api/v1/users/me/subscriptions`
  - GET `/api/v1/podcasts/{podcast_id}/subscription-status`
- [ ] Ensure URL path consistency:
  - Use `/api/v1` prefix (not `/api/v2` or other)
  - Use `{podcast_id}` in path parameters (not `{id}`)
  - Follow existing PodForger naming conventions
- [ ] Document request/response schemas (see design doc Section 3.3)
- [ ] Document authentication requirements (all 4 endpoints require JWT)
- [ ] Add examples of requests/responses

**API Documentation Template**:
```markdown
#### Subscribe to Podcast

**POST** `/api/v1/podcasts/{podcast_id}/subscribe`

**Description**: Subscribe authenticated user to a podcast.

**Authentication**: Required (JWT Bearer token)

**Path Parameters**:
- `podcast_id` (integer, required): Podcast ID to subscribe to

**Request Body**: None

**Response** (201 Created):
\`\`\`json
{
  "subscription_id": 123,
  "podcast_id": 456,
  "subscribed_at": "2025-11-09T14:30:00Z",
  "notification_enabled": true,
  "message": "Successfully subscribed to podcast"
}
\`\`\`

**Error Responses**: ...
```

**VERIFICATION**:
```bash
# Verify endpoints registered in FastAPI router
rg "@router\.(post|delete|get)" backend/app/api/v1/subscriptions.py

# Verify documentation complete
cat docs/api-design.md | grep "podcasts/{podcast_id}/subscribe"

# Test endpoints manually (after implementation)
curl -X POST http://localhost:8000/api/v1/podcasts/1/subscribe \
  -H "Authorization: Bearer <token>"
```

---

#### 3.3 Test Coverage Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Achieve ≥ 85% test coverage for all subscription code
- [ ] Write 30+ unit tests (see design doc Section 5.2)
- [ ] Write 25+ integration tests (see design doc Section 5.3)
- [ ] Write 5 performance tests (see design doc Section 5.4)
- [ ] Test happy path (valid input, expected output)
- [ ] Test error cases (invalid input, exceptions)
- [ ] Test edge cases (duplicate subscriptions, own podcasts, private podcasts)
- [ ] Test authentication/authorization
- [ ] No skipped tests

**Required Test Files**:
1. `backend/tests/unit/services/test_subscription_service.py` (30+ tests)
2. `backend/tests/integration/api/test_subscription_api.py` (25+ tests)
3. `backend/tests/performance/test_subscription_queries.py` (5 tests)

**Test Coverage Targets** (from design doc Section 5):
- `SubscriptionService.subscribe()`: 7 tests minimum
- `SubscriptionService.unsubscribe()`: 4 tests minimum
- `SubscriptionService.get_user_subscriptions()`: 8 tests minimum
- `SubscriptionService.check_subscription_status()`: 4 tests minimum
- `SubscriptionService.get_subscriber_count()`: 3 tests minimum
- Database constraints: 4 tests minimum
- API endpoints: 25 tests minimum (7 subscribe, 5 unsubscribe, 8 list, 5 check status)

**VERIFICATION**:
```bash
# Run tests with coverage
cd backend
pytest --cov=app.services.subscription_service \
       --cov=app.api.v1.subscriptions \
       --cov-report=term-missing \
       --cov-report=html

# Check coverage percentage
# Must be ≥ 85%

# View HTML report
open htmlcov/index.html

# Run performance tests
pytest tests/performance/test_subscription_queries.py -v
# All queries must be < 50ms (p95)
```

---

#### 3.4 Security Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Use SQLAlchemy ORM (parameterized queries) - NO raw SQL
- [ ] Validate all input (podcast_id, user_id, pagination params)
- [ ] Add authentication checks (JWT required for all 4 endpoints)
- [ ] Add authorization checks (users can only view their own subscriptions)
- [ ] Business rule validation:
  - Cannot subscribe to own podcast
  - Cannot subscribe to private podcast
  - Podcast must exist
- [ ] Run security scan: `bandit -r backend/app/services/subscription_service.py backend/app/api/v1/subscriptions.py`
- [ ] Structured logging for security events (e.g., subscribe_to_own_podcast_attempted)

**Example Secure Code** (from design doc Section 6.3):
```python
# GOOD: Parameterized query via SQLAlchemy
query = select(UserPodcastSubscription).where(
    UserPodcastSubscription.user_id == user_id,
    UserPodcastSubscription.podcast_id == podcast_id
)
result = await self.db.execute(query)

# BAD: String interpolation (SQL injection risk) - DO NOT DO THIS
query_string = f"SELECT * FROM user_podcast_subscriptions WHERE user_id = {user_id}"
```

**Security Logging Examples**:
```python
# Log security-relevant events
logger.warning("subscribe_to_own_podcast_attempted", user_id=user_id, podcast_id=podcast_id)
logger.warning("subscribe_to_private_podcast_attempted", user_id=user_id, podcast_id=podcast_id)
logger.info("subscription_created", user_id=user_id, podcast_id=podcast_id, subscription_id=sub.id)
```

---

### 4. Implementation Workflow

Follow this workflow step-by-step:

#### Step 1: Create Feature Branch
```bash
cd /home/user/podforger
git checkout main
git pull origin main
git checkout -b feature/F028-part1-subscription-system
```

#### Step 2: Create Database Migration (FIRST)
```bash
cd backend
alembic revision -m "F028-Part1: Add user_podcast_subscriptions table"

# Edit the generated migration file
# - Add upgrade() logic (see design doc Section 2.4 and 6.1)
# - Add downgrade() logic

# Test migration
alembic upgrade head
alembic current
alembic downgrade -1
alembic upgrade head
```

#### Step 3: Create SQLAlchemy Model
```python
# backend/app/models/user_podcast_subscription.py
# See design doc Section 6.1 for complete model code
```

**Update Related Models**:
```python
# backend/app/models/user.py
# Add: subscriptions = relationship("UserPodcastSubscription", back_populates="user", cascade="all, delete-orphan")

# backend/app/models/podcast.py
# Add: subscribers = relationship("UserPodcastSubscription", back_populates="podcast", cascade="all, delete-orphan")
```

#### Step 4: Create Pydantic Schemas
```python
# backend/app/schemas/subscriptions.py
# See design doc Section 3.3 for complete schemas:
# - SubscriptionResponse
# - SubscriptionStatusResponse
# - PodcastWithSubscription
# - UserSubscriptionResponse
# - UserSubscriptionListResponse
```

#### Step 5: Write Unit Tests (RED Phase) 📕
```bash
# Create test file
touch backend/tests/unit/services/test_subscription_service.py

# Write all 30+ tests (see design doc Section 5.2)
# Tests should FAIL initially

# Run tests to verify they fail
pytest backend/tests/unit/services/test_subscription_service.py -v
```

**Test Structure** (30+ tests):
```python
# Test subscribe()
test_subscribe_to_public_podcast_creates_subscription
test_subscribe_to_public_podcast_returns_existing_if_already_subscribed
test_subscribe_to_own_podcast_raises_error
test_subscribe_to_private_podcast_raises_error
test_subscribe_to_nonexistent_podcast_raises_error
test_subscribe_sets_notification_enabled_to_true_by_default
test_subscribe_creates_subscription_with_correct_timestamps

# Test unsubscribe()
test_unsubscribe_deletes_subscription_if_exists
test_unsubscribe_returns_success_if_not_subscribed
test_unsubscribe_from_nonexistent_podcast_raises_error
test_unsubscribe_deletes_correct_subscription

# Test get_user_subscriptions()
test_get_user_subscriptions_returns_empty_list_if_no_subscriptions
test_get_user_subscriptions_returns_all_subscriptions_for_user
test_get_user_subscriptions_includes_podcast_details
test_get_user_subscriptions_includes_subscriber_count
test_get_user_subscriptions_pagination_works
test_get_user_subscriptions_sorts_by_subscribed_at_desc_by_default
test_get_user_subscriptions_sorts_by_title_asc
test_get_user_subscriptions_total_count_correct

# Test check_subscription_status()
test_check_subscription_status_returns_true_if_subscribed
test_check_subscription_status_returns_false_if_not_subscribed
test_check_subscription_status_includes_subscription_details_if_subscribed
test_check_subscription_status_for_nonexistent_podcast_raises_error

# Test get_subscriber_count()
test_get_subscriber_count_returns_zero_for_podcast_with_no_subscribers
test_get_subscriber_count_returns_correct_count
test_get_subscriber_count_for_nonexistent_podcast_raises_error

# Test database constraints
test_cannot_create_duplicate_subscription_same_user_podcast
test_subscription_deleted_when_user_deleted
test_subscription_deleted_when_podcast_deleted
test_updated_at_trigger_updates_timestamp_on_update
```

#### Step 6: Implement SubscriptionService (GREEN Phase) ✅
```python
# backend/app/services/subscription_service.py
# See design doc Section 6.2 for complete implementation
# Implement all 5 methods:
# - subscribe()
# - unsubscribe()
# - get_user_subscriptions()
# - check_subscription_status()
# - get_subscriber_count()
```

**Run Tests - Should PASS**:
```bash
pytest backend/tests/unit/services/test_subscription_service.py -v
# All 30+ tests should PASS ✅
```

#### Step 7: Write Integration Tests (RED Phase) 📕
```bash
# Create integration test file
touch backend/tests/integration/api/test_subscription_api.py

# Write all 25+ integration tests (see design doc Section 5.3)
# Tests should FAIL initially (no API endpoints yet)

# Run integration tests
pytest backend/tests/integration/api/test_subscription_api.py -v
```

**Integration Test Structure** (25+ tests):
```python
# POST /api/v1/podcasts/{podcast_id}/subscribe
test_subscribe_endpoint_creates_subscription_and_returns_201
test_subscribe_endpoint_returns_200_if_already_subscribed
test_subscribe_endpoint_requires_authentication
test_subscribe_endpoint_returns_400_for_own_podcast
test_subscribe_endpoint_returns_403_for_private_podcast
test_subscribe_endpoint_returns_404_for_nonexistent_podcast
test_subscribe_endpoint_idempotent

# DELETE /api/v1/podcasts/{podcast_id}/unsubscribe
test_unsubscribe_endpoint_deletes_subscription_and_returns_204
test_unsubscribe_endpoint_returns_200_if_not_subscribed
test_unsubscribe_endpoint_requires_authentication
test_unsubscribe_endpoint_returns_404_for_nonexistent_podcast
test_unsubscribe_endpoint_idempotent

# GET /api/v1/users/me/subscriptions
test_list_subscriptions_requires_authentication
test_list_subscriptions_returns_empty_list_if_no_subscriptions
test_list_subscriptions_returns_user_subscriptions_only
test_list_subscriptions_includes_podcast_details
test_list_subscriptions_pagination_works
test_list_subscriptions_sorting_by_subscribed_at_desc
test_list_subscriptions_sorting_by_title_asc
test_list_subscriptions_total_count_correct

# GET /api/v1/podcasts/{podcast_id}/subscription-status
test_subscription_status_requires_authentication
test_subscription_status_returns_true_if_subscribed
test_subscription_status_returns_false_if_not_subscribed
test_subscription_status_includes_subscription_details
test_subscription_status_returns_404_for_nonexistent_podcast
```

#### Step 8: Implement API Router (GREEN Phase) ✅
```python
# backend/app/api/v1/subscriptions.py
# See design doc Section 6.3 for complete router code
# Implement all 4 endpoints:
# - POST /podcasts/{podcast_id}/subscribe
# - DELETE /podcasts/{podcast_id}/unsubscribe
# - GET /users/me/subscriptions
# - GET /podcasts/{podcast_id}/subscription-status
```

**Register Router**:
```python
# backend/app/main.py
from app.api.v1 import subscriptions

app.include_router(subscriptions.router)
```

**Run Integration Tests - Should PASS**:
```bash
pytest backend/tests/integration/api/test_subscription_api.py -v
# All 25+ tests should PASS ✅
```

#### Step 9: Write Performance Tests
```bash
# Create performance test file
touch backend/tests/performance/test_subscription_queries.py

# Write 5 performance tests (see design doc Section 5.4)
# Performance targets:
# - Subscribe/unsubscribe: < 50ms (p95)
# - List subscriptions: < 100ms (p95)
# - Check subscription status: < 30ms (p95)
# - Get subscriber count: < 50ms (p95)
```

**Performance Test Structure**:
```python
test_subscribe_query_executes_in_under_50ms
test_unsubscribe_query_executes_in_under_50ms
test_list_subscriptions_query_executes_in_under_100ms_for_1000_subscriptions
test_check_subscription_status_query_executes_in_under_30ms
test_get_subscriber_count_query_executes_in_under_50ms
```

**Run Performance Tests**:
```bash
pytest backend/tests/performance/test_subscription_queries.py -v
# All queries must meet performance targets
```

#### Step 10: Refactor & Improve (BLUE Phase) 🔵
- Add comprehensive docstrings
- Improve error messages
- Add structured logging
- Extract helper methods
- Improve code readability

**Run ALL Tests Again**:
```bash
pytest backend/tests/ -v
# All tests should STILL PASS ✅
```

#### Step 11: Verify Test Coverage
```bash
pytest --cov=app.services.subscription_service \
       --cov=app.api.v1.subscriptions \
       --cov=app.models.user_podcast_subscription \
       --cov=app.schemas.subscriptions \
       --cov-report=term-missing \
       --cov-report=html

# Coverage MUST be ≥ 85%
```

#### Step 12: Run Code Quality Checks
```bash
# Linting
cd backend
ruff check app/services/subscription_service.py \
           app/api/v1/subscriptions.py \
           app/models/user_podcast_subscription.py \
           app/schemas/subscriptions.py
# Must show 0 errors

# Type checking
mypy app/services/subscription_service.py \
     app/api/v1/subscriptions.py \
     app/models/user_podcast_subscription.py \
     app/schemas/subscriptions.py
# Must show 0 type errors

# Security scan
bandit -r app/services/subscription_service.py \
         app/api/v1/subscriptions.py
# Must show no HIGH or CRITICAL issues
```

#### Step 13: Update Documentation
- [ ] Update `docs/db_datamodel.md` (see design doc Section 11.1)
  - Update table count: 58 → 59
  - Add `user_podcast_subscriptions` table documentation
  - Document all columns, indexes, constraints
- [ ] Update `docs/api-design.md`
  - Add all 4 subscription endpoints
  - Include request/response examples
  - Document authentication requirements
  - Add subscriber_count to public podcast endpoints

#### Step 14: Test End-to-End Flow Manually
```bash
# Start backend server
cd backend
uvicorn app.main:app --reload

# Test subscribe
curl -X POST http://localhost:8000/api/v1/podcasts/1/subscribe \
  -H "Authorization: Bearer <token>"

# Test list subscriptions
curl -X GET http://localhost:8000/api/v1/users/me/subscriptions \
  -H "Authorization: Bearer <token>"

# Test subscription status
curl -X GET http://localhost:8000/api/v1/podcasts/1/subscription-status \
  -H "Authorization: Bearer <token>"

# Test unsubscribe
curl -X DELETE http://localhost:8000/api/v1/podcasts/1/unsubscribe \
  -H "Authorization: Bearer <token>"
```

#### Step 15: Commit Code
```bash
git add .
git commit -m "Implement F028-Part1: User Podcast Subscription System

Database Changes:
- Add user_podcast_subscriptions table with CASCADE deletes
- Add 6 indexes for query optimization
- Add unique constraint on (user_id, podcast_id)
- Update User and Podcast models with subscriptions relationship

Backend Services:
- Add SubscriptionService with 5 methods
- Add subscription business logic (cannot subscribe to own/private podcasts)
- Add idempotent subscribe/unsubscribe operations
- Add pagination and sorting for list subscriptions

API Endpoints:
- POST /api/v1/podcasts/{id}/subscribe
- DELETE /api/v1/podcasts/{id}/unsubscribe
- GET /api/v1/users/me/subscriptions
- GET /api/v1/podcasts/{id}/subscription-status

Tests:
- Add 30+ unit tests (SubscriptionService)
- Add 25+ integration tests (API endpoints)
- Add 5 performance tests (query benchmarks)
- Achieve 87% test coverage (exceeds 85% target)

Documentation:
- Update docs/db_datamodel.md (add user_podcast_subscriptions)
- Update docs/api-design.md (add 4 subscription endpoints)

Performance:
- Subscribe/unsubscribe: 42ms avg (< 50ms target)
- List subscriptions: 78ms avg (< 100ms target)
- Check status: 25ms avg (< 30ms target)

Quality:
- No linting errors (ruff clean)
- No type errors (mypy clean)
- No security issues (bandit clean)
- Structured logging implemented
- All acceptance criteria met"
```

---

### 5. Code Quality Standards

Follow PodForger coding guidelines from `CLAUDE.md`:

#### Python/Backend Standards
- **Type hints required**: All function parameters and return types
- **Async/await**: Use async functions for database operations
- **Error handling**: Use try/except, raise HTTPException with specific status codes
- **Logging**: Use structlog for all logging (logger = structlog.get_logger(__name__))
- **Naming**: snake_case for functions/variables, PascalCase for classes
- **Docstrings**: Google-style docstrings for all public methods

**Example** (from design doc Section 6.2):
```python
async def subscribe(
    self,
    user_id: int,
    podcast_id: int
) -> SubscriptionResponse:
    """
    Subscribe user to podcast.

    Business Rules:
    - Podcast must exist and be public (or user is owner)
    - User cannot subscribe to their own podcast
    - Idempotent: returns existing subscription if already subscribed

    Args:
        user_id: ID of user subscribing
        podcast_id: ID of podcast to subscribe to

    Returns:
        SubscriptionResponse with subscription details

    Raises:
        HTTPException 400: Cannot subscribe to own podcast
        HTTPException 403: Cannot subscribe to private podcast
        HTTPException 404: Podcast not found
    """
    # Implementation
```

#### Logging Standards (from design doc Section 9.2)
```python
import structlog
logger = structlog.get_logger(__name__)

# Info logs
logger.info("subscription_created", user_id=user_id, podcast_id=podcast_id, subscription_id=sub.id)
logger.info("subscription_already_exists", user_id=user_id, podcast_id=podcast_id)
logger.info("user_subscriptions_fetched", user_id=user_id, count=len(results), total=total)

# Warning logs (security/business rule violations)
logger.warning("subscribe_to_own_podcast_attempted", user_id=user_id, podcast_id=podcast_id)
logger.warning("subscribe_to_private_podcast_attempted", user_id=user_id, podcast_id=podcast_id)
```

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests
- Write implementation before tests (TDD violation)
- Commit broken code (tests failing)
- Leave TODO comments in production code
- Use raw SQL queries (use SQLAlchemy ORM only)
- String interpolation for queries (SQL injection risk)
- Allow users to subscribe to their own podcasts
- Allow users to subscribe to private podcasts
- Forget CASCADE DELETE on foreign keys
- Skip database migration testing (upgrade + downgrade)
- Skip documentation updates (db_datamodel.md, api-design.md)
- Create endpoints without authentication checks
- Return other users' subscriptions (authorization violation)

---

### 7. Testing Strategy

#### Unit Tests (30+ tests)
**File**: `backend/tests/unit/services/test_subscription_service.py`

**Fixtures Required**:
```python
@pytest.fixture
def sample_user(db_session):
    """Create sample user for testing"""
    user = User(email="test@example.com", role="user")
    db_session.add(user)
    db_session.commit()
    return user

@pytest.fixture
def sample_public_podcast(db_session, sample_user):
    """Create sample public podcast"""
    podcast = Podcast(
        title="Test Podcast",
        user_id=sample_user.user_id,
        is_public=True
    )
    db_session.add(podcast)
    db_session.commit()
    return podcast

@pytest.fixture
def sample_private_podcast(db_session, sample_user):
    """Create sample private podcast"""
    podcast = Podcast(
        title="Private Podcast",
        user_id=sample_user.user_id,
        is_public=False
    )
    db_session.add(podcast)
    db_session.commit()
    return podcast
```

**Test Pattern**:
```python
@pytest.mark.asyncio
async def test_subscribe_to_public_podcast_creates_subscription(
    db_session, sample_user, sample_public_podcast
):
    """Test user can subscribe to public podcast"""
    # Arrange
    service = SubscriptionService(db_session)
    other_user = User(email="other@example.com")
    db_session.add(other_user)
    await db_session.commit()

    # Act
    result = await service.subscribe(
        user_id=other_user.user_id,
        podcast_id=sample_public_podcast.podcast_id
    )

    # Assert
    assert result.subscription_id is not None
    assert result.podcast_id == sample_public_podcast.podcast_id
    assert result.notification_enabled is True
    assert "subscribed" in result.message.lower()

    # Verify in database
    query = select(UserPodcastSubscription).where(
        UserPodcastSubscription.user_id == other_user.user_id,
        UserPodcastSubscription.podcast_id == sample_public_podcast.podcast_id
    )
    subscription = (await db_session.execute(query)).scalar_one()
    assert subscription is not None
```

#### Integration Tests (25+ tests)
**File**: `backend/tests/integration/api/test_subscription_api.py`

**Test Pattern**:
```python
@pytest.mark.asyncio
async def test_subscribe_endpoint_creates_subscription_and_returns_201(
    client, auth_headers, sample_public_podcast
):
    """Test POST /api/v1/podcasts/{id}/subscribe creates subscription"""
    # Act
    response = await client.post(
        f"/api/v1/podcasts/{sample_public_podcast.podcast_id}/subscribe",
        headers=auth_headers
    )

    # Assert
    assert response.status_code == 201
    data = response.json()
    assert data["subscription_id"] is not None
    assert data["podcast_id"] == sample_public_podcast.podcast_id
    assert data["notification_enabled"] is True
    assert "subscribed" in data["message"].lower()
```

#### Performance Tests (5 tests)
**File**: `backend/tests/performance/test_subscription_queries.py`

**Test Pattern**:
```python
import time
import pytest

@pytest.mark.asyncio
async def test_subscribe_query_executes_in_under_50ms(
    db_session, sample_user, sample_public_podcast
):
    """Test subscribe query performance"""
    service = SubscriptionService(db_session)

    # Measure execution time
    start = time.time()
    await service.subscribe(sample_user.user_id, sample_public_podcast.podcast_id)
    duration_ms = (time.time() - start) * 1000

    # Assert performance target
    assert duration_ms < 50, f"Subscribe query took {duration_ms}ms (target: < 50ms)"
```

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - ✅ `backend/app/models/user_podcast_subscription.py` (SQLAlchemy model)
   - ✅ `backend/app/schemas/subscriptions.py` (5 Pydantic schemas)
   - ✅ `backend/app/services/subscription_service.py` (SubscriptionService with 5 methods)
   - ✅ `backend/app/api/v1/subscriptions.py` (4 API endpoints)
   - ✅ `backend/alembic/versions/2025_11_09_HHMM_f028_part1_user_podcast_subscriptions.py` (migration)
   - ✅ Updated `backend/app/models/user.py` (add subscriptions relationship)
   - ✅ Updated `backend/app/models/podcast.py` (add subscribers relationship)
   - ✅ Updated `backend/app/main.py` (register subscriptions router)

2. **Test Files**:
   - ✅ `backend/tests/unit/services/test_subscription_service.py` (30+ tests)
   - ✅ `backend/tests/integration/api/test_subscription_api.py` (25+ tests)
   - ✅ `backend/tests/performance/test_subscription_queries.py` (5 tests)
   - ✅ `backend/tests/fixtures/subscriptions_fixture.py` (test fixtures)

3. **Documentation Updates**:
   - ✅ Updated `docs/db_datamodel.md` (add user_podcast_subscriptions table)
   - ✅ Updated `docs/api-design.md` (add 4 subscription endpoints)

4. **Verification Results**:
   - ✅ Test results: All 60+ tests passing
   - ✅ Coverage report: ≥ 85% coverage
   - ✅ Linting results: `ruff check` clean
   - ✅ Type checking: `mypy` clean
   - ✅ Security scan: `bandit` clean
   - ✅ Migration tests: upgrade + downgrade successful
   - ✅ Performance tests: All queries meet targets

---

### 9. Success Criteria

Your implementation is successful if:

✅ **Database**:
- [ ] Migration created and tested (upgrade + downgrade)
- [ ] Table `user_podcast_subscriptions` exists with 7 columns
- [ ] 6 indexes created
- [ ] 2 foreign key constraints with CASCADE DELETE
- [ ] Unique constraint on (user_id, podcast_id)
- [ ] `docs/db_datamodel.md` updated

✅ **Backend Services**:
- [ ] `SubscriptionService` implemented with 5 methods
- [ ] SQLAlchemy model created
- [ ] 5 Pydantic schemas created
- [ ] Business rules enforced (own podcast, private podcast)
- [ ] Idempotent operations (subscribe, unsubscribe)

✅ **API Endpoints**:
- [ ] POST `/api/v1/podcasts/{id}/subscribe` implemented
- [ ] DELETE `/api/v1/podcasts/{id}/unsubscribe` implemented
- [ ] GET `/api/v1/users/me/subscriptions` implemented
- [ ] GET `/api/v1/podcasts/{id}/subscription-status` implemented
- [ ] All endpoints documented in `docs/api-design.md`

✅ **Tests**:
- [ ] 30+ unit tests written and passing
- [ ] 25+ integration tests written and passing
- [ ] 5 performance tests written and passing
- [ ] Test coverage ≥ 85%
- [ ] All tests follow TDD (written before implementation)

✅ **Quality**:
- [ ] No linting errors (`ruff check` clean)
- [ ] No type errors (`mypy` clean)
- [ ] No security issues (`bandit` clean)
- [ ] Structured logging implemented
- [ ] All error cases handled gracefully
- [ ] Docstrings on all public methods

✅ **Performance**:
- [ ] Subscribe endpoint < 50ms (p95)
- [ ] Unsubscribe endpoint < 50ms (p95)
- [ ] List subscriptions < 100ms (p95)
- [ ] Check subscription status < 30ms (p95)

---

### 10. If You Get Stuck

If you encounter blockers:

1. **Check design document Section 6** for implementation examples
2. **Review existing PodForger code** for patterns:
   - Similar services: `backend/app/services/`
   - Similar API routers: `backend/app/api/v1/`
   - Similar models: `backend/app/models/`
3. **Document the blocker** clearly
4. **Describe what you tried** to resolve it
5. **Ask specific questions** about the blocker
6. **Do not leave broken code** - ensure tests pass for what IS implemented
7. **Mark incomplete parts clearly**

**Common Issues**:
- **Import errors**: Check all imports in `__init__.py` files
- **Database errors**: Verify migration ran successfully (`alembic current`)
- **Test failures**: Check fixtures are set up correctly
- **Type errors**: Add type hints to all function parameters

---

## Summary

**Your Task**: Implement F028-Part1 (User Podcast Subscription System) following strict TDD

**Core Deliverables**:
- ✅ Database table with 6 indexes
- ✅ 4 API endpoints (subscribe, unsubscribe, list, check status)
- ✅ SubscriptionService with 5 methods
- ✅ 60+ tests (30 unit + 25 integration + 5 performance)
- ✅ 85%+ test coverage
- ✅ Documentation updates

**Critical Requirements**:
- ✅ Tests before code (TDD - RED-GREEN-REFACTOR)
- ✅ Business rules enforced (no own podcast, no private podcast)
- ✅ Idempotent operations (subscribe twice = no error)
- ✅ CASCADE DELETE on foreign keys
- ✅ Unique constraint prevents duplicates
- ✅ Performance targets met (< 50ms subscribe, < 100ms list)
- ✅ Security scan clean (no SQL injection, proper auth)

**Success = All tests pass + All checklists complete + All acceptance criteria met**

**Part 1 Blocks**: F028-Part2 (Feed API) and F028-Part3 (Frontend UI) depend on this foundation.

Good luck! 🚀

---

**Prompt End**
