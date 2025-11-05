# DD-17 Implementation Prompt: API Enhancements for Frontend Integration

## Context

You are an AI developer implementing **DD-17: API Enhancements for Frontend Integration** for PodForger. This implementation adds **15 new API endpoints** required before frontend development can begin, including public sample podcast APIs, user-specific podcast management, caster configuration with TTS parameters, and complete user profile management.

## Required Reading (READ THESE FIRST)

**CRITICAL**: Read these documents in order before starting implementation:

1. **Project Instructions**:
   - `CLAUDE.md` - TDD requirements, quality standards, AI-first development philosophy

2. **Database Schema**:
   - `docs/db_datamodel.md` - Tables: podcasts, casters, episodes, topics, users, rss_sources, rss_articles

3. **Design Document**:
   - `docs/design/DD-17-Api-Enhancements.md` - Complete specification (1600 lines)

4. **API Design**:
   - `docs/api-design.md` - Existing API patterns and standards

## Your Task

Implement DD-17 API Enhancements including:

1. **Database Schema Changes** (New table: `casters_reference`, column: `podcasts.is_public`)
2. **Public Sample Podcast APIs** (3 endpoints, no authentication)
3. **User Podcast Management APIs** (6 endpoints, JWT + user-scoped)
4. **Caster Management APIs** (3 endpoints, JWT + owner-scoped)
5. **User Profile Management APIs** (4 endpoints, JWT + self-only)

**Time Estimate**: 24 hours

---

## Implementation Order

### Phase 1: Database Schema Changes (2 hours)

**Create Alembic migration**:

```bash
cd backend
alembic revision -m "dd17_api_enhancements"
```

**Migration File**: `backend/alembic/versions/XXX_dd17_api_enhancements.py`

**Migration Content**:
```python
"""dd17_api_enhancements: Add casters_reference table and podcasts.is_public column

Revision ID: XXX
Revises: YYY
Create Date: 2025-10-31 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = 'XXX'
down_revision = 'YYY'  # Replace with current head revision
branch_labels = None
depends_on = None

def upgrade() -> None:
    # Create casters_reference table
    op.create_table(
        'casters_reference',
        sa.Column('caster_ref_id', sa.Integer(), nullable=False, autoincrement=True),
        sa.Column('caster_name', sa.String(200), nullable=False),
        sa.Column('caster_bio', sa.Text(), nullable=False),
        sa.Column('role', sa.String(50), nullable=False),
        sa.Column('personality_traits', sa.ARRAY(sa.Text()), nullable=True),
        sa.Column('expertise_areas', sa.ARRAY(sa.Text()), nullable=True),
        sa.Column('voice_provider', sa.String(50), nullable=False),
        sa.Column('voice_id', sa.String(200), nullable=False),
        sa.Column('default_voice_speed', sa.Integer(), nullable=False, server_default='100'),
        sa.Column('default_voice_pitch', sa.Integer(), nullable=False, server_default='100'),
        sa.Column('language_code', sa.String(10), nullable=False, server_default="'en'"),
        sa.Column('preview_audio_url', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_date', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.PrimaryKeyConstraint('caster_ref_id', name='pk_casters_reference'),
        sa.CheckConstraint("role IN ('host', 'guest')", name='ck_casters_reference_role')
    )

    # Create indexes for casters_reference
    op.create_index('idx_casters_reference_role', 'casters_reference', ['role'])
    op.create_index('idx_casters_reference_active', 'casters_reference', ['is_active'])
    op.create_index('idx_casters_reference_language', 'casters_reference', ['language_code'])

    # Add is_public column to podcasts table
    op.add_column('podcasts', sa.Column('is_public', sa.Boolean(), nullable=False, server_default='false'))

    # Create partial index for public podcasts (performance optimization)
    op.create_index('idx_podcasts_public', 'podcasts', ['is_public'], postgresql_where=sa.text('is_public = true'))

def downgrade() -> None:
    # Drop indexes
    op.drop_index('idx_podcasts_public', table_name='podcasts')
    op.drop_index('idx_casters_reference_language', table_name='casters_reference')
    op.drop_index('idx_casters_reference_active', table_name='casters_reference')
    op.drop_index('idx_casters_reference_role', table_name='casters_reference')

    # Drop columns
    op.drop_column('podcasts', 'is_public')

    # Drop tables
    op.drop_table('casters_reference')
```

**Create seed data file**: `database/seed/casters_reference_seed.sql`

```sql
-- Seed data for casters_reference table
INSERT INTO casters_reference (
    caster_name, caster_bio, role, personality_traits, expertise_areas,
    voice_provider, voice_id, default_voice_speed, default_voice_pitch,
    language_code, preview_audio_url
) VALUES
(
    'Alex (Host)',
    'Tech enthusiast with 10 years in software development. Passionate about AI and emerging technologies.',
    'host',
    ARRAY['enthusiastic', 'knowledgeable', 'friendly'],
    ARRAY['technology', 'AI', 'software development'],
    'vibevoice',
    'voice_alex_001',
    100,
    100,
    'en',
    'https://cdn.podforger.com/voices/alex_preview.mp3'
),
(
    'Sam (Analyst)',
    'AI researcher and tech commentator with expertise in machine learning and data science.',
    'guest',
    ARRAY['analytical', 'humorous', 'insightful'],
    ARRAY['AI', 'machine learning', 'data science'],
    'vibevoice',
    'voice_sam_002',
    100,
    100,
    'en',
    'https://cdn.podforger.com/voices/sam_preview.mp3'
),
(
    'Jordan (Science)',
    'Science communicator and tech journalist with a passion for making complex topics accessible.',
    'guest',
    ARRAY['curious', 'engaging', 'educational'],
    ARRAY['science', 'technology', 'journalism'],
    'vibevoice',
    'voice_jordan_003',
    105,
    100,
    'en',
    'https://cdn.podforger.com/voices/jordan_preview.mp3'
);
```

**Run migrations**:
```bash
alembic upgrade head
```

**Verify schema**:
```bash
psql -d podforger -c "\d casters_reference"
psql -d podforger -c "SELECT column_name FROM information_schema.columns WHERE table_name='podcasts' AND column_name='is_public';"
```

**Update documentation**: `docs/db_datamodel.md`
- Add `casters_reference` table documentation
- Add `is_public` column to podcasts table

**Expected Output**: Migration successful, seed data loaded, documentation updated

---

### Phase 2: TDD - Write Tests FIRST (4 hours)

**CRITICAL**: Write ALL tests BEFORE implementing any services or endpoints.

#### Unit Tests: Public Podcast Service (10 tests)

**File**: `tests/unit/services/test_public_podcast_service.py`

```python
import pytest
from unittest.mock import AsyncMock
from backend.app.services.public_podcast_service import PublicPodcastService
from backend.app.models.podcast import Podcast
from backend.app.models.episode import Episode

class TestPublicPodcastService:
    """Unit tests for public podcast service"""

    @pytest.mark.asyncio
    async def test_list_public_podcasts_returns_only_public(self, db_session):
        """Should return only podcasts with is_public=true"""
        service = PublicPodcastService(db_session)
        # TODO: Add test implementation
        pass

    @pytest.mark.asyncio
    async def test_list_public_podcasts_excludes_user_owned(self, db_session):
        """Should never return podcasts with user_id"""
        # TODO: Add test implementation
        pass

    # Add 8 more tests (see DD-17 for full list)
```

**Run tests** (they should FAIL):
```bash
pytest tests/unit/services/test_public_podcast_service.py -v
```

#### Unit Tests: User Podcast Service (15 tests)

**File**: `tests/unit/services/test_user_podcast_service.py`

[Similar structure - see DD-17 Section "Testing Strategy" for complete list]

#### Unit Tests: Caster Reference Service (12 tests)

**File**: `tests/unit/services/test_caster_reference_service.py`

[Similar structure - see DD-17]

#### Unit Tests: User Profile Service (10 tests)

**File**: `tests/unit/services/test_user_profile_service.py`

[Similar structure - see DD-17]

#### Integration Tests (38 tests total)

**Files**:
- `tests/integration/test_public_podcasts_api.py` (8 tests)
- `tests/integration/test_user_podcasts_api.py` (12 tests)
- `tests/integration/test_caster_management_api.py` (10 tests)
- `tests/integration/test_user_profile_api.py` (8 tests)

#### Security Tests (15 tests)

**File**: `tests/security/test_dd17_security.py`

```python
import pytest
from fastapi.testclient import TestClient

class TestDD17Security:
    """Security tests for DD-17 API endpoints"""

    def test_public_apis_no_auth_required(self, client: TestClient):
        """Public APIs should work without authentication"""
        response = client.get("/api/v1/public/podcasts")
        assert response.status_code == 200

    def test_user_apis_require_jwt(self, client: TestClient):
        """User APIs should require JWT authentication"""
        response = client.get("/api/v1/users/me/podcasts")
        assert response.status_code == 401

    # Add 13 more security tests
```

### Expected Test Status After Phase 2

```
Total: 110 failed, 0 passed
```

**This is CORRECT**. You've written tests that describe the desired behavior.

---

### Phase 3: Implement Public Podcast Service (4 hours)

**File**: `backend/app/services/public_podcast_service.py`

**Service Implementation**:
```python
"""
Public Podcast Service for unauthenticated access to sample podcasts.
"""
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.models.podcast import Podcast
from app.models.episode import Episode
from app.models.caster import Caster
from app.models.topic import Topic
from app.models.rss_articles import RSSArticle
from app.core.logging import get_logger

logger = get_logger(__name__)

class PublicPodcastService:
    """Service for public podcast operations (no authentication required)"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_public_podcasts(
        self,
        limit: int = 20,
        offset: int = 0
    ) -> dict:
        """
        List all public sample podcasts.

        Args:
            limit: Maximum number of results (max: 100)
            offset: Pagination offset

        Returns:
            Dict with 'data', 'total', 'limit', 'offset' keys

        Business Rules:
            - Only podcasts with is_public=true
            - Never return podcasts with user_id
            - Include basic caster info (no TTS params)
        """
        logger.info("list_public_podcasts", limit=limit, offset=offset)

        # Query public podcasts with episode counts
        stmt = (
            select(Podcast)
            .options(selectinload(Podcast.casters))
            .where(Podcast.is_public == True)
            .where(Podcast.is_active == True)
            .order_by(Podcast.created_date.desc())
            .limit(min(limit, 100))
            .offset(offset)
        )

        result = await self.db.execute(stmt)
        podcasts = result.scalars().all()

        # Get total count
        count_stmt = (
            select(func.count(Podcast.podcast_id))
            .where(Podcast.is_public == True)
            .where(Podcast.is_active == True)
        )
        total_result = await self.db.execute(count_stmt)
        total = total_result.scalar()

        # Transform to response format
        data = [
            {
                "podcast_id": p.podcast_id,
                "title": p.title,
                "description": p.description,
                "language_code": p.language_code,
                "target_duration_minutes": p.target_duration_minutes,
                "episode_count": len(p.episodes) if p.episodes else 0,
                "casters": [
                    {
                        "caster_id": c.caster_id,
                        "caster_name": c.caster_name,
                        "role": c.role
                    }
                    for c in p.casters
                ],
                "created_date": p.created_date.isoformat()
            }
            for p in podcasts
        ]

        logger.info("list_public_podcasts_success", podcast_count=len(data), total=total)
        return {
            "data": data,
            "total": total,
            "limit": limit,
            "offset": offset
        }

    # Implement get_public_podcast_details() and get_public_episode_details()
    # See DD-17 for complete specifications
```

**Run Unit Tests** (should PASS now):
```bash
pytest tests/unit/services/test_public_podcast_service.py -v
```

**Expected Output**:
```
tests/unit/services/test_public_podcast_service.py::test_list_public_podcasts_returns_only_public PASSED
... (10 tests passed)
```

---

### Phase 4: Implement Public Podcast API Endpoints (2 hours)

**File**: `backend/app/api/v1/public_podcasts.py`

```python
"""
Public Podcast API endpoints (no authentication required).
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db_session
from app.services.public_podcast_service import PublicPodcastService
from app.schemas.public_podcast import (
    PublicPodcastListResponse,
    PublicPodcastDetails,
    PublicEpisodeDetails
)
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(tags=["public"])

@router.get(
    "/public/podcasts",
    response_model=PublicPodcastListResponse,
    summary="List public sample podcasts",
    description="""
    Returns list of public sample podcasts for unregistered users to preview.
    No authentication required.
    """,
    response_description="List of public podcasts"
)
async def list_public_podcasts(
    limit: int = Query(20, ge=1, le=100, description="Results per page"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    db: AsyncSession = Depends(get_db_session)
):
    """List public sample podcasts (no auth required)"""
    logger.info("api_list_public_podcasts", limit=limit, offset=offset)

    service = PublicPodcastService(db)
    result = await service.list_public_podcasts(limit=limit, offset=offset)

    return result

# Implement remaining endpoints:
# - GET /public/podcasts/{podcast_id}
# - GET /public/podcasts/{podcast_id}/episodes/{episode_id}
```

**Update main.py**:
```python
# backend/app/main.py
from app.api.v1 import public_podcasts

app.include_router(public_podcasts.router, prefix="/api/v1")
```

**Run Integration Tests** (should PASS now):
```bash
pytest tests/integration/test_public_podcasts_api.py -v
```

---

### Phase 5: Implement User Podcast Management (6 hours)

[Similar structure to Phases 3-4, implement user podcast service and API endpoints]

**Files to create/modify**:
- `backend/app/services/user_podcast_service.py` (or extend existing `podcast_service.py`)
- `backend/app/api/v1/user_podcasts.py`
- `backend/app/schemas/user_podcast.py`

**Endpoints**:
1. `GET /api/v1/users/me/podcasts`
2. `GET /api/v1/users/me/podcasts/search`
3. `POST /api/v1/users/me/podcasts`
4. `GET /api/v1/users/me/podcasts/scheduled`
5. `POST /api/v1/users/me/podcasts/{podcast_id}/topics`
6. `DELETE /api/v1/users/me/podcasts/{podcast_id}/topics/{topic_id}`

**Critical Security Requirement**:
```python
# ALWAYS filter by user_id from JWT token, NEVER from request body
current_user = Depends(get_current_user)  # Extract user from JWT
podcasts = await service.get_user_podcasts(user_id=current_user.user_id)
```

---

### Phase 6: Implement Caster Management (4 hours)

**Files to create**:
- `backend/app/services/caster_reference_service.py`
- `backend/app/api/v1/caster_reference.py`
- `backend/app/schemas/caster_reference.py`

**Endpoints**:
1. `GET /api/v1/casters/reference`
2. `POST /api/v1/users/me/podcasts/{podcast_id}/casters`
3. `PATCH /api/v1/users/me/podcasts/{podcast_id}/casters/{caster_id}`

**Business Logic**:
- Copy caster details from `casters_reference` to `casters` table
- Apply custom `voice_speed` and `voice_pitch` parameters
- Maximum 4 casters per podcast
- No duplicate caster assignments

---

### Phase 7: Implement User Profile Management (3 hours)

**Files to modify** (may already exist):
- `backend/app/services/user_service.py`
- `backend/app/api/routes/users.py`
- `backend/app/schemas/user.py`

**Endpoints** (verify/add):
1. `GET /api/v1/users/me`
2. `PATCH /api/v1/users/me`
3. `POST /api/v1/users/me/change-password`
4. `DELETE /api/v1/users/me`

**Password Change Logic**:
```python
# Verify current password
if not verify_password(request.current_password, user.hashed_password):
    raise HTTPException(status_code=401, detail="Current password is incorrect")

# Hash new password
hashed = hash_password(request.new_password)
user.hashed_password = hashed

# Invalidate all sessions except current
await session_service.invalidate_user_sessions(user.user_id, except_session=current_session_id)
```

---

### Phase 8: Security & Observability (2 hours)

#### Prometheus Metrics

**File**: `backend/app/core/dd17_metrics.py`

```python
from prometheus_client import Counter, Histogram

# Public podcast metrics
public_podcasts_requests = Counter(
    "public_podcasts_requests_total",
    "Total public podcast API requests",
    ["endpoint", "status_code"]
)

public_podcasts_response_time = Histogram(
    "public_podcasts_response_seconds",
    "Public podcast API response time",
    ["endpoint"]
)

# User podcast metrics
user_podcasts_requests = Counter(
    "user_podcasts_requests_total",
    "Total user podcast API requests",
    ["endpoint", "status_code", "user_id"]
)

# Caster assignment metrics
caster_assignments_total = Counter(
    "caster_assignments_total",
    "Total caster assignments to podcasts",
    ["voice_provider"]
)
```

#### Structured Logging

**Add to all service methods**:
```python
from app.core.logging import get_logger

logger = get_logger(__name__)

async def create_podcast(self, user_id: int, request: CreatePodcastRequest):
    logger.info(
        "create_podcast_start",
        user_id=user_id,
        podcast_title=request.title,
        language=request.language_code
    )

    try:
        # Implementation...
        logger.info(
            "create_podcast_success",
            user_id=user_id,
            podcast_id=podcast.podcast_id
        )
        return podcast
    except Exception as e:
        logger.error(
            "create_podcast_failed",
            user_id=user_id,
            error=str(e)
        )
        raise
```

---

### Phase 9: Testing & Validation (3 hours)

#### Run Full Test Suite

```bash
# All tests with coverage
pytest tests/ -v --cov=backend --cov-report=html --cov-report=term-missing

# Expected: 110 tests passing, 80%+ coverage
```

#### Manual Testing Scenarios

**Scenario 1: Public Podcast Access (No Auth)**
```bash
# List public podcasts
curl http://localhost:8000/api/v1/public/podcasts

# Get podcast details
curl http://localhost:8000/api/v1/public/podcasts/1

# Get episode details
curl http://localhost:8000/api/v1/public/podcasts/1/episodes/501
```

**Scenario 2: User Creates Podcast (With Auth)**
```bash
# Login to get JWT token
TOKEN=$(curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"password123"}' \
  | jq -r '.access_token')

# Create podcast
curl -X POST http://localhost:8000/api/v1/users/me/podcasts \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "My Tech Podcast",
    "language_code": "en",
    "target_duration_minutes": 30,
    "schedule": {"frequency": "daily", "time_of_day": "06:00"},
    "casters": [{"caster_ref_id": 1, "voice_speed": 110}],
    "rss_sources": [{"rss_id": 1}]
  }'
```

**Scenario 3: Authorization Test (Should Fail)**
```bash
# Try to access another user's podcast
curl -X POST http://localhost:8000/api/v1/users/me/podcasts/999/topics \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"topic_title": "Test Topic"}'

# Expected: 403 Forbidden (user does not own podcast_id=999)
```

---

## Success Criteria

You are DONE when ALL of the following are true:

**Functional**:
- ✅ 15 API endpoints implemented and working
- ✅ New `casters_reference` table with seed data
- ✅ Public podcasts accessible without authentication
- ✅ User-scoped data access enforced (CRITICAL)
- ✅ Caster assignment with custom TTS parameters working
- ✅ Manual topic management working

**Testing**:
- ✅ 110 tests passing (47 unit + 38 integration + 15 security + 10 edge cases)
- ✅ 80%+ test coverage verified
- ✅ No skipped tests
- ✅ All edge cases covered

**Security**:
- ✅ JWT authentication on all user-scoped endpoints
- ✅ User can ONLY access their own data (CRITICAL)
- ✅ Public APIs ONLY return `is_public=true` podcasts
- ✅ Input validation with Pydantic
- ✅ SQL injection prevention (SQLAlchemy ORM only)
- ✅ No sensitive data in logs

**Quality**:
- ✅ Type hints on all functions
- ✅ Docstrings on all public methods
- ✅ No TODO comments
- ✅ Linting passes (ruff, black, mypy)
- ✅ Structured logging implemented
- ✅ Prometheus metrics implemented

**Documentation**:
- ✅ `docs/db_datamodel.md` updated with `casters_reference` table
- ✅ `docs/api-design.md` updated with new endpoints (optional, auto-generated OpenAPI preferred)

---

## Common Pitfalls to Avoid

1. **Don't skip TDD**: Write tests FIRST, then implementation
2. **Don't trust user_id from request body**: ALWAYS use JWT token for user_id
3. **Don't return user-owned podcasts in public APIs**: Only `is_public=true`
4. **Don't skip authorization checks**: Every user-scoped endpoint must verify ownership
5. **Don't allow more than 4 casters per podcast**: Enforce maximum limit
6. **Don't hard-delete topics**: Soft delete (set `status='archived'`)

---

## Time Breakdown

| Phase | Description | Time |
|-------|-------------|------|
| 1 | Database Schema Changes | 2h |
| 2 | TDD - Write Tests FIRST | 4h |
| 3 | Implement Public Podcast Service | 4h |
| 4 | Implement Public Podcast API | 2h |
| 5 | Implement User Podcast Management | 6h |
| 6 | Implement Caster Management | 4h |
| 7 | Implement User Profile Management | 3h |
| 8 | Security & Observability | 2h |
| 9 | Testing & Validation | 3h |
| **Total** | | **30h** |

---

## References

- **Design Document**: `docs/design/DD-17-Api-Enhancements.md` (complete specification, 1600 lines)
- **Database Schema**: `docs/db_datamodel.md` (tables: podcasts, casters, episodes, topics, users)
- **API Design**: `docs/api-design.md` (existing API patterns)
- **TDD Methodology**: `CLAUDE.md` (TDD requirements, quality standards)

---

**Remember**: Quality over speed. A well-tested, properly implemented feature with strict authorization is worth more than a rushed, insecure one.

Good luck! 🚀
