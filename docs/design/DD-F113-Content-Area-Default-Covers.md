# Design Document: F113 - Content Area Default Podcast Covers

**Version:** 1.0
**Created:** 2026-01-22
**Status:** Draft
**Author:** AI Designer Agent

---

## 1. Overview

### 1.1 Problem Statement

Currently, when users create a new podcast via the wizard, if they don't upload a custom cover image, a generic default cover is used for all podcasts. This provides a poor user experience and lacks visual differentiation between podcasts of different content areas.

### 1.2 Solution Summary

Enhance the podcast creation wizard to display a content-area-specific default cover image. When a user selects a content area in step 1 of the wizard, the corresponding default cover is displayed in step 2. If the user doesn't upload a custom cover, the default cover is stored in the database as if it were a custom upload.

### 1.3 Benefits

- **Better UX**: Users see relevant, themed cover images based on their podcast's content area
- **Visual Differentiation**: Each content area has a unique visual identity
- **Flexibility**: Users can still upload custom covers
- **Data Integrity**: Changing default images in the future won't affect existing podcasts (since the image is stored per-podcast)

### 1.4 Trade-offs

- **Storage**: ~500KB additional storage per podcast using default covers
- **Benefit**: Decouples existing podcasts from default image changes

---

## 2. Requirements

### 2.1 Functional Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-01 | Add `default_cover_filename` field to `content_areas` table | MUST |
| FR-02 | Update content areas seed data with corresponding filenames | MUST |
| FR-03 | Content areas API returns `defaultCoverFilename` field | MUST |
| FR-04 | Wizard step 2 displays content-area default cover on load | MUST |
| FR-05 | User can replace default cover with custom upload | MUST |
| FR-06 | On submit, default cover is stored as podcast cover image (binary) | MUST |
| FR-07 | Fallback to generic default if content-area image is missing | MUST |

### 2.2 Non-Functional Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| NFR-01 | No changes to existing podcasts (new podcasts only) | MUST |
| NFR-02 | No changes to podcast cover retrieval API | MUST |
| NFR-03 | Maintain current cover image validation rules | MUST |

---

## 3. Technical Design

### 3.1 Database Schema Changes

#### 3.1.1 content_areas Table Modification

Add new column to `content_areas` table:

```sql
ALTER TABLE content_areas
ADD COLUMN default_cover_filename VARCHAR(100) NULL;
```

**Column Details:**

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `default_cover_filename` | VARCHAR(100) | Yes | Filename of the default cover image (e.g., "tech_ai.png") |

**Rationale:** Store only the filename, not the binary data. The actual PNG files are stored in `/frontend/public/assets/podcast_covers/`. This keeps the database lean and allows easy file updates.

#### 3.1.2 Updated content_areas Schema

```
content_areas table (UPDATED):
├── content_area_id (INT, PK, auto-increment)
├── name (VARCHAR(100), unique, required)
├── slug (VARCHAR(100), unique, required)
├── description (TEXT, optional)
├── icon_name (VARCHAR(50), optional)
├── display_order (INT, default 0)
├── is_active (BOOLEAN, default true)
├── default_cover_filename (VARCHAR(100), optional)  ← NEW
├── created_at (TIMESTAMP with timezone)
└── updated_at (TIMESTAMP with timezone)
```

### 3.2 Seed Data Changes

Update `database/seed/002_content_areas.sql` to include default cover filenames:

| Content Area | Filename |
|--------------|----------|
| Society & Culture | `society_culture.png` |
| Health & Wellness | `health_wellness.png` |
| Science & Discovery | `science_discovery.png` |
| History & Ideas | `history_ideas.png` |
| Business & Career | `business_career.png` |
| Finance & Investing | `finance_investing.png` |
| Technology & AI | `tech_ai.png` |
| Lifestyle & Hobbies | `lyfestyle_hobbies.png` |
| Parenting & Family | `parenting_family.png` |
| Arts & Creativity | `arts_creativity.png` |
| News & Current Events | `news_events.png` |

**Note:** The filename `lyfestyle_hobbies.png` has a typo in the original requirement - implement as specified.

### 3.3 Backend API Changes

#### 3.3.1 ContentArea Model Update

**File:** `backend/app/models/content_area.py`

Add new column:

```python
default_cover_filename = Column(String(100), nullable=True)
```

#### 3.3.2 ContentAreaResponse Schema Update

**File:** `backend/app/schemas/content_area.py`

Add new field to response schema:

```python
class ContentAreaResponse(BaseModel):
    content_area_id: int = Field(serialization_alias="contentAreaId")
    name: str
    slug: str
    description: str | None = None
    icon_name: str | None = Field(default=None, serialization_alias="iconName")
    display_order: int = Field(serialization_alias="displayOrder")
    is_active: bool = Field(serialization_alias="isActive")
    default_cover_filename: str | None = Field(default=None, serialization_alias="defaultCoverFilename")  # NEW
```

#### 3.3.3 API Endpoint Updates

The following endpoints already return `ContentAreaResponse` and will automatically include the new field:

- `GET /api/v1/admin/content-areas` (admin endpoint)
- `GET /api/v1/podcasts/content-areas` (wizard endpoint)

No code changes required to the endpoint handlers themselves.

### 3.4 Frontend Changes

#### 3.4.1 Type Updates

**File:** `frontend/src/types/api/content-areas.generated.ts` (or similar)

```typescript
interface ContentAreaResponse {
  contentAreaId: number;
  name: string;
  slug: string;
  description: string | null;
  iconName: string | null;
  displayOrder: number;
  isActive: boolean;
  defaultCoverFilename: string | null;  // NEW
}
```

#### 3.4.2 Wizard State Management

**File:** `frontend/components/podcasts/wizard/PodcastWizard.tsx` (or state context)

Track whether user has uploaded a custom cover:

```typescript
interface WizardState {
  // ... existing fields
  coverImage: File | null;
  coverPreviewUrl: string | null;
  isCustomCover: boolean;  // Track if user uploaded custom cover
  selectedContentAreaId: number | null;
}
```

#### 3.4.3 Content Area Selection Handler

When user selects a content area in step 1:

```typescript
const handleContentAreaSelect = (contentArea: ContentAreaResponse) => {
  setSelectedContentAreaId(contentArea.contentAreaId);

  // If user hasn't uploaded a custom cover, set the default cover preview
  if (!isCustomCover && contentArea.defaultCoverFilename) {
    const defaultCoverUrl = `/assets/podcast_covers/${contentArea.defaultCoverFilename}`;
    setCoverPreviewUrl(defaultCoverUrl);
  }
};
```

#### 3.4.4 Cover Image Step Logic

**File:** `frontend/components/podcasts/wizard/BasicInfoStep.tsx`

On component mount or when content area changes:

1. If `isCustomCover` is true, keep current preview
2. If `isCustomCover` is false and content area has `defaultCoverFilename`:
   - Display preview from `/assets/podcast_covers/${filename}`
3. If `isCustomCover` is false and no content area selected:
   - Display generic placeholder or no preview

When user uploads a custom cover:

```typescript
const handleCoverUpload = (file: File, previewUrl: string) => {
  setCoverImage(file);
  setCoverPreviewUrl(previewUrl);
  setIsCustomCover(true);  // User uploaded custom cover
};
```

When user removes/clears the cover:

```typescript
const handleCoverClear = () => {
  setCoverImage(null);
  setIsCustomCover(false);

  // Revert to content area default if available
  if (selectedContentArea?.defaultCoverFilename) {
    setCoverPreviewUrl(`/assets/podcast_covers/${selectedContentArea.defaultCoverFilename}`);
  } else {
    setCoverPreviewUrl(null);
  }
};
```

#### 3.4.5 Form Submission Logic

**File:** `frontend/components/podcasts/wizard/PodcastWizard.tsx`

On form submission:

```typescript
const handleSubmit = async () => {
  let coverImageData: string | null = null;

  if (isCustomCover && coverImage) {
    // User uploaded custom cover - convert File to base64
    coverImageData = await fileToBase64DataUrl(coverImage);
  } else if (selectedContentArea?.defaultCoverFilename) {
    // User using default cover - fetch and convert to base64
    const defaultCoverUrl = `/assets/podcast_covers/${selectedContentArea.defaultCoverFilename}`;
    try {
      coverImageData = await fetchImageAsBase64(defaultCoverUrl);
    } catch (error) {
      console.error('Failed to load default cover, using fallback');
      // Fallback: use generic default or proceed without cover
      coverImageData = await fetchImageAsBase64('/assets/podcast_covers/default.png');
    }
  }

  const payload: PodcastCreateRequest = {
    // ... other fields
    coverImageData,
  };

  await createPodcast(payload);
};
```

#### 3.4.6 Helper Function: Fetch Image as Base64

**File:** `frontend/lib/utils/cover-image.ts`

```typescript
/**
 * Fetches an image from a URL and converts it to a base64 data URL.
 * Used for converting static default cover images to uploadable format.
 */
export async function fetchImageAsBase64(url: string): Promise<string> {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Failed to fetch image: ${response.status}`);
  }

  const blob = await response.blob();
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onloadend = () => resolve(reader.result as string);
    reader.onerror = reject;
    reader.readAsDataURL(blob);
  });
}
```

### 3.5 Fallback Behavior

If the content-area default image file is missing or fails to load:

1. **Frontend fallback**: Try to load generic default cover (`/assets/podcast_covers/default.png`)
2. **If generic also fails**: Proceed with null cover (backend will use its default)
3. **Backend fallback**: Existing behavior - returns default PodForger logo if no cover

### 3.6 Static Assets

**Directory:** `/frontend/public/assets/podcast_covers/`

Required files (already provided by user):

```
/frontend/public/assets/podcast_covers/
├── society_culture.png
├── health_wellness.png
├── science_discovery.png
├── history_ideas.png
├── business_career.png
├── finance_investing.png
├── tech_ai.png
├── lyfestyle_hobbies.png
├── parenting_family.png
├── arts_creativity.png
├── news_events.png
└── default.png  (generic fallback - may already exist)
```

---

## 4. Data Flow

### 4.1 Podcast Creation Flow (with Default Cover)

```
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 1: User selects Content Area                                        │
├─────────────────────────────────────────────────────────────────────────┤
│ 1. User clicks "Technology & AI" content area                           │
│ 2. Content area data includes defaultCoverFilename: "tech_ai.png"       │
│ 3. Wizard state updates: selectedContentAreaId = 7                      │
│ 4. isCustomCover remains false                                          │
└─────────────────────────────────────────────────────────────────────────┘
                                    ↓
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 2: User sees Default Cover Preview                                  │
├─────────────────────────────────────────────────────────────────────────┤
│ 1. BasicInfoStep mounts                                                 │
│ 2. isCustomCover = false, so check for default cover                    │
│ 3. coverPreviewUrl = "/assets/podcast_covers/tech_ai.png"               │
│ 4. Image displayed in CoverImageUpload preview area                     │
│ 5. User can replace or keep the default                                 │
└─────────────────────────────────────────────────────────────────────────┘
                                    ↓
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 3: User Submits Without Custom Cover                                │
├─────────────────────────────────────────────────────────────────────────┤
│ 1. isCustomCover = false                                                │
│ 2. Fetch "/assets/podcast_covers/tech_ai.png"                           │
│ 3. Convert to base64 data URL                                           │
│ 4. Include in PodcastCreateRequest.coverImageData                       │
└─────────────────────────────────────────────────────────────────────────┘
                                    ↓
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 4: Backend Stores Cover as Binary                                   │
├─────────────────────────────────────────────────────────────────────────┤
│ 1. Backend receives base64 cover image                                  │
│ 2. Decodes to binary                                                    │
│ 3. Validates (format, size, dimensions)                                 │
│ 4. Stores in podcasts.cover_image (BYTEA)                               │
│ 5. Stores "image/png" in podcasts.cover_image_content_type              │
└─────────────────────────────────────────────────────────────────────────┘
```

### 4.2 Podcast Creation Flow (with Custom Cover)

```
┌─────────────────────────────────────────────────────────────────────────┐
│ User uploads custom cover in Step 2                                      │
├─────────────────────────────────────────────────────────────────────────┤
│ 1. User clicks upload button                                            │
│ 2. Selects image file                                                   │
│ 3. CoverImageUpload validates and crops                                 │
│ 4. handleCoverUpload sets:                                              │
│    - coverImage = File                                                  │
│    - coverPreviewUrl = blob URL                                         │
│    - isCustomCover = true                                               │
│ 5. On submit, convert File to base64 (existing flow)                    │
│ 6. Backend stores binary (existing flow)                                │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 5. API Specification

### 5.1 Content Areas Response (Updated)

**Endpoint:** `GET /api/v1/podcasts/content-areas`

**Response Schema:**

```json
{
  "contentAreas": [
    {
      "contentAreaId": 7,
      "name": "Technology & AI",
      "slug": "technology-ai",
      "description": "Artificial intelligence, software, gadgets, and tech trends",
      "iconName": "cpu",
      "displayOrder": 7,
      "isActive": true,
      "defaultCoverFilename": "tech_ai.png"
    }
  ]
}
```

### 5.2 Podcast Create Request (Unchanged)

**Endpoint:** `POST /api/v1/podcasts`

The request schema remains unchanged. The `coverImageData` field accepts base64-encoded image data regardless of source (custom upload or default cover).

---

## 6. Migration Plan

### 6.1 Alembic Migration

**File:** `backend/alembic/versions/2026_01_XX_XXXX_f113_content_area_default_covers.py`

```python
"""F113: Add default cover filename to content areas

Revision ID: f113_content_area_default_covers
Revises: [previous_revision]
Create Date: 2026-01-22
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = 'f113_content_area_default_covers'
down_revision = '[PREVIOUS_REVISION_ID]'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        'content_areas',
        sa.Column('default_cover_filename', sa.String(100), nullable=True)
    )


def downgrade() -> None:
    op.drop_column('content_areas', 'default_cover_filename')
```

### 6.2 Seed Data Update

Run updated seed file after migration to populate `default_cover_filename` values.

---

## 7. Testing Strategy

### 7.1 Backend Unit Tests

**File:** `backend/tests/unit/models/test_content_area_f113.py`

| Test Case | Description |
|-----------|-------------|
| `test_content_area_model_has_default_cover_filename` | Verify model has new field |
| `test_content_area_default_cover_filename_nullable` | Verify field is nullable |
| `test_content_area_default_cover_filename_max_length` | Verify 100 char limit |

**File:** `backend/tests/unit/schemas/test_content_area_schema_f113.py`

| Test Case | Description |
|-----------|-------------|
| `test_content_area_response_includes_default_cover_filename` | Verify schema includes field |
| `test_content_area_response_serialization_alias` | Verify camelCase alias |
| `test_content_area_response_null_default_cover_filename` | Verify null handling |

### 7.2 Backend Integration Tests

**File:** `backend/tests/integration/api/test_content_areas_api_f113.py`

| Test Case | Description |
|-----------|-------------|
| `test_list_content_areas_returns_default_cover_filename` | Verify API returns field |
| `test_get_content_area_returns_default_cover_filename` | Verify single fetch returns field |
| `test_content_areas_wizard_endpoint_returns_default_cover_filename` | Verify wizard endpoint |

### 7.3 Frontend Unit Tests

**File:** `frontend/tests/unit/components/podcasts/wizard/BasicInfoStep.f113.test.tsx`

| Test Case | Description |
|-----------|-------------|
| `displays default cover when content area selected` | Verify preview shows default |
| `clears default cover when different content area selected` | Verify cover updates |
| `keeps custom cover when content area changes` | Verify custom cover persists |
| `reverts to default when custom cover cleared` | Verify revert behavior |

**File:** `frontend/tests/unit/lib/utils/cover-image.f113.test.ts`

| Test Case | Description |
|-----------|-------------|
| `fetchImageAsBase64 returns valid data URL` | Verify fetch and convert |
| `fetchImageAsBase64 throws on network error` | Verify error handling |

### 7.4 Frontend E2E Tests

**File:** `frontend/tests/e2e/specs/podcast-wizard-default-covers.spec.ts`

| Test Case | Description |
|-----------|-------------|
| `wizard shows default cover after content area selection` | Full flow test |
| `wizard uses custom cover when uploaded` | Custom upload overrides default |
| `wizard submits with default cover successfully` | Create podcast with default |
| `wizard handles missing default cover gracefully` | Fallback behavior |

---

## 8. Documentation Updates

### 8.1 db_datamodel.md Update

Add to `content_areas` table documentation:

```markdown
### content_areas

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| ... existing columns ... |
| default_cover_filename | VARCHAR(100) | Yes | NULL | Filename of default cover image (stored in /frontend/public/assets/podcast_covers/) |
```

### 8.2 CLAUDE.md Update

No updates required - no new patterns introduced.

---

## 9. Rollback Plan

### 9.1 Database Rollback

```bash
alembic downgrade -1
```

This removes the `default_cover_filename` column. Existing podcasts are unaffected since their covers are stored in the `podcasts` table.

### 9.2 Code Rollback

Revert frontend changes. The backend API will simply not return `defaultCoverFilename` (it would be null or missing from response if column doesn't exist).

---

## 10. Definition of Done

- [ ] Alembic migration created and tested (upgrade and downgrade)
- [ ] `docs/db_datamodel.md` updated with new column
- [ ] ContentArea model updated with new field
- [ ] ContentAreaResponse schema updated with new field
- [ ] Seed file `002_content_areas.sql` updated with filenames
- [ ] Frontend types updated with `defaultCoverFilename`
- [ ] Wizard state management updated for default covers
- [ ] `fetchImageAsBase64` utility function implemented
- [ ] BasicInfoStep updated to display default covers
- [ ] Form submission logic updated to use default covers
- [ ] Fallback behavior implemented
- [ ] All PNG files present in `/frontend/public/assets/podcast_covers/`
- [ ] Backend unit tests pass (≥85% coverage)
- [ ] Backend integration tests pass
- [ ] Frontend unit tests pass
- [ ] Frontend E2E tests pass
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)

---

## 11. Appendix

### 11.1 Content Area to Filename Mapping

| content_area_id | name | slug | default_cover_filename |
|-----------------|------|------|------------------------|
| 1 | Society & Culture | society-culture | society_culture.png |
| 2 | Health & Wellness | health-wellness | health_wellness.png |
| 3 | Science & Discovery | science-discovery | science_discovery.png |
| 4 | History & Ideas | history-ideas | history_ideas.png |
| 5 | Business & Career | business-career | business_career.png |
| 6 | Finance & Investing | finance-investing | finance_investing.png |
| 7 | Technology & AI | technology-ai | tech_ai.png |
| 8 | Lifestyle & Hobbies | lifestyle-hobbies | lyfestyle_hobbies.png |
| 9 | Parenting & Family | parenting-family | parenting_family.png |
| 10 | Arts & Creativity | arts-creativity | arts_creativity.png |
| 11 | News & Current Events | news-current-events | news_events.png |

### 11.2 Risk Assessment

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Missing PNG files | Low | High | Verify files exist before deployment |
| Large file sizes | Medium | Medium | Verify PNGs are optimized (<500KB each) |
| Content area ID mismatch | Low | High | Use slug for mapping, not ID |

### 11.3 db_datamodel.md Update

**Note:** The `content_areas` table is listed in `docs/db_datamodel.md` but doesn't have a detailed section. Add this documentation after the `casters_ref` table section (around line 183):

```markdown
---

#### Table: `content_areas`
- **Type**: Table
- **Description**: User-facing content categories for podcast topic selection

**Fields**:
| Field                   | Type                     | Nullable | Default           | Description                                              |
|-------------------------|--------------------------|----------|-------------------|----------------------------------------------------------|
| content_area_id         | INTEGER (PK)             | NO       | auto              | Primary key                                              |
| name                    | VARCHAR(100)             | NO       | -                 | Display name (e.g., "Technology & AI")                   |
| slug                    | VARCHAR(100)             | NO       | -                 | URL-safe identifier (e.g., "technology-ai")              |
| description             | TEXT                     | YES      | NULL              | Description of the content area                          |
| icon_name               | VARCHAR(50)              | YES      | NULL              | Icon identifier for UI (e.g., "cpu", "heart-pulse")      |
| display_order           | INTEGER                  | NO       | 0                 | Sort order for UI display                                |
| is_active               | BOOLEAN                  | NO       | true              | Whether available for selection                          |
| default_cover_filename  | VARCHAR(100)             | YES      | NULL              | Default cover image filename **[F113]**                  |
| created_at              | TIMESTAMP WITH TIME ZONE | NO       | now()             | Creation timestamp                                       |
| updated_at              | TIMESTAMP WITH TIME ZONE | NO       | now()             | Last update timestamp (auto-updated)                     |

**Indexes**:
- PRIMARY KEY on (content_area_id)
- UNIQUE: on (name)
- UNIQUE: on (slug)

**Relationships**:
- podcasts (M:M via podcast_content_areas junction table)
- rss_sources (M:M via content_area_rss_sources junction table)
- caster_refs (1:M via content_area_slug foreign key)

**Referenced By**:
- `podcast_content_areas` (content_area_id)
- `content_area_rss_sources` (content_area_id)
- `casters_ref` (content_area_slug)

**Notes**:
- ⚠️ **DD-F004 Feature**: Content areas provide user-friendly topic selection in podcast wizard
- ⚠️ **F113 Enhancement**: Added default_cover_filename for content-area-specific default podcast covers
- ⚠️ **Seed Data**: Seeded via `database/seed/002_content_areas.sql` with 11 default content areas

---

#### Table: `podcast_content_areas`
- **Type**: Junction Table
- **Description**: Many-to-many relationship between podcasts and content areas

**Fields**:
| Field                    | Type                     | Nullable | Default | Description                        |
|--------------------------|--------------------------|----------|---------|------------------------------------|
| podcast_content_area_id  | INTEGER (PK)             | NO       | auto    | Primary key                        |
| podcast_id               | INTEGER (FK)             | NO       | -       | Foreign key to podcasts            |
| content_area_id          | INTEGER (FK)             | NO       | -       | Foreign key to content_areas       |
| created_at               | TIMESTAMP WITH TIME ZONE | NO       | now()   | Creation timestamp                 |

**Indexes**:
- PRIMARY KEY on (podcast_content_area_id)
- UNIQUE: `uq_podcast_content_area` on (podcast_id, content_area_id)

**Foreign Keys**:
- podcast_id → podcasts(podcast_id) ON DELETE CASCADE
- content_area_id → content_areas(content_area_id) ON DELETE CASCADE

---

#### Table: `content_area_rss_sources`
- **Type**: Junction Table
- **Description**: Many-to-many relationship between content areas and RSS sources

**Fields**:
| Field                       | Type                     | Nullable | Default | Description                        |
|-----------------------------|--------------------------|----------|---------|------------------------------------|
| content_area_rss_source_id  | INTEGER (PK)             | NO       | auto    | Primary key                        |
| content_area_id             | INTEGER (FK)             | NO       | -       | Foreign key to content_areas       |
| rss_source_id               | INTEGER (FK)             | NO       | -       | Foreign key to rss_sources         |
| created_at                  | TIMESTAMP WITH TIME ZONE | NO       | now()   | Creation timestamp                 |

**Indexes**:
- PRIMARY KEY on (content_area_rss_source_id)
- UNIQUE: `uq_content_area_rss_source` on (content_area_id, rss_source_id)

**Foreign Keys**:
- content_area_id → content_areas(content_area_id) ON DELETE CASCADE
- rss_source_id → rss_sources(rss_id) ON DELETE CASCADE
```

---

**Document End**
