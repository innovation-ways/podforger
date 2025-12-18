# Implementation Prompt: F091 - Landing Page Enhancement (Backend)

**Feature ID**: F091
**Design Document**: `docs/design/DD-F091-Landing-Page-Enhancement.md`
**Target Agent**: AI Backend Developer Agent
**Created**: 2025-12-18
**Workflow**: Workflow A - Phase 3 (Implementation)

---

## AI Development Strategy Context

This prompt follows the AI Development Strategy. For detailed agent behavior, reference:
- **Backend Implementation Agent**: `docs/prompts/agents/04_BACKEND_IMPLEMENTATION_AGENT.md`

**Key Requirements**:
- Contract-Driven TDD (Test strategy -> Scaffolding -> Implementation)
- Type safety enforcement (Pydantic models)
- Complete implementations only (no TODOs, no stubs)
- 85%+ code coverage

---

## Mission

You are an **AI Backend Developer Agent** implementing the backend portion of F091 - Landing Page Enhancement.

**Scope**: Database migrations + API endpoint + Model updates

**Read These Documents Completely**:
1. Design Document: `docs/design/DD-F091-Landing-Page-Enhancement.md`
2. PodForger Guidelines: `CLAUDE.md`
3. AI Development Guideline: `docs/AI_DEVELOPMENT_GUIDELINE.md`
4. Database Schema: `docs/db_datamodel.md`
5. API Design: `docs/api-design.md`

---

## Implementation Tasks

### Task 1: Create Migration - Add landing_page_eligible to podcasts

**File**: `backend/alembic/versions/2025_12_18_XXXX_f091_add_landing_page_eligible.py`

```python
"""F091: Add landing_page_eligible to podcasts table

Revision ID: [auto-generated]
Revises: [current head]
Create Date: 2025-12-18 XX:XX:XX.XXXXXX
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = '[auto-generated]'
down_revision = '[current head]'
branch_labels = None
depends_on = None

def upgrade() -> None:
    # Add column with default FALSE
    op.add_column('podcasts',
        sa.Column('landing_page_eligible', sa.Boolean(),
                  nullable=False, server_default='false'))

    # Create partial index for efficient queries
    op.create_index('idx_podcasts_landing_eligible', 'podcasts',
                    ['landing_page_eligible'],
                    postgresql_where=sa.text("landing_page_eligible = true"))

def downgrade() -> None:
    op.drop_index('idx_podcasts_landing_eligible', table_name='podcasts')
    op.drop_column('podcasts', 'landing_page_eligible')
```

### Task 2: Create Migration - Remove tier constraint from subscriptions

**File**: `backend/alembic/versions/2025_12_18_XXXX_f091_remove_tier_constraint.py`

```python
"""F091: Remove tier constraint from subscriptions for flexible tier management

Revision ID: [auto-generated]
Revises: [previous migration]
Create Date: 2025-12-18 XX:XX:XX.XXXXXX
"""
from alembic import op
import sqlalchemy as sa

revision = '[auto-generated]'
down_revision = '[previous migration]'
branch_labels = None
depends_on = None

def upgrade() -> None:
    # Remove restrictive tier constraint to allow any tier value
    op.drop_constraint('valid_tier', 'subscriptions', type_='check')

def downgrade() -> None:
    # Restore constraint (NOTE: may fail if non-conforming data exists)
    op.create_check_constraint(
        'valid_tier',
        'subscriptions',
        "tier IN ('free', 'pro')"
    )
```

### Task 3: Update Podcast Model

**File**: `backend/app/models/podcast.py`

Add the new column to the Podcast model:

```python
landing_page_eligible: Mapped[bool] = mapped_column(
    Boolean, default=False, nullable=False,
    doc="Whether podcast appears on public landing page"
)
```

### Task 4: Update Billing Model

**File**: `backend/app/models/billing.py`

Remove the CheckConstraint for tier (approximately line 164):

```python
# REMOVE THIS LINE:
# CheckConstraint("tier IN ('free', 'pro')", name="valid_tier"),
```

### Task 5: Update Podcast Schemas

**File**: `backend/app/schemas/podcast.py`

Add `landing_page_eligible` to relevant schemas:

```python
class PodcastBase(BaseModel):
    # ... existing fields ...
    landing_page_eligible: bool = False

class LandingPageEpisode(BaseModel):
    episode_id: int
    title: str
    description: str | None
    duration_seconds: int | None
    audio_url: str
    published_at: datetime

class LandingPagePodcast(BaseModel):
    podcast_id: int
    title: str
    description: str | None
    cover_image_url: str | None
    subscriber_count: int
    total_play_count: int
    latest_episode: LandingPageEpisode | None

class LandingPageResponse(BaseModel):
    podcasts: list[LandingPagePodcast]
    total: int
```

### Task 6: Add API Endpoint

**File**: `backend/app/api/v1/public_podcasts.py`

Add the new endpoint:

```python
@router.get("/landing-page", response_model=LandingPageResponse)
async def get_landing_page_podcasts(
    db: AsyncSession = Depends(get_db_session)
) -> LandingPageResponse:
    """
    Get podcasts featured on the landing page with their latest episodes.

    Public endpoint - no authentication required.
    Returns podcasts where landing_page_eligible=TRUE, is_public=TRUE, status='active'.
    """
    service = PublicPodcastService(db)
    podcasts = await service.get_landing_page_podcasts()
    return LandingPageResponse(podcasts=podcasts, total=len(podcasts))
```

### Task 7: Add Service Method

**File**: `backend/app/services/public_podcast_service.py`

Add the service method:

```python
async def get_landing_page_podcasts(self, limit: int = 10) -> list[LandingPagePodcast]:
    """
    Get podcasts marked for landing page display with their latest completed episode.

    Args:
        limit: Maximum number of podcasts to return (default 10)

    Returns:
        List of LandingPagePodcast objects with latest episode info
    """
    # Query podcasts with landing_page_eligible=True, is_public=True, status='active'
    # Use lateral join to get only the latest completed episode per podcast
    # Order by updated_at DESC
    # Limit to specified count
    pass  # Implementation required
```

---

## Test Requirements

### Unit Tests

**File**: `backend/tests/unit/api/test_public_podcasts_landing.py`

Write tests FIRST (RED phase), then implement (GREEN phase):

```python
import pytest
from httpx import AsyncClient

class TestLandingPagePodcasts:

    async def test_get_landing_page_podcasts_empty(
        self, async_client: AsyncClient, db_session
    ):
        """Returns empty list when no eligible podcasts exist"""
        response = await async_client.get("/api/v1/public/podcasts/landing-page")
        assert response.status_code == 200
        data = response.json()
        assert data["podcasts"] == []
        assert data["total"] == 0

    async def test_get_landing_page_podcasts_with_data(
        self, async_client: AsyncClient, db_session, test_user
    ):
        """Returns eligible podcasts with latest episodes"""
        # Create podcast with landing_page_eligible=True
        # Create completed episode
        # Assert returns correct data
        pass

    async def test_excludes_ineligible_podcasts(
        self, async_client: AsyncClient, db_session, test_user
    ):
        """Excludes podcasts with landing_page_eligible=False"""
        pass

    async def test_excludes_private_podcasts(
        self, async_client: AsyncClient, db_session, test_user
    ):
        """Excludes private podcasts even if landing_page_eligible=True"""
        pass

    async def test_excludes_archived_podcasts(
        self, async_client: AsyncClient, db_session, test_user
    ):
        """Excludes archived/deleted podcasts"""
        pass

    async def test_returns_latest_episode_only(
        self, async_client: AsyncClient, db_session, test_user
    ):
        """Returns only the most recent completed episode per podcast"""
        pass

    async def test_limits_results(
        self, async_client: AsyncClient, db_session, test_user
    ):
        """Limits results to maximum 10 podcasts"""
        pass

    async def test_no_authentication_required(
        self, async_client: AsyncClient, db_session
    ):
        """Endpoint is accessible without authentication"""
        response = await async_client.get("/api/v1/public/podcasts/landing-page")
        assert response.status_code == 200
```

### Integration Tests

**File**: `backend/tests/integration/api/test_public_podcasts_landing_api.py`

```python
class TestLandingPagePodcastsIntegration:

    async def test_full_landing_page_flow(self, async_client, db_session, test_user):
        """End-to-end test of landing page podcast retrieval"""
        pass

    async def test_cover_image_url_format(self, async_client, db_session, test_user):
        """Cover image URLs are correctly formatted"""
        pass

    async def test_audio_url_format(self, async_client, db_session, test_user):
        """Audio URLs are correctly formatted"""
        pass
```

---

## TDD Workflow

1. **RED Phase**: Write all tests above - they should FAIL initially
2. **GREEN Phase**: Implement minimal code to pass tests
3. **REFACTOR Phase**: Clean up code while tests still pass

---

## Critical Requirements

- [ ] TDD followed (tests written FIRST)
- [ ] Both migrations created and tested (upgrade + downgrade)
- [ ] Podcast model updated with new column
- [ ] Billing model constraint removed
- [ ] Schemas created for landing page response
- [ ] API endpoint implemented and documented
- [ ] Service method implemented with proper query
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage >= 85%
- [ ] No linting errors (`ruff check backend/`)
- [ ] No type errors (`mypy backend/`)

---

## Verification Commands

```bash
# Create migrations
alembic revision -m "F091: Add landing_page_eligible"
alembic revision -m "F091: Remove tier constraint"

# Test migrations
alembic upgrade head
alembic downgrade -2
alembic upgrade head

# Run tests
pytest backend/tests/unit/api/test_public_podcasts_landing.py -v
pytest backend/tests/integration/api/test_public_podcasts_landing_api.py -v

# Check coverage
pytest --cov=backend --cov-report=term-missing

# Lint and type check
ruff check backend/
mypy backend/
```

---

## Deliverables

1. Two Alembic migrations (tested with upgrade/downgrade)
2. Updated `backend/app/models/podcast.py`
3. Updated `backend/app/models/billing.py`
4. Updated `backend/app/schemas/podcast.py`
5. Updated `backend/app/api/v1/public_podcasts.py`
6. Updated `backend/app/services/public_podcast_service.py`
7. Test files with 85%+ coverage
8. Implementation report: `docs/reports/F091-backend-implementation-report.md`

---

**Prompt End**
