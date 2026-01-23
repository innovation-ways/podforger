# F113 Backend Implementation Prompt

**Feature:** Content Area Default Podcast Covers
**Design Document:** `docs/design/DD-F113-Content-Area-Default-Covers.md`
**Component:** Backend (FastAPI + SQLAlchemy + Alembic)

---

## Overview

You are implementing the backend portion of F113, which adds a `default_cover_filename` field to the `content_areas` table. This field stores the filename of the default cover image for each content area.

**IMPORTANT:** Read the design document completely before starting implementation.

---

## Implementation Scope

### In Scope

1. Alembic migration to add `default_cover_filename` column
2. Update `ContentArea` SQLAlchemy model
3. Update `ContentAreaResponse` Pydantic schema
4. Update seed file `002_content_areas.sql`
5. Unit tests for model and schema
6. Integration tests for API endpoints

### Out of Scope

- Frontend changes (separate implementation)
- Changes to podcast creation endpoint (no backend changes needed there)
- Changes to cover image retrieval endpoint

---

## TDD Implementation Order

Follow RED-GREEN-REFACTOR strictly:

### Phase 1: Model Tests (RED → GREEN)

**File:** `backend/tests/unit/models/test_content_area_f113.py`

```python
"""Unit tests for F113: ContentArea model default_cover_filename field."""

import pytest
from sqlalchemy import inspect

from app.models.content_area import ContentArea


class TestContentAreaDefaultCoverFilename:
    """Tests for the default_cover_filename field on ContentArea model."""

    def test_content_area_model_has_default_cover_filename_column(self):
        """Verify ContentArea model has default_cover_filename column."""
        mapper = inspect(ContentArea)
        column_names = [col.key for col in mapper.columns]
        assert "default_cover_filename" in column_names

    def test_content_area_default_cover_filename_is_nullable(self):
        """Verify default_cover_filename column is nullable."""
        mapper = inspect(ContentArea)
        column = mapper.columns["default_cover_filename"]
        assert column.nullable is True

    def test_content_area_default_cover_filename_is_string_type(self):
        """Verify default_cover_filename column is String type."""
        mapper = inspect(ContentArea)
        column = mapper.columns["default_cover_filename"]
        assert str(column.type) == "VARCHAR(100)"

    def test_content_area_instance_with_default_cover_filename(self):
        """Verify ContentArea can be instantiated with default_cover_filename."""
        content_area = ContentArea(
            name="Test Area",
            slug="test-area",
            default_cover_filename="test_cover.png"
        )
        assert content_area.default_cover_filename == "test_cover.png"

    def test_content_area_instance_without_default_cover_filename(self):
        """Verify ContentArea can be instantiated without default_cover_filename."""
        content_area = ContentArea(
            name="Test Area",
            slug="test-area"
        )
        assert content_area.default_cover_filename is None
```

### Phase 2: Schema Tests (RED → GREEN)

**File:** `backend/tests/unit/schemas/test_content_area_schema_f113.py`

```python
"""Unit tests for F113: ContentAreaResponse schema default_cover_filename field."""

import pytest
from pydantic import ValidationError

from app.schemas.content_area import ContentAreaResponse


class TestContentAreaResponseDefaultCoverFilename:
    """Tests for default_cover_filename field in ContentAreaResponse schema."""

    def test_content_area_response_includes_default_cover_filename(self):
        """Verify ContentAreaResponse includes default_cover_filename field."""
        data = {
            "content_area_id": 1,
            "name": "Technology & AI",
            "slug": "technology-ai",
            "description": "Tech content",
            "icon_name": "cpu",
            "display_order": 1,
            "is_active": True,
            "default_cover_filename": "tech_ai.png"
        }
        response = ContentAreaResponse(**data)
        assert response.default_cover_filename == "tech_ai.png"

    def test_content_area_response_serialization_alias(self):
        """Verify default_cover_filename uses camelCase alias in serialization."""
        data = {
            "content_area_id": 1,
            "name": "Technology & AI",
            "slug": "technology-ai",
            "display_order": 1,
            "is_active": True,
            "default_cover_filename": "tech_ai.png"
        }
        response = ContentAreaResponse(**data)
        json_data = response.model_dump(by_alias=True)
        assert "defaultCoverFilename" in json_data
        assert json_data["defaultCoverFilename"] == "tech_ai.png"

    def test_content_area_response_null_default_cover_filename(self):
        """Verify ContentAreaResponse handles null default_cover_filename."""
        data = {
            "content_area_id": 1,
            "name": "Technology & AI",
            "slug": "technology-ai",
            "display_order": 1,
            "is_active": True,
            "default_cover_filename": None
        }
        response = ContentAreaResponse(**data)
        assert response.default_cover_filename is None

    def test_content_area_response_omitted_default_cover_filename(self):
        """Verify ContentAreaResponse handles omitted default_cover_filename."""
        data = {
            "content_area_id": 1,
            "name": "Technology & AI",
            "slug": "technology-ai",
            "display_order": 1,
            "is_active": True
        }
        response = ContentAreaResponse(**data)
        assert response.default_cover_filename is None
```

### Phase 3: Integration Tests (RED → GREEN)

**File:** `backend/tests/integration/api/test_content_areas_api_f113.py`

```python
"""Integration tests for F113: Content Areas API default_cover_filename field."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.content_area import ContentArea


@pytest.fixture
async def content_area_with_cover(db_session: AsyncSession) -> ContentArea:
    """Create a content area with default_cover_filename for testing."""
    content_area = ContentArea(
        name="Test Technology",
        slug="test-technology",
        description="Test tech area",
        icon_name="cpu",
        display_order=100,
        is_active=True,
        default_cover_filename="tech_ai.png"
    )
    db_session.add(content_area)
    await db_session.commit()
    await db_session.refresh(content_area)
    return content_area


@pytest.fixture
async def content_area_without_cover(db_session: AsyncSession) -> ContentArea:
    """Create a content area without default_cover_filename for testing."""
    content_area = ContentArea(
        name="Test No Cover",
        slug="test-no-cover",
        description="Test area without cover",
        icon_name="help",
        display_order=101,
        is_active=True,
        default_cover_filename=None
    )
    db_session.add(content_area)
    await db_session.commit()
    await db_session.refresh(content_area)
    return content_area


class TestContentAreasApiDefaultCoverFilename:
    """Integration tests for content areas API with default_cover_filename."""

    @pytest.mark.asyncio
    async def test_list_content_areas_returns_default_cover_filename(
        self,
        authenticated_client: AsyncClient,
        content_area_with_cover: ContentArea
    ):
        """Verify GET /podcasts/content-areas returns defaultCoverFilename."""
        response = await authenticated_client.get("/api/v1/podcasts/content-areas")
        assert response.status_code == 200

        data = response.json()
        content_areas = data.get("contentAreas", data)  # Handle both response formats

        # Find our test content area
        test_area = next(
            (ca for ca in content_areas if ca["slug"] == "test-technology"),
            None
        )
        assert test_area is not None
        assert test_area["defaultCoverFilename"] == "tech_ai.png"

    @pytest.mark.asyncio
    async def test_list_content_areas_returns_null_default_cover_filename(
        self,
        authenticated_client: AsyncClient,
        content_area_without_cover: ContentArea
    ):
        """Verify API returns null for content areas without default cover."""
        response = await authenticated_client.get("/api/v1/podcasts/content-areas")
        assert response.status_code == 200

        data = response.json()
        content_areas = data.get("contentAreas", data)

        test_area = next(
            (ca for ca in content_areas if ca["slug"] == "test-no-cover"),
            None
        )
        assert test_area is not None
        assert test_area["defaultCoverFilename"] is None

    @pytest.mark.asyncio
    async def test_admin_list_content_areas_returns_default_cover_filename(
        self,
        admin_authenticated_client: AsyncClient,
        content_area_with_cover: ContentArea
    ):
        """Verify GET /admin/content-areas returns defaultCoverFilename."""
        response = await admin_authenticated_client.get("/api/v1/admin/content-areas")
        assert response.status_code == 200

        data = response.json()
        content_areas = data if isinstance(data, list) else data.get("data", [])

        test_area = next(
            (ca for ca in content_areas if ca["slug"] == "test-technology"),
            None
        )
        assert test_area is not None
        assert test_area["defaultCoverFilename"] == "tech_ai.png"
```

### Phase 4: Implementation

After tests are written (and failing), implement the following:

#### 4.1 Alembic Migration

**File:** `backend/alembic/versions/2026_01_22_1200_f113_content_area_default_covers.py`

```python
"""F113: Add default cover filename to content areas

Revision ID: f113_default_covers
Revises: [GET PREVIOUS FROM alembic history]
Create Date: 2026-01-22
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = 'f113_default_covers'
down_revision = None  # UPDATE THIS with actual previous revision
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add default_cover_filename column to content_areas table."""
    op.add_column(
        'content_areas',
        sa.Column('default_cover_filename', sa.String(100), nullable=True)
    )


def downgrade() -> None:
    """Remove default_cover_filename column from content_areas table."""
    op.drop_column('content_areas', 'default_cover_filename')
```

**Important:** Get the actual `down_revision` by running:
```bash
alembic history -v | head -5
```

#### 4.2 Update ContentArea Model

**File:** `backend/app/models/content_area.py`

Add the new column to the model:

```python
# Add after existing columns (icon_name, display_order, is_active, etc.)
default_cover_filename = Column(String(100), nullable=True)
```

#### 4.3 Update ContentAreaResponse Schema

**File:** `backend/app/schemas/content_area.py`

Find the `ContentAreaResponse` class and add the new field:

```python
default_cover_filename: str | None = Field(
    default=None,
    serialization_alias="defaultCoverFilename"
)
```

**Note:** Also check `backend/app/schemas/podcast_wizard.py` if there's a separate `ContentAreaResponse` class there. Both need to be updated.

#### 4.4 Update Seed File

**File:** `database/seed/002_content_areas.sql`

Update each INSERT statement to include `default_cover_filename`:

```sql
-- Society & Culture
INSERT INTO content_areas (name, slug, description, icon_name, display_order, is_active, default_cover_filename)
VALUES (
    'Society & Culture',
    'society-culture',
    'Relationships, lifestyle, philosophy, and cultural trends',
    'users',
    1,
    true,
    'society_culture.png'
)
ON CONFLICT (slug) DO UPDATE SET
    name = EXCLUDED.name,
    description = EXCLUDED.description,
    icon_name = EXCLUDED.icon_name,
    display_order = EXCLUDED.display_order,
    is_active = EXCLUDED.is_active,
    default_cover_filename = EXCLUDED.default_cover_filename;

-- Repeat for all 11 content areas with their respective filenames:
-- health_wellness.png, science_discovery.png, history_ideas.png,
-- business_career.png, finance_investing.png, tech_ai.png,
-- lyfestyle_hobbies.png, parenting_family.png, arts_creativity.png,
-- news_events.png
```

---

## Verification Steps

After implementation, verify:

1. **Migration:**
   ```bash
   alembic upgrade head
   alembic downgrade -1
   alembic upgrade head
   ```

2. **Tests:**
   ```bash
   cd backend
   pytest tests/unit/models/test_content_area_f113.py -v
   pytest tests/unit/schemas/test_content_area_schema_f113.py -v
   pytest tests/integration/api/test_content_areas_api_f113.py -v
   ```

3. **Seed Data:**
   ```bash
   psql -U podforger -d podforger -f database/seed/002_content_areas.sql
   psql -U podforger -d podforger -c "SELECT name, default_cover_filename FROM content_areas;"
   ```

4. **API Response:**
   ```bash
   curl -X GET http://localhost:8000/api/v1/podcasts/content-areas \
     -H "Authorization: Bearer <token>" | jq '.[] | {name, defaultCoverFilename}'
   ```

---

## Documentation Updates

Update `docs/db_datamodel.md` to include the new column:

Find the `content_areas` table section and add:

```markdown
| default_cover_filename | VARCHAR(100) | Yes | NULL | Filename of default cover image for this content area |
```

---

## Files to Create/Modify

| File | Action | Description |
|------|--------|-------------|
| `backend/alembic/versions/2026_01_22_1200_f113_content_area_default_covers.py` | CREATE | Migration file |
| `backend/app/models/content_area.py` | MODIFY | Add column to model |
| `backend/app/schemas/content_area.py` | MODIFY | Add field to schema |
| `backend/app/schemas/podcast_wizard.py` | MODIFY | Add field to schema (if separate) |
| `database/seed/002_content_areas.sql` | MODIFY | Add filenames to seed data |
| `backend/tests/unit/models/test_content_area_f113.py` | CREATE | Model unit tests |
| `backend/tests/unit/schemas/test_content_area_schema_f113.py` | CREATE | Schema unit tests |
| `backend/tests/integration/api/test_content_areas_api_f113.py` | CREATE | API integration tests |
| `docs/db_datamodel.md` | MODIFY | Document new column |

---

## Common Pitfalls to Avoid

1. **Forgetting `down_revision`:** Always get the actual previous migration ID
2. **Missing schema alias:** Ensure `serialization_alias="defaultCoverFilename"` is set
3. **Missing seed update:** Update ALL 11 content areas in the seed file
4. **Test isolation:** Use unique slugs in test fixtures to avoid conflicts

---

## Definition of Done

- [ ] All unit tests pass
- [ ] All integration tests pass
- [ ] Migration runs successfully (upgrade and downgrade)
- [ ] Seed data populates correctly
- [ ] API returns `defaultCoverFilename` field
- [ ] `docs/db_datamodel.md` updated
- [ ] Test coverage ≥ 85%

---

**Document End**
