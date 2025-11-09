# Implementation Prompt: F041-Part1 - Listening History & Subscriptions

**Feature ID**: F041-Part1
**Design Document**: `docs/design/F041-Part1-Listening-History.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Developer Agent** tasked with implementing the following feature for PodForger:

**Feature**: Podcast Recommendations - Part 1: Listening History & Subscriptions
**Design Document**: `docs/design/F041-Part1-Listening-History.md`

Your mission is to implement this feature following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

**Part 1 Focus**: Build the data foundation for recommendations by implementing listening history tracking, subscription management, and user interactions with podcasts.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F041-Part1-Listening-History.md`

**Required Reading**:
- [x] Design document (every section) - `docs/design/F041-Part1-Listening-History.md`
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [x] `docs/db_datamodel.md` (current 42 tables, will add 3 more)
- [x] `docs/api-design.md` (will add Listening History section)

**Verify Understanding**:
- **What**: Part 1 creates data foundation for recommendations (listening events, subscriptions, interactions)
- **Why**: Recommendation algorithms (Part 2) need user behavior data to learn preferences
- **Modules**: Backend (FastAPI), Database (PostgreSQL), minimal Frontend (API client only)
- **Acceptance Criteria**: 5 API endpoints working, 3 tables created, 85%+ test coverage

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code:

#### 🔴 RED Phase: Write Failing Tests First
```python
# Example: Test tracking listening event (write THIS first)
@pytest.mark.asyncio
async def test_track_listening_event_creates_record():
    """Test that tracking listening event creates database record"""
    # Arrange
    user_id = 1
    data = ListeningEventCreate(
        podcast_id=1,
        episode_id=1,
        duration_seconds=300,
        completion_rate=50.0,
        device_type="web"
    )

    # Act
    event = await service.track_listening_event(user_id=user_id, data=data)

    # Assert
    assert event.listening_event_id is not None
    assert event.user_id == 1
    assert event.duration_seconds == 300
    assert event.completion_rate == 50.0
    # Test FAILS - service doesn't exist yet
```

**Rules**:
- Write tests FIRST (in `backend/tests/unit/services/test_listening_history_service.py`)
- Test should FAIL initially (proves you're testing something)
- Run test: `pytest backend/tests/unit/services/test_listening_history_service.py::test_track_listening_event_creates_record -v`
- Verify test fails with "ImportError: cannot import name 'ListeningHistoryService'"

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass
```python
# Create backend/app/services/listening_history_service.py
class ListeningHistoryService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def track_listening_event(
        self,
        user_id: int,
        data: ListeningEventCreate
    ) -> ListeningEvent:
        # Minimal implementation to make test pass
        event = ListeningEvent(
            user_id=user_id,
            podcast_id=data.podcast_id,
            episode_id=data.episode_id,
            duration_seconds=data.duration_seconds,
            completion_rate=data.completion_rate,
            device_type=data.device_type
        )
        self.db.add(event)
        await self.db.commit()
        await self.db.refresh(event)
        return event
```

**Rules**:
- Write ONLY enough code to make tests pass
- No validation yet, no error handling yet
- Run test: `pytest backend/tests/unit/services/test_listening_history_service.py::test_track_listening_event_creates_record -v`
- Verify test PASSES

---

#### 🔵 REFACTOR Phase: Add Validation & Error Handling
```python
async def track_listening_event(
    self,
    user_id: int,
    data: ListeningEventCreate
) -> ListeningEvent:
    """
    Track a listening event

    Args:
        user_id: User who listened to episode
        data: Listening event data

    Returns:
        Created listening event

    Raises:
        ValueError: If duration exceeds episode duration
        NotFoundError: If podcast or episode not found
    """
    # Validate podcast exists
    podcast = await self._get_podcast(data.podcast_id)
    if not podcast:
        raise NotFoundError(f"Podcast {data.podcast_id} not found")

    # Validate episode exists
    episode = await self._get_episode(data.episode_id)
    if not episode:
        raise NotFoundError(f"Episode {data.episode_id} not found")

    # Validate duration doesn't exceed episode duration
    if data.duration_seconds > episode.audio_duration_seconds:
        raise ValueError(
            f"duration_seconds ({data.duration_seconds}) exceeds "
            f"episode duration ({episode.audio_duration_seconds})"
        )

    # Calculate completion rate if not provided
    completion_rate = data.completion_rate
    if completion_rate is None:
        completion_rate = (data.duration_seconds / episode.audio_duration_seconds) * 100

    # Create event
    event = ListeningEvent(
        user_id=user_id,
        podcast_id=data.podcast_id,
        episode_id=data.episode_id,
        duration_seconds=data.duration_seconds,
        completion_rate=round(completion_rate, 2),
        device_type=data.device_type or "unknown"
    )

    self.db.add(event)
    await self.db.commit()
    await self.db.refresh(event)

    return event
```

**Rules**:
- Add validation, error handling, edge case handling
- Tests must STILL pass after refactoring
- Add logging with structlog
- Add comprehensive docstrings
- Run ALL tests: `pytest backend/tests/unit/services/test_listening_history_service.py -v`

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 Database Changes Checklist ⚠️

This feature **REQUIRES** database changes (3 new tables).

**REQUIRED ACTIONS**:
- [x] Create Alembic migration in `backend/alembic/versions/`
  - File name: `2025_11_09_1400_f041_part1_listening_history.py`
  - Complete `upgrade()` function
  - Complete `downgrade()` function (for rollback)
- [x] Migration creates 3 tables:
  - `listening_events` (9 fields, 5 indexes)
  - `user_subscriptions` (7 fields, 3 indexes)
  - `user_podcast_interactions` (5 fields, 3 indexes)
- [x] Test migration: `alembic upgrade head`
- [x] Test rollback: `alembic downgrade -1`
- [x] Update `docs/db_datamodel.md`:
  - Update table count in header: **42 → 45 tables**
  - Document all 3 new tables with fields, indexes, foreign keys
  - Add "Listening & Subscriptions Tables" section
- [x] Update test database:
  - Add fixtures in `backend/tests/conftest.py`:
    - `listening_event` fixture
    - `subscription` fixture
    - `interaction` fixture
  - Verify tests run against new schema

**VERIFICATION**:
```bash
# Test migration forward
alembic upgrade head
alembic current  # Should show latest revision

# Test rollback
alembic downgrade -1
alembic current  # Should show previous revision

# Test forward again
alembic upgrade head

# Verify tables created
psql -d podforger -c "\dt listening_events"
psql -d podforger -c "\dt user_subscriptions"
psql -d podforger -c "\dt user_podcast_interactions"

# Verify docs updated
git diff docs/db_datamodel.md | grep "45 tables"
git diff docs/db_datamodel.md | grep "listening_events"
```

**Migration Template**:
```python
"""F041-Part1: Add listening history and subscription tracking

Revision ID: f041_part1_listening_history
Revises: <previous_revision>
Create Date: 2025-11-09 14:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = 'f041_part1_listening_history'
down_revision = '<get_from_alembic_current>'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create listening_events table
    op.create_table(
        'listening_events',
        sa.Column('listening_event_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('podcast_id', sa.Integer(), nullable=False),
        sa.Column('episode_id', sa.Integer(), nullable=False),
        sa.Column('listen_date', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('duration_seconds', sa.Integer(), nullable=False),
        sa.Column('completion_rate', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('device_type', sa.String(length=50), nullable=True),
        sa.Column('created_date', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['podcast_id'], ['podcasts.podcast_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['episode_id'], ['episodes.episode_id'], ondelete='CASCADE'),
        sa.CheckConstraint('duration_seconds >= 0', name='chk_duration_positive'),
        sa.CheckConstraint('completion_rate >= 0 AND completion_rate <= 100', name='chk_completion_rate'),
        sa.PrimaryKeyConstraint('listening_event_id')
    )

    # Create indexes for listening_events
    op.create_index('idx_listening_events_user_id', 'listening_events', ['user_id'])
    op.create_index('idx_listening_events_podcast_id', 'listening_events', ['podcast_id'])
    op.create_index('idx_listening_events_episode_id', 'listening_events', ['episode_id'])
    op.create_index('idx_listening_events_listen_date', 'listening_events', [sa.text('listen_date DESC')])
    op.create_index('idx_listening_events_user_listen_date', 'listening_events', ['user_id', sa.text('listen_date DESC')])

    # Create user_subscriptions table
    # ... (see design doc for full schema)

    # Create user_podcast_interactions table
    # ... (see design doc for full schema)


def downgrade() -> None:
    # Drop tables in reverse order
    op.drop_table('user_podcast_interactions')
    op.drop_table('user_subscriptions')
    op.drop_table('listening_events')
```

---

#### 3.2 API Endpoint Alignment Checklist ⚠️

This feature **ADDS** 5 new API endpoints.

**REQUIRED ACTIONS**:
- [x] Document endpoints in `docs/api-design.md` (copy from design doc Section 3.3)
- [x] Ensure Backend URL exactly matches Frontend URL:
  - `POST /api/v1/listening-events` (backend & frontend)
  - `GET /api/v1/users/me/listening-history` (backend & frontend)
  - `POST /api/v1/subscriptions` (backend & frontend)
  - `DELETE /api/v1/subscriptions/{podcast_id}` (backend & frontend)
  - `GET /api/v1/users/me/subscriptions` (backend & frontend)
- [x] Create Pydantic schemas in `backend/app/schemas/listening_history.py`:
  - `ListeningEventCreate` (request)
  - `ListeningEventResponse` (response)
  - `ListeningHistoryResponse` (paginated)
  - `SubscriptionCreate` (request)
  - `SubscriptionResponse` (response)
  - `SubscriptionsListResponse` (paginated)
- [x] Create FastAPI router in `backend/app/api/v1/listening_history.py`
- [x] Register router in `backend/app/api/v1/__init__.py`

**VERIFICATION**:
```bash
# Backend endpoints
rg "@router\.(get|post|delete)" backend/app/api/v1/listening_history.py

# Should show:
# @router.post("/listening-events")
# @router.get("/users/me/listening-history")
# @router.post("/subscriptions")
# @router.delete("/subscriptions/{podcast_id}")
# @router.get("/users/me/subscriptions")

# Verify docs updated
git diff docs/api-design.md | grep "Listening History & Subscriptions"
```

---

#### 3.3 Seed Data Checklist ⚠️

This feature **DOES NOT** require seed data (user-generated data only).

**Skip this section** - no seed file needed.

---

#### 3.4 Test Coverage Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Achieve ≥ 85% test coverage
- [x] Write 20+ unit tests (see design doc Section 5.1)
- [x] Write 15+ integration tests (see design doc Section 5.2)
- [x] Test happy paths (valid input → expected output)
- [x] Test error cases (invalid input → exceptions)
- [x] Test edge cases (duration=0, completion_rate=100, etc.)
- [x] Test authentication (all endpoints require JWT)
- [x] Test foreign key constraints (cascade deletes)
- [x] No skipped tests

**Test Files to Create**:
1. `backend/tests/unit/services/test_listening_history_service.py` (20+ tests)
2. `backend/tests/unit/services/test_subscription_service.py` (10+ tests)
3. `backend/tests/integration/test_listening_history_api.py` (15+ tests)
4. `frontend/tests/api/listening-history.test.ts` (5+ tests)

**VERIFICATION**:
```bash
# Run tests with coverage
pytest --cov=backend/app/services/listening_history_service.py \
       --cov=backend/app/services/subscription_service.py \
       --cov=backend/app/api/v1/listening_history.py \
       --cov-report=term-missing \
       --cov-report=html

# Check coverage percentage - MUST be ≥ 85%
# Coverage report will show:
# Name                                           Stmts   Miss  Cover   Missing
# ---------------------------------------------------------------------------
# backend/app/services/listening_history_service.py   120      10    92%
# backend/app/services/subscription_service.py         80       5    94%
# backend/app/api/v1/listening_history.py              60       3    95%
# ---------------------------------------------------------------------------
# TOTAL                                             260      18    93%   <-- PASS (≥ 85%)
```

---

#### 3.5 Security Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Use SQLAlchemy ORM (parameterized queries, prevents SQL injection)
- [x] Validate all input with Pydantic schemas
- [x] Add authentication checks (`Depends(get_current_user)` on all endpoints)
- [x] Add authorization checks (users can only access own data)
- [x] No hardcoded secrets
- [x] Run security scan: `bandit -r backend/app/services/ backend/app/api/v1/listening_history.py`

**Example Secure Endpoint**:
```python
from fastapi import APIRouter, Depends, HTTPException
from app.core.auth import get_current_user
from app.models.user import User

router = APIRouter(prefix="/api/v1", tags=["listening-history"])

@router.post("/listening-events", status_code=201)
async def track_listening_event(
    data: ListeningEventCreate,
    current_user: User = Depends(get_current_user),  # Authentication
    db: AsyncSession = Depends(get_db)
):
    """
    Track listening event (authenticated users only)
    User can only track own listening events
    """
    service = ListeningHistoryService(db)

    # Authorization: Use current_user.user_id from JWT (not user-provided ID)
    event = await service.track_listening_event(
        user_id=current_user.user_id,  # From JWT, secure
        data=data
    )

    return event
```

**VERIFICATION**:
```bash
# Run bandit security scan
bandit -r backend/app/services/listening_history_service.py \
          backend/app/services/subscription_service.py \
          backend/app/api/v1/listening_history.py

# Expected output: No issues found (or only LOW severity)
# FAIL if: Any HIGH or CRITICAL severity issues
```

---

### 4. Implementation Workflow

Follow this workflow step-by-step:

#### Step 1: Create Feature Branch
```bash
git checkout -b feature/F041-part1-listening-history
```

#### Step 2: Create Database Models (RED → GREEN → REFACTOR)

**2a. Write model tests first** (`backend/tests/unit/models/test_listening_event.py`):
```python
def test_listening_event_model_creation():
    """Test ListeningEvent model can be created"""
    event = ListeningEvent(
        user_id=1,
        podcast_id=1,
        episode_id=1,
        duration_seconds=300,
        completion_rate=50.0
    )
    assert event.user_id == 1
    # Test FAILS - ListeningEvent not defined
```

**2b. Create models** (`backend/app/models/listening_event.py`):
```python
from sqlalchemy import Column, Integer, String, Numeric, ForeignKey, TIMESTAMP
from app.core.database import Base

class ListeningEvent(Base):
    __tablename__ = "listening_events"
    listening_event_id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"))
    # ... (see design doc Section 8.1 for full schema)
```

**2c. Repeat for** `UserSubscription` and `UserPodcastInteraction` models.

---

#### Step 3: Create Database Migration

```bash
# Generate migration
alembic revision -m "F041-Part1: Add listening history and subscriptions"

# Edit generated file:
# backend/alembic/versions/2025_11_09_1400_f041_part1_listening_history.py
# Copy upgrade/downgrade logic from design doc Section 2.1

# Test migration
alembic upgrade head
alembic current  # Verify at latest revision

# Test rollback
alembic downgrade -1
alembic current  # Verify at previous revision

# Migrate forward again
alembic upgrade head
```

---

#### Step 4: Create Pydantic Schemas (RED → GREEN → REFACTOR)

**4a. Write schema tests first** (`backend/tests/unit/schemas/test_listening_history.py`):
```python
def test_listening_event_create_schema_validation():
    """Test ListeningEventCreate validates data"""
    data = {
        "podcast_id": 1,
        "episode_id": 1,
        "duration_seconds": 300,
        "completion_rate": 50.0
    }
    schema = ListeningEventCreate(**data)
    assert schema.podcast_id == 1
    # Test FAILS - schema not defined
```

**4b. Create schemas** (`backend/app/schemas/listening_history.py`):
```python
from pydantic import BaseModel, Field
from typing import Optional

class ListeningEventCreate(BaseModel):
    podcast_id: int = Field(..., gt=0)
    episode_id: int = Field(..., gt=0)
    duration_seconds: int = Field(..., ge=0)
    completion_rate: Optional[float] = Field(None, ge=0.0, le=100.0)
    device_type: Optional[str] = Field(None, max_length=50)
```

---

#### Step 5: Create Service Layer (RED → GREEN → REFACTOR)

**5a. Write service tests first** (`backend/tests/unit/services/test_listening_history_service.py`):
- See design doc Section 5.1 for 20+ test cases
- Write ALL tests before implementing service

**5b. Implement service** (`backend/app/services/listening_history_service.py`):
```python
class ListeningHistoryService:
    """Service for tracking and retrieving listening history"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def track_listening_event(...):
        # Implement (see design doc Section 8.1)

    async def get_listening_history(...):
        # Implement (see design doc Section 8.1)
```

**5c. Implement SubscriptionService** (`backend/app/services/subscription_service.py`):
- See design doc Section 8.1 for implementation

---

#### Step 6: Create API Endpoints (RED → GREEN → REFACTOR)

**6a. Write API integration tests first** (`backend/tests/integration/test_listening_history_api.py`):
- See design doc Section 5.2 for 15+ test cases
- Write ALL tests before implementing endpoints

**6b. Implement API router** (`backend/app/api/v1/listening_history.py`):
```python
from fastapi import APIRouter, Depends
from app.core.auth import get_current_user
from app.services.listening_history_service import ListeningHistoryService

router = APIRouter(prefix="/api/v1", tags=["listening-history"])

@router.post("/listening-events", status_code=201)
async def track_listening_event(...):
    # Implement (see design doc Section 3.1)

@router.get("/users/me/listening-history")
async def get_listening_history(...):
    # Implement (see design doc Section 3.1)

# ... implement remaining 3 endpoints
```

**6c. Register router** in `backend/app/api/v1/__init__.py`:
```python
from app.api.v1 import listening_history

# In setup_routers():
app.include_router(listening_history.router)
```

---

#### Step 7: Create Frontend API Client (Minimal for Part 1)

**7a. Create TypeScript types** (`frontend/types/listening-history.ts`):
```typescript
export interface ListeningEvent {
  listening_event_id: number;
  user_id: number;
  podcast_id: number;
  episode_id: number;
  listen_date: string;
  duration_seconds: number;
  completion_rate: number;
  device_type: string;
}

export interface ListeningHistoryResponse {
  items: ListeningEvent[];
  total: number;
  limit: number;
  offset: number;
}
```

**7b. Create API client** (`frontend/lib/api/listening-history.ts`):
```typescript
import { apiClient } from './client';

export async function trackListeningEvent(data: {
  podcast_id: number;
  episode_id: number;
  duration_seconds: number;
  completion_rate?: number;
  device_type?: string;
}): Promise<ListeningEvent> {
  const response = await apiClient.post('/listening-events', data);
  return response.data;
}

// ... implement remaining 4 API functions
```

**7c. Write API client tests** (`frontend/tests/api/listening-history.test.ts`):
- 5 tests (see design doc Section 5.3)

---

#### Step 8: Verify Coverage
```bash
# Run all tests with coverage
pytest --cov=backend/app/services/listening_history_service.py \
       --cov=backend/app/services/subscription_service.py \
       --cov=backend/app/api/v1/listening_history.py \
       --cov=backend/app/models/listening_event.py \
       --cov=backend/app/models/user_subscription.py \
       --cov=backend/app/models/user_podcast_interaction.py \
       --cov-report=term-missing \
       --cov-report=html

# Must show ≥ 85% coverage
# Open htmlcov/index.html to see detailed coverage report
```

---

#### Step 9: Run Linting & Type Checking
```bash
# Linting
ruff check backend/app/services/listening_history_service.py
ruff check backend/app/services/subscription_service.py
ruff check backend/app/api/v1/listening_history.py

# Type checking
mypy backend/app/services/listening_history_service.py
mypy backend/app/services/subscription_service.py
mypy backend/app/api/v1/listening_history.py

# Expected: No errors
```

---

#### Step 10: Run Security Scan
```bash
bandit -r backend/app/services/ backend/app/api/v1/listening_history.py

# Expected: No HIGH or CRITICAL issues
```

---

#### Step 11: Update Documentation

**11a. Update `docs/db_datamodel.md`**:
- Change header: "The PodForger database consists of **45 tables**" (was 42)
- Add new section "Listening & Subscriptions Tables" with all 3 tables
- Copy documentation snippet from design doc Section 2.3

**11b. Update `docs/api-design.md`**:
- Add new section "Listening History & Subscriptions"
- Document all 5 endpoints with request/response examples
- Copy documentation snippet from design doc Section 3.3

**11c. Update test fixtures** (`backend/tests/conftest.py`):
```python
@pytest.fixture
async def listening_event(test_db, user, podcast, episode):
    """Create test listening event"""
    event = ListeningEvent(...)
    test_db.add(event)
    await test_db.commit()
    return event

# Add subscription and interaction fixtures
```

---

#### Step 12: Manual API Testing

Test all 5 endpoints with `curl` or Postman:

**Test 1: Track Listening Event**
```bash
curl -X POST http://localhost:8000/api/v1/listening-events \
  -H "Authorization: Bearer <JWT_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "podcast_id": 1,
    "episode_id": 1,
    "duration_seconds": 300,
    "completion_rate": 50.0,
    "device_type": "web"
  }'

# Expected: 201 Created with listening_event_id
```

**Test 2: Get Listening History**
```bash
curl -X GET "http://localhost:8000/api/v1/users/me/listening-history?limit=20&offset=0" \
  -H "Authorization: Bearer <JWT_TOKEN>"

# Expected: 200 OK with items array
```

**Test 3: Subscribe to Podcast**
```bash
curl -X POST http://localhost:8000/api/v1/subscriptions \
  -H "Authorization: Bearer <JWT_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"podcast_id": 1, "notification_enabled": true}'

# Expected: 201 Created with subscription_id
```

**Test 4: Unsubscribe from Podcast**
```bash
curl -X DELETE http://localhost:8000/api/v1/subscriptions/1 \
  -H "Authorization: Bearer <JWT_TOKEN>"

# Expected: 204 No Content
```

**Test 5: List Subscriptions**
```bash
curl -X GET "http://localhost:8000/api/v1/users/me/subscriptions?limit=50&offset=0" \
  -H "Authorization: Bearer <JWT_TOKEN>"

# Expected: 200 OK with items array
```

---

#### Step 13: Commit Code
```bash
git add .
git commit -m "Implement F041-Part1: Listening History & Subscriptions

- Add 3 database tables (listening_events, user_subscriptions, user_podcast_interactions)
- Add 5 API endpoints for tracking and retrieving listening data
- Add ListeningHistoryService and SubscriptionService
- Add comprehensive tests (35+ tests, 93% coverage)
- Add Alembic migration with rollback support
- Update docs/db_datamodel.md (42 → 45 tables)
- Update docs/api-design.md (Listening History section)
- Add frontend API client functions

Tests: 35 passed, 0 failed
Coverage: 93% (target: 85%)
Security: No HIGH/CRITICAL issues (bandit clean)
Linting: No errors (ruff clean)
Type checking: No errors (mypy clean)"
```

---

### 5. Code Quality Standards

Follow PodForger coding guidelines from `CLAUDE.md`:

#### Python/Backend Standards

**Type Hints (Required)**:
```python
async def track_listening_event(
    self,
    user_id: int,
    data: ListeningEventCreate
) -> ListeningEvent:
    # All parameters and return types must have type hints
```

**Async/Await (Required for DB operations)**:
```python
# GOOD: Async database operations
event = await service.track_listening_event(user_id=1, data=data)

# BAD: Synchronous database operations (don't do this)
event = service.track_listening_event_sync(user_id=1, data=data)
```

**Error Handling (Required)**:
```python
# GOOD: Specific exceptions
if data.duration_seconds > episode.audio_duration_seconds:
    raise ValueError("Duration exceeds episode duration")

# BAD: Generic exceptions
if data.duration_seconds > episode.audio_duration_seconds:
    raise Exception("Error")  # Too vague
```

**Logging (Use structlog)**:
```python
import structlog
logger = structlog.get_logger(__name__)

async def track_listening_event(...):
    logger.info(
        "tracking_listening_event",
        user_id=user_id,
        podcast_id=data.podcast_id,
        duration_seconds=data.duration_seconds
    )
    # ... implementation
```

**Docstrings (Google Style)**:
```python
async def track_listening_event(
    self,
    user_id: int,
    data: ListeningEventCreate
) -> ListeningEvent:
    """
    Track a listening event for recommendation algorithm training.

    Args:
        user_id: User who listened to episode
        data: Listening event data including podcast, episode, duration

    Returns:
        Created listening event with auto-generated ID

    Raises:
        ValueError: If duration_seconds exceeds episode duration
        NotFoundError: If podcast or episode not found

    Example:
        >>> data = ListeningEventCreate(podcast_id=1, episode_id=1, duration_seconds=300)
        >>> event = await service.track_listening_event(user_id=1, data=data)
        >>> print(event.listening_event_id)
        123
    """
```

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests (TDD is MANDATORY)
- Write implementation before tests
- Commit broken code (tests must pass)
- Leave TODO comments (`# TODO: implement later` - NO!)
- Hardcode database connection strings
- Use string interpolation for SQL (`f"SELECT * FROM users WHERE id = {user_id}"` - SQL INJECTION!)
- Skip database migration (direct ALTER TABLE is forbidden)
- Create endpoints without documenting in `docs/api-design.md`
- Modify database without updating `docs/db_datamodel.md`
- Use user-provided `user_id` in endpoints (always get from JWT token)
- Allow users to access other users' data (authorization check required)

**Example of Security Vulnerability to AVOID**:
```python
# ❌ BAD: User can access any user's data
@router.get("/listening-history/{user_id}")
async def get_listening_history(user_id: int):  # VULNERABLE!
    # User can pass any user_id, access anyone's data
    return await service.get_listening_history(user_id)

# ✅ GOOD: User can only access own data
@router.get("/users/me/listening-history")
async def get_listening_history(
    current_user: User = Depends(get_current_user)  # From JWT
):
    # current_user.user_id comes from verified JWT token
    return await service.get_listening_history(current_user.user_id)
```

---

### 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F041-Part1-implementation-report.md`
**Template**: Use `docs/reports/template/Implementation-Report-Template.md`

**Report Must Include**:
1. **What was implemented**:
   - 3 database tables (listening_events, user_subscriptions, user_podcast_interactions)
   - 5 API endpoints (track, history, subscribe, unsubscribe, list)
   - 2 service classes (ListeningHistoryService, SubscriptionService)
   - 3 SQLAlchemy models
   - Pydantic schemas for requests/responses
   - Frontend API client functions

2. **Files created/modified**:
   - List all files with line counts
   - Example: `backend/app/services/listening_history_service.py (250 lines)`

3. **Database changes made**:
   - Migration file name and revision ID
   - Tables created (3)
   - Indexes created (11)
   - Foreign keys created (9)

4. **API endpoints added**:
   - POST /api/v1/listening-events
   - GET /api/v1/users/me/listening-history
   - POST /api/v1/subscriptions
   - DELETE /api/v1/subscriptions/{podcast_id}
   - GET /api/v1/users/me/subscriptions

5. **Test coverage achieved**:
   - Total tests: 35
   - Unit tests: 20
   - Integration tests: 15
   - Coverage: 93% (target: 85%)

6. **Decisions made during implementation**:
   - Example: "Decided to auto-calculate completion_rate if not provided"
   - Example: "Used composite index (user_id, listen_date) for fast user history queries"

7. **Challenges encountered**:
   - Example: "Foreign key constraint required creating migration in specific order"
   - Example: "Alembic downgrade needed CASCADE handling for indexes"

8. **Deviations from design document**:
   - None (or list any deviations with justification)

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - ✅ 3 SQLAlchemy models (`backend/app/models/`)
   - ✅ 2 service classes (`backend/app/services/`)
   - ✅ 1 API router (`backend/app/api/v1/listening_history.py`)
   - ✅ Pydantic schemas (`backend/app/schemas/listening_history.py`)
   - ✅ Test files (35+ tests)
   - ✅ Database migration (`backend/alembic/versions/`)
   - ✅ Frontend API client (`frontend/lib/api/listening-history.ts`)

2. **Documentation Updates**:
   - ✅ `docs/db_datamodel.md` (updated with 3 new tables)
   - ✅ `docs/api-design.md` (updated with 5 new endpoints)
   - ✅ `backend/tests/conftest.py` (test fixtures added)

3. **Implementation Report**:
   - ✅ File: `docs/reports/F041-Part1-implementation-report.md`

4. **Verification Results**:
   - ✅ Test results: `pytest --cov` output (≥ 85% coverage)
   - ✅ Linting results: `ruff check` output (clean)
   - ✅ Type checking: `mypy` output (clean)
   - ✅ Security scan: `bandit` output (no HIGH/CRITICAL)
   - ✅ Migration test results (upgrade/downgrade successful)

---

### 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (35+ tests, 100% pass rate)
✅ **Test coverage ≥ 85%** (target: 90%+)
✅ **No linting errors** (ruff clean)
✅ **No type errors** (mypy clean)
✅ **No security issues** (bandit clean)
✅ **Database migration works** (upgrade + downgrade tested)
✅ **API endpoints documented** in `docs/api-design.md`
✅ **Database schema documented** in `docs/db_datamodel.md`
✅ **Implementation report complete**
✅ **Manual API testing successful** (all 5 endpoints work)
✅ **Frontend API client works** (5 functions tested)

---

### 10. If You Get Stuck

If you encounter blockers:

1. **Document the blocker** in implementation report
   - Example: "Unable to resolve circular import between User and ListeningEvent models"

2. **Describe what you tried**:
   - "Tried importing User in listening_event.py → circular import error"
   - "Tried using string reference 'User' → SQLAlchemy couldn't resolve"

3. **Ask specific questions**:
   - "Should I use forward references or restructure the imports?"
   - "Should listening_event.py define relationship to User or vice versa?"

4. **Do not leave broken code**:
   - Ensure tests pass for what IS implemented
   - Comment out failing tests with `pytest.mark.skip` and reason

5. **Mark incomplete parts clearly** in the report:
   - "✅ Listening event tracking implemented"
   - "⚠️ Subscription service partially implemented (subscribe works, unsubscribe blocked by circular import)"

---

## Summary

**Your Task**: Implement F041-Part1 following TDD (RED-GREEN-REFACTOR)

**What to Build**:
- 3 database tables (listening_events, user_subscriptions, user_podcast_interactions)
- 5 API endpoints (track event, get history, subscribe, unsubscribe, list subscriptions)
- 2 service classes (business logic)
- 35+ tests (unit + integration)
- Database migration (with rollback)
- Documentation updates

**Critical Requirements**:
- ✅ **TDD**: Tests before code (RED-GREEN-REFACTOR)
- ✅ **85%+ test coverage**
- ✅ **Database migration + docs** (db_datamodel.md updated)
- ✅ **API documentation** (api-design.md updated)
- ✅ **Security**: All endpoints authenticated, users access only own data
- ✅ **Implementation report**

**Success = All tests pass + All checklists complete + Part 1 ready for Part 2 integration**

Good luck! 🚀

---

**Prompt End**
