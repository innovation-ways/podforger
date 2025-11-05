# DD-F004 Implementation Prompt: Podcast Management & CRUD

**Module**: Frontend Module 4 - Podcast Management & CRUD
**Implementation Type**: Full-Stack Feature (Frontend + Backend + Database)
**Estimated Time**: 18-20 days (3-4 weeks)
**Test-Driven Development**: MANDATORY - Write tests FIRST, then implementation

---

## Overview

You are implementing **Module 4: Podcast Management & CRUD** for PodForger. This is a complex module involving:
- 5-step podcast creation wizard with file upload
- Podcast list page with filtering
- Podcast detail page with statistics
- Edit functionality reusing wizard
- New database tables for content areas
- Backend API endpoints for CRUD operations

**CRITICAL**: Follow strict TDD methodology - write all Playwright tests FIRST for each feature before implementing components.

---

## Required Reading

1. **`CLAUDE.md`** - TDD requirements, 80%+ coverage mandate
2. **`docs/frontend-architecture.md`** - Project structure, tech stack
3. **`docs/design/DD-F004-Podcast-Management.md`** - COMPLETE specification (this is your bible)
4. **`docs/db_datamodel.md`** - Existing database schema

---

## Implementation Phases

### Phase 1: Database & Backend API (3 days)

This phase sets up the data layer before any frontend work.

#### 🔴 RED: Write Backend Tests First

**File**: `backend/tests/test_content_areas.py`
```python
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_get_content_areas_returns_active_areas(client: AsyncClient):
    """Should return only active content areas ordered by display_order"""
    response = await client.get("/api/v1/content-areas")

    assert response.status_code == 200
    data = response.json()

    assert len(data) > 0
    assert all(area['is_active'] for area in data)
    assert data[0]['display_order'] <= data[1]['display_order']  # Ordered

@pytest.mark.asyncio
async def test_get_content_area_by_id(client: AsyncClient):
    """Should return single content area by ID"""
    response = await client.get("/api/v1/content-areas/1")

    assert response.status_code == 200
    data = response.json()

    assert data['content_area_id'] == 1
    assert 'name' in data
    assert 'slug' in data
```

**File**: `backend/tests/test_podcasts.py`
```python
@pytest.mark.asyncio
async def test_create_podcast_with_content_areas(client: AsyncClient, test_user_token: str):
    """Should create podcast with selected content areas"""
    podcast_data = {
        "title": "Test Podcast",
        "description": "A test podcast description",
        "language": "en",
        "target_duration_minutes": 20,
        "segment_mix": {
            "include_intro": True,
            "include_news": True,
            "include_topics": True,
            "include_outro": True
        },
        "episode_frequency": "weekly",
        "publication_schedule": {
            "day_of_week": 1,
            "time_of_day": "09:00"
        },
        "host_caster_id": 1,
        "guest_caster_ids": [2],
        "content_area_ids": [1, 2, 3],  # 3 content areas
        "status": "active"
    }

    response = await client.post(
        "/api/v1/podcasts",
        json=podcast_data,
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 201
    data = response.json()

    assert data['title'] == "Test Podcast"
    assert len(data['content_areas']) == 3
    assert data['status'] == "active"

@pytest.mark.asyncio
async def test_create_podcast_validates_content_area_limits(client: AsyncClient, test_user_token: str):
    """Should reject podcast with more than 5 content areas"""
    podcast_data = {
        # ... other required fields ...
        "content_area_ids": [1, 2, 3, 4, 5, 6],  # 6 areas (invalid)
    }

    response = await client.post(
        "/api/v1/podcasts",
        json=podcast_data,
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 422
    assert "Maximum 5 content areas" in response.json()['detail']

@pytest.mark.asyncio
async def test_upload_podcast_cover_image(client: AsyncClient, test_user_token: str):
    """Should upload cover image and return URL"""
    # Create test image file
    from io import BytesIO
    from PIL import Image

    img = Image.new('RGB', (1400, 1400), color='red')
    img_bytes = BytesIO()
    img.save(img_bytes, format='JPEG')
    img_bytes.seek(0)

    files = {"file": ("cover.jpg", img_bytes, "image/jpeg")}

    response = await client.post(
        "/api/v1/podcasts/upload-cover",
        files=files,
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 200
    data = response.json()

    assert 'url' in data
    assert data['url'].startswith('http')

@pytest.mark.asyncio
async def test_toggle_podcast_status(client: AsyncClient, test_user_token: str, test_podcast: dict):
    """Should toggle podcast between active and archived"""
    podcast_id = test_podcast['podcast_id']

    # Archive
    response = await client.patch(
        f"/api/v1/podcasts/{podcast_id}/status",
        json={"status": "archived"},
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 200
    assert response.json()['status'] == "archived"

    # Reactivate
    response = await client.patch(
        f"/api/v1/podcasts/{podcast_id}/status",
        json={"status": "active"},
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 200
    assert response.json()['status'] == "active"
```

#### 🟢 GREEN: Implement Database Migrations

**File**: `backend/database/migrations/019_add_content_areas.py`
```python
"""Add content areas tables

Revision ID: 019
Revises: 018
Create Date: 2025-10-31
"""

from alembic import op
import sqlalchemy as sa

revision = '019'
down_revision = '018'
branch_labels = None
depends_on = None

def upgrade():
    # Create content_areas table
    op.create_table(
        'content_areas',
        sa.Column('content_area_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(100), nullable=False, unique=True),
        sa.Column('slug', sa.String(100), nullable=False, unique=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('icon_name', sa.String(50), nullable=True),
        sa.Column('display_order', sa.Integer(), server_default='0'),
        sa.Column('is_active', sa.Boolean(), server_default='true'),
        sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.PrimaryKeyConstraint('content_area_id')
    )

    # Create podcast_content_areas junction table
    op.create_table(
        'podcast_content_areas',
        sa.Column('podcast_content_area_id', sa.Integer(), nullable=False),
        sa.Column('podcast_id', sa.Integer(), nullable=False),
        sa.Column('content_area_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.ForeignKeyConstraint(['podcast_id'], ['podcasts.podcast_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['content_area_id'], ['content_areas.content_area_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('podcast_content_area_id'),
        sa.UniqueConstraint('podcast_id', 'content_area_id')
    )

    # Create content_area_rss_sources junction table
    op.create_table(
        'content_area_rss_sources',
        sa.Column('content_area_rss_source_id', sa.Integer(), nullable=False),
        sa.Column('content_area_id', sa.Integer(), nullable=False),
        sa.Column('rss_source_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.ForeignKeyConstraint(['content_area_id'], ['content_areas.content_area_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['rss_source_id'], ['rss_sources.rss_source_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('content_area_rss_source_id'),
        sa.UniqueConstraint('content_area_id', 'rss_source_id')
    )

    # Create indexes
    op.create_index('idx_podcast_content_areas_podcast', 'podcast_content_areas', ['podcast_id'])
    op.create_index('idx_podcast_content_areas_content_area', 'podcast_content_areas', ['content_area_id'])
    op.create_index('idx_content_area_rss_sources_area', 'content_area_rss_sources', ['content_area_id'])
    op.create_index('idx_content_area_rss_sources_rss', 'content_area_rss_sources', ['rss_source_id'])

    # Add columns to podcasts table
    op.add_column('podcasts', sa.Column('cover_image_url', sa.String(500), nullable=True))
    op.add_column('podcasts', sa.Column('status', sa.String(20), server_default='active'))
    op.add_column('podcasts', sa.Column('archived_at', sa.TIMESTAMP(), nullable=True))

    # Add check constraint for status
    op.create_check_constraint(
        'podcasts_status_check',
        'podcasts',
        "status IN ('active', 'archived')"
    )

    # Seed initial content areas
    op.execute("""
        INSERT INTO content_areas (name, slug, description, icon_name, display_order, is_active) VALUES
        ('Tech & AI', 'tech-ai', 'Technology news, artificial intelligence, and software development', 'tech', 1, true),
        ('Gardening', 'gardening', 'Gardening tips, plant care, and landscaping', 'gardening', 2, true),
        ('Home Renovations', 'home-renovations', 'DIY home improvement, renovation projects, and interior design', 'home', 3, true),
        ('Finance & Investing', 'finance-investing', 'Personal finance, stock market, and investment strategies', 'finance', 4, true),
        ('Health & Fitness', 'health-fitness', 'Wellness, exercise, nutrition, and mental health', 'health', 5, true),
        ('Business & Entrepreneurship', 'business-entrepreneurship', 'Startups, business strategies, and entrepreneurial insights', 'business', 6, true);
    """)

def downgrade():
    op.drop_index('idx_content_area_rss_sources_rss')
    op.drop_index('idx_content_area_rss_sources_area')
    op.drop_index('idx_podcast_content_areas_content_area')
    op.drop_index('idx_podcast_content_areas_podcast')

    op.drop_table('content_area_rss_sources')
    op.drop_table('podcast_content_areas')
    op.drop_table('content_areas')

    op.drop_constraint('podcasts_status_check', 'podcasts')
    op.drop_column('podcasts', 'archived_at')
    op.drop_column('podcasts', 'status')
    op.drop_column('podcasts', 'cover_image_url')
```

#### 🟢 GREEN: Implement SQLAlchemy Models

**File**: `backend/app/models/content_area.py`
```python
from sqlalchemy import Column, Integer, String, Text, Boolean, TIMESTAMP
from sqlalchemy.orm import relationship
from backend.app.models.base import Base

class ContentArea(Base):
    """Content area model for user-facing topic selection"""
    __tablename__ = "content_areas"

    content_area_id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, unique=True)
    slug = Column(String(100), nullable=False, unique=True)
    description = Column(Text)
    icon_name = Column(String(50))
    display_order = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP, server_default=sa.text('CURRENT_TIMESTAMP'))
    updated_at = Column(TIMESTAMP, server_default=sa.text('CURRENT_TIMESTAMP'), onupdate=sa.text('CURRENT_TIMESTAMP'))

    # Relationships
    podcasts = relationship("Podcast", secondary="podcast_content_areas", back_populates="content_areas")
    rss_sources = relationship("RSSSource", secondary="content_area_rss_sources", back_populates="content_areas")
```

**Update**: `backend/app/models/podcast.py`
```python
# Add to Podcast model
cover_image_url = Column(String(500))
status = Column(String(20), default='active')
archived_at = Column(TIMESTAMP)

# Add relationship
content_areas = relationship("ContentArea", secondary="podcast_content_areas", back_populates="podcasts")
```

#### 🟢 GREEN: Implement Backend API Endpoints

**File**: `backend/app/api/v1/content_areas.py`
```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from backend.app.core.database import get_db
from backend.app.models.content_area import ContentArea
from backend.app.schemas.content_area import ContentAreaResponse
from sqlalchemy import select

router = APIRouter()

@router.get("/content-areas", response_model=List[ContentAreaResponse])
async def get_content_areas(
    db: AsyncSession = Depends(get_db)
):
    """Get all active content areas ordered by display_order"""
    stmt = (
        select(ContentArea)
        .where(ContentArea.is_active == True)
        .order_by(ContentArea.display_order)
    )

    result = await db.execute(stmt)
    content_areas = result.scalars().all()

    return content_areas

@router.get("/content-areas/{content_area_id}", response_model=ContentAreaResponse)
async def get_content_area(
    content_area_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get single content area by ID"""
    stmt = select(ContentArea).where(ContentArea.content_area_id == content_area_id)
    result = await db.execute(stmt)
    content_area = result.scalar_one_or_none()

    if not content_area:
        raise HTTPException(status_code=404, detail="Content area not found")

    return content_area
```

**File**: `backend/app/api/v1/podcasts.py` (UPDATE existing)
```python
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from backend.app.core.database import get_db
from backend.app.models.podcast import Podcast
from backend.app.models.podcast_content_area import PodcastContentArea
from backend.app.schemas.podcast import (
    PodcastCreateRequest,
    PodcastUpdateRequest,
    PodcastResponse,
    PodcastDetailResponse,
    PodcastStatusUpdate,
    CoverImageUploadResponse
)
from backend.app.core.auth import get_current_user
from backend.app.core.storage import upload_podcast_cover
import sqlalchemy as sa

router = APIRouter()

@router.post("/podcasts/upload-cover", response_model=CoverImageUploadResponse)
async def upload_cover_image(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """Upload podcast cover image and return URL"""
    # Validate file type
    if file.content_type not in ['image/jpeg', 'image/png', 'image/webp']:
        raise HTTPException(
            status_code=400,
            detail="File must be JPEG, PNG, or WebP"
        )

    # Validate file size (5MB max)
    contents = await file.read()
    if len(contents) > 5 * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail="File must be less than 5MB"
        )

    # Upload to storage (S3 or local filesystem)
    url = await upload_podcast_cover(contents, file.content_type, current_user.user_id)

    return {"url": url}

@router.post("/podcasts", response_model=PodcastResponse, status_code=status.HTTP_201_CREATED)
async def create_podcast(
    podcast_data: PodcastCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create new podcast with content areas"""
    # Validate content area count (1-5)
    if len(podcast_data.content_area_ids) < 1 or len(podcast_data.content_area_ids) > 5:
        raise HTTPException(
            status_code=422,
            detail="Must select between 1 and 5 content areas"
        )

    # Validate unique title per user
    stmt = select(Podcast).where(
        Podcast.user_id == current_user.user_id,
        Podcast.title == podcast_data.title
    )
    existing = await db.execute(stmt)
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=422,
            detail="You already have a podcast with this title"
        )

    # Create podcast
    podcast = Podcast(
        user_id=current_user.user_id,
        title=podcast_data.title,
        description=podcast_data.description,
        language=podcast_data.language,
        cover_image_url=podcast_data.cover_image_url,
        target_duration_minutes=podcast_data.target_duration_minutes,
        segment_mix=podcast_data.segment_mix.dict(),
        episode_frequency=podcast_data.episode_frequency,
        publication_schedule=podcast_data.publication_schedule.dict() if podcast_data.publication_schedule else None,
        host_caster_id=podcast_data.host_caster_id,
        guest_caster_ids=podcast_data.guest_caster_ids,
        status=podcast_data.status
    )

    db.add(podcast)
    await db.flush()

    # Add content areas
    for content_area_id in podcast_data.content_area_ids:
        pca = PodcastContentArea(
            podcast_id=podcast.podcast_id,
            content_area_id=content_area_id
        )
        db.add(pca)

    await db.commit()
    await db.refresh(podcast)

    return podcast

@router.get("/podcasts", response_model=List[PodcastResponse])
async def get_podcasts(
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all user's podcasts with optional status filter"""
    stmt = select(Podcast).where(Podcast.user_id == current_user.user_id)

    if status:
        stmt = stmt.where(Podcast.status == status)

    stmt = stmt.order_by(Podcast.created_at.desc())

    result = await db.execute(stmt)
    podcasts = result.scalars().all()

    return podcasts

@router.get("/podcasts/{podcast_id}", response_model=PodcastDetailResponse)
async def get_podcast(
    podcast_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get single podcast with full details"""
    stmt = (
        select(Podcast)
        .where(
            Podcast.podcast_id == podcast_id,
            Podcast.user_id == current_user.user_id
        )
        .options(
            sa.orm.selectinload(Podcast.content_areas),
            sa.orm.selectinload(Podcast.host_caster),
            sa.orm.selectinload(Podcast.guest_casters)
        )
    )

    result = await db.execute(stmt)
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(status_code=404, detail="Podcast not found")

    # Get episode statistics
    episode_stats = await get_podcast_episode_stats(db, podcast_id)

    return {
        **podcast.__dict__,
        "episode_stats": episode_stats
    }

@router.put("/podcasts/{podcast_id}", response_model=PodcastResponse)
async def update_podcast(
    podcast_id: int,
    podcast_data: PodcastUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update existing podcast"""
    stmt = select(Podcast).where(
        Podcast.podcast_id == podcast_id,
        Podcast.user_id == current_user.user_id
    )
    result = await db.execute(stmt)
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(status_code=404, detail="Podcast not found")

    # Update fields
    for field, value in podcast_data.dict(exclude_unset=True).items():
        if field != 'content_area_ids':
            setattr(podcast, field, value)

    # Update content areas if provided
    if podcast_data.content_area_ids is not None:
        # Delete existing associations
        await db.execute(
            sa.delete(PodcastContentArea).where(
                PodcastContentArea.podcast_id == podcast_id
            )
        )

        # Add new associations
        for content_area_id in podcast_data.content_area_ids:
            pca = PodcastContentArea(
                podcast_id=podcast_id,
                content_area_id=content_area_id
            )
            db.add(pca)

    await db.commit()
    await db.refresh(podcast)

    return podcast

@router.patch("/podcasts/{podcast_id}/status", response_model=PodcastResponse)
async def toggle_podcast_status(
    podcast_id: int,
    status_update: PodcastStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Toggle podcast status between active and archived"""
    stmt = select(Podcast).where(
        Podcast.podcast_id == podcast_id,
        Podcast.user_id == current_user.user_id
    )
    result = await db.execute(stmt)
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(status_code=404, detail="Podcast not found")

    podcast.status = status_update.status

    if status_update.status == 'archived':
        podcast.archived_at = sa.func.now()
    else:
        podcast.archived_at = None

    await db.commit()
    await db.refresh(podcast)

    return podcast

@router.delete("/podcasts/{podcast_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_podcast(
    podcast_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete podcast (cascades to episodes, segments, etc.)"""
    stmt = select(Podcast).where(
        Podcast.podcast_id == podcast_id,
        Podcast.user_id == current_user.user_id
    )
    result = await db.execute(stmt)
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(status_code=404, detail="Podcast not found")

    await db.delete(podcast)
    await db.commit()

async def get_podcast_episode_stats(db: AsyncSession, podcast_id: int):
    """Helper to get episode statistics"""
    stmt = sa.text("""
        SELECT
            COUNT(*) as total,
            SUM(CASE WHEN status = 'published' THEN 1 ELSE 0 END) as published,
            SUM(CASE WHEN status = 'draft' THEN 1 ELSE 0 END) as draft,
            SUM(CASE WHEN status LIKE '%generating%' OR status LIKE '%processing%' THEN 1 ELSE 0 END) as generating
        FROM episodes
        WHERE podcast_id = :podcast_id
    """)

    result = await db.execute(stmt, {"podcast_id": podcast_id})
    row = result.fetchone()

    return {
        "total": row.total or 0,
        "published": row.published or 0,
        "draft": row.draft or 0,
        "generating": row.generating or 0
    }
```

#### 🔵 REFACTOR: Run migrations and verify

```bash
# Run migration
alembic upgrade head

# Verify tables created
psql -d podforger_dev -c "\dt content_areas"
psql -d podforger_dev -c "SELECT * FROM content_areas;"

# Run backend tests
pytest backend/tests/test_content_areas.py -v
pytest backend/tests/test_podcasts.py -v

# All tests should pass
```

---

### Phase 2: Frontend Setup & Mock Data (2 days)

#### Create Type Definitions

**File**: `frontend/lib/types/podcast.ts`
```typescript
export interface Podcast {
  podcastId: number;
  userId: number;
  title: string;
  description: string;
  language: string;
  coverImageUrl?: string;
  status: 'active' | 'archived';
  targetDurationMinutes: number;
  segmentMix: {
    includeIntro: boolean;
    includeNews: boolean;
    includeTopics: boolean;
    includeOutro: boolean;
  };
  episodeFrequency: 'daily' | 'weekly' | 'manual';
  publicationSchedule?: {
    dayOfWeek?: number;
    timeOfDay: string;
  };
  hostCasterId: number;
  guestCasterIds: number[];
  contentAreaIds: number[];
  episodeStats?: {
    total: number;
    published: number;
    draft: number;
    generating: number;
  };
  createdAt: string;
  updatedAt: string;
  archivedAt?: string;
}

export interface ContentArea {
  contentAreaId: number;
  name: string;
  slug: string;
  description: string;
  iconName?: string;
  displayOrder: number;
  isActive: boolean;
}

export interface WizardFormData {
  // Step 1
  title: string;
  description: string;
  language: string;
  coverImageFile?: File;
  coverImagePreview?: string;

  // Step 2
  targetDurationMinutes: number;
  segmentMix: {
    includeIntro: boolean;
    includeNews: boolean;
    includeTopics: boolean;
    includeOutro: boolean;
  };
  episodeFrequency: 'daily' | 'weekly' | 'manual';
  publicationSchedule?: {
    dayOfWeek?: number;
    timeOfDay: string;
  };

  // Step 3
  hostCasterId?: number;
  guestCasterIds: number[];

  // Step 4
  contentAreaIds: number[];
}
```

#### Create Mock Data

**File**: `frontend/lib/mock-data/podcasts.ts`
```typescript
// Copy complete mock data from DD-F004 specification
export const MOCK_PODCASTS = [ /* ... from spec ... */ ];
export const MOCK_CONTENT_AREAS = [ /* ... from spec ... */ ];
```

#### Create Validation Schemas

**File**: `frontend/lib/validation/podcast-schemas.ts`
```typescript
// Copy complete Zod schemas from DD-F004 specification
export const basicInfoSchema = z.object({ /* ... */ });
export const episodeConfigSchema = z.object({ /* ... */ });
export const castersSchema = z.object({ /* ... */ });
export const contentAreasSchema = z.object({ /* ... */ });
```

---

### Phase 3: Podcast List Page (2 days)

#### 🔴 RED: Write Tests FIRST

**File**: `frontend/tests/e2e/podcasts-list.spec.ts`
```typescript
// Copy all 8 tests from DD-F004 specification
test.describe('Podcast List Page', () => {
  test('should display podcast list page header', async ({ page }) => { /* ... */ });
  test('should display podcasts in card grid', async ({ page }) => { /* ... */ });
  // ... 6 more tests ...
});
```

**Run tests** - They will fail (RED):
```bash
npx playwright test tests/e2e/podcasts-list.spec.ts
# Expected: 0/8 pass
```

#### 🟢 GREEN: Implement Components

**File**: `frontend/components/podcasts/PodcastCard.tsx`
```typescript
// Copy complete implementation from DD-F004 specification
export function PodcastCard({ podcast, onClick }: PodcastCardProps) {
  return (
    <Card /* ... complete implementation ... */>
      {/* ... */}
    </Card>
  );
}
```

**File**: `frontend/components/podcasts/PodcastGrid.tsx`
```typescript
export function PodcastGrid({ podcasts }: PodcastGridProps) {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6" data-testid="podcast-grid">
      {podcasts.map(podcast => (
        <PodcastCard
          key={podcast.podcastId}
          podcast={podcast}
          onClick={(id) => router.push(`/podcasts/${id}`)}
        />
      ))}
    </div>
  );
}
```

**File**: `frontend/components/podcasts/NoPodcastsEmptyState.tsx`
```typescript
export function NoPodcastsEmptyState() {
  const router = useRouter();

  return (
    <div className="text-center py-16" data-testid="no-podcasts-empty-state">
      <Mic className="w-24 h-24 mx-auto text-gray-400 mb-4" />

      <h3 className="text-2xl font-semibold mb-2">No podcasts yet</h3>
      <p className="text-gray-600 dark:text-gray-400 mb-6">
        Create your first podcast to get started
      </p>

      <Button onClick={() => router.push('/podcasts/new')}>
        <Plus className="w-5 h-5 mr-2" />
        Create Your First Podcast
      </Button>
    </div>
  );
}
```

**File**: `frontend/app/podcasts/page.tsx`
```typescript
'use client';

import { useState } from 'react';
import { usePodcasts } from '@/lib/hooks/usePodcasts';
import { PodcastGrid } from '@/components/podcasts/PodcastGrid';
import { NoPodcastsEmptyState } from '@/components/podcasts/NoPodcastsEmptyState';
import { Button } from '@/components/ui/button';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Plus } from 'lucide-react';

export default function PodcastsPage() {
  const [statusFilter, setStatusFilter] = useState<'all' | 'active' | 'archived'>('all');

  const { data: podcasts, isLoading } = usePodcasts(
    statusFilter === 'all' ? undefined : { status: statusFilter }
  );

  return (
    <div className="container mx-auto p-6" data-testid="podcasts-page">
      {/* Header */}
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-3xl font-bold">My Podcasts</h1>

        <Button onClick={() => router.push('/podcasts/new')} data-testid="create-podcast-button">
          <Plus className="w-5 h-5 mr-2" />
          Create Podcast
        </Button>
      </div>

      {/* Filter Tabs */}
      <Tabs value={statusFilter} onValueChange={(v: any) => setStatusFilter(v)} className="mb-6" data-testid="podcasts-filter-tabs">
        <TabsList>
          <TabsTrigger value="all">All</TabsTrigger>
          <TabsTrigger value="active">Active</TabsTrigger>
          <TabsTrigger value="archived">Archived</TabsTrigger>
        </TabsList>
      </Tabs>

      {/* Content */}
      {isLoading ? (
        <SkeletonGrid />
      ) : podcasts && podcasts.length > 0 ? (
        <PodcastGrid podcasts={podcasts} />
      ) : (
        <NoPodcastsEmptyState />
      )}
    </div>
  );
}
```

**File**: `frontend/lib/hooks/usePodcasts.ts`
```typescript
// Copy complete implementation from DD-F004 specification
export function usePodcasts(filters?: { status?: 'active' | 'archived' }) {
  return useQuery({ /* ... */ });
}

export function useCreatePodcast() {
  return useMutation({ /* ... */ });
}

export function useUpdatePodcast(podcastId: number) {
  return useMutation({ /* ... */ });
}
```

#### 🔵 REFACTOR: Run Tests & Verify

```bash
npx playwright test tests/e2e/podcasts-list.spec.ts
# Expected: 8/8 pass
```

---

### Phase 4-7: Create Wizard, Detail Page, Edit (Continue pattern)

For each phase:
1. 🔴 **RED**: Write Playwright tests from specification
2. 🟢 **GREEN**: Implement components to pass tests
3. 🔵 **REFACTOR**: Run tests, ensure 100% pass

**Follow DD-F004 specification exactly** for:
- Step 1: Basic Info (CoverImageUpload, validation)
- Step 2: Episode Config (all options, conditional fields)
- Step 3: Casters (CasterCard, selection)
- Step 4: Content Areas (ContentAreaCard, 1-5 limit)
- Step 5: Review (edit any step, submit)
- Podcast Detail Page (header, stats, actions)
- Edit functionality (reuse wizard)

---

## TDD Checklist

### Before Starting Implementation

- [ ] Read DD-F004 design document completely
- [ ] Understand database schema changes
- [ ] Review existing frontend structure
- [ ] Set up test database with seed data

### For Each Feature

- [ ] ✅ Write Playwright tests FIRST (RED)
- [ ] ❌ Run tests - verify they fail
- [ ] ✅ Implement minimal code to pass (GREEN)
- [ ] ✅ Run tests - verify they pass
- [ ] ✅ Refactor for quality (REFACTOR)
- [ ] ✅ Run tests again - still passing
- [ ] ✅ Commit working feature

### Final Verification

- [ ] All 28 Playwright tests passing
- [ ] TypeScript compilation: 0 errors
- [ ] ESLint: 0 errors
- [ ] Backend tests: 100% pass
- [ ] Coverage: ≥80%
- [ ] Accessibility audit passes
- [ ] Dark mode working
- [ ] Mobile responsive (375px, 768px, 1024px)

---

## Key Implementation Notes

### Cover Image Upload Flow

1. User selects image file
2. Frontend validates (type, size)
3. Create preview with `URL.createObjectURL()`
4. On wizard submit:
   - POST `/api/podcasts/upload-cover` with FormData
   - Receive permanent URL
   - Include URL in podcast creation request
5. Clean up object URL on unmount

### Content Area Backend Logic

- User selects content areas via frontend
- Backend stores in `podcast_content_areas` junction table
- Backend-managed `content_area_rss_sources` maps to actual RSS feeds
- Users never see raw RSS feeds (abstraction layer)

### Wizard State Persistence

- Use React state for wizard data
- Keep all form data in single object
- Navigate between steps without losing data
- Only clear state on cancel or successful submission

### Form Validation

- Client-side with Zod schemas
- Server-side duplicate validation (title uniqueness)
- Real-time validation feedback
- Prevent "Next" if current step invalid

---

## Deployment Checklist

- [ ] Run database migrations in production
- [ ] Seed content areas in production database
- [ ] Configure file upload storage (S3 or local)
- [ ] Set environment variables for image URLs
- [ ] Test end-to-end flow in staging
- [ ] Verify CORS for image uploads
- [ ] Monitor error logs on deploy

---

**REMEMBER**: Tests FIRST, implementation SECOND. No exceptions. DD-F004 specification is your complete guide. If anything is unclear, refer back to the specification document.

**END OF DD-F004 IMPLEMENTATION PROMPT**
