# F058: Enhanced Podcast View - Backend Design

**Feature ID**: F058-Backend
**Feature Name**: Enhanced Podcast View - Backend Implementation
**Status**: Design Phase
**Priority**: High
**Created**: 2025-11-11
**Last Updated**: 2025-11-11
**Design Version**: 1.0
**References**: F058-Overview-Enhanced-Podcast-View.md

---

## Table of Contents

1. [Overview](#overview)
2. [Prerequisites](#prerequisites)
3. [Database Schema Changes](#database-schema-changes)
4. [API Endpoints](#api-endpoints)
5. [Service Layer](#service-layer)
6. [Business Logic](#business-logic)
7. [TDD Requirements](#tdd-requirements)
8. [Security Requirements](#security-requirements)
9. [Performance Requirements](#performance-requirements)
10. [Error Handling](#error-handling)
11. [Documentation Updates](#documentation-updates)

---

## Overview

### Purpose

Implement backend API endpoints and services to support the Enhanced Podcast View feature (F058). This includes:
- Enhanced podcast detail retrieval with all relationships
- Podcast update with validation
- Cover image upload and crop handling
- Voice sample streaming with fallback logic
- Episode metadata editing
- Episode sharing (shareable link generation)
- Soft delete (archive) functionality

### Scope

**In Scope**:
✅ Enhanced podcast detail endpoint with casters, content areas, schedule
✅ Podcast update endpoint with validation
✅ Cover image upload with crop parameters
✅ Voice sample streaming endpoint (casters → casters_ref fallback)
✅ Episode segment audio streaming
✅ Episode metadata update endpoint
✅ Episode share link generation endpoint
✅ Soft delete endpoints for podcasts and episodes
✅ Service layer refactoring for reusability
✅ Comprehensive TDD coverage (85%+)

**Out of Scope**:
❌ Frontend implementation (see F058-Frontend design doc)
❌ Real-time updates (WebSocket/Server-Sent Events)
❌ Episode regeneration logic (existing feature)
❌ Episode duplication (future enhancement)

---

## Prerequisites

### Required Context

Before implementing, read these documents:
1. **F058-Overview-Enhanced-Podcast-View.md** - Functional specification and UX patterns
2. **docs/db_datamodel.md** - Database schema reference
3. **docs/api-design.md** - API conventions and standards
4. **CLAUDE.md** - PodForger coding guidelines and TDD requirements

### Existing Tables Used

This feature uses existing database tables (no schema changes required):

- **podcasts**: Podcast configuration and metadata
- **casters**: Podcast-specific caster instances
- **casters_ref**: Reference caster templates (fallback for voice samples)
- **content_areas**: Available content area catalog
- **podcast_content_areas**: Many-to-many junction table
- **episodes**: Episode metadata and status
- **episode_segments**: Individual audio segments with MP3 paths
- **podforger_config**: System-wide configuration (max_content_areas)

### Existing Endpoints to Modify

- `GET /api/v1/podcasts/{podcast_id}` - Enhance with full relationship loading
- `PUT /api/v1/podcasts/{podcast_id}` - Add cover upload handling
- `DELETE /api/v1/podcasts/{podcast_id}` - Ensure soft delete behavior
- `DELETE /api/v1/episodes/{episode_id}` - Ensure soft delete behavior

---

## Database Schema Changes

### Analysis Result

**Update (2025-11-12)**: A database migration was required for episode soft delete functionality. The initial analysis assumed the `episodes` table had `is_active` and `archived_at` columns, but these were only present in the `podcasts` table. A migration was created to add these fields to the `episodes` table for consistency.

**Migration Created**: `2025_11_12_0000_f058_add_episode_soft_delete.py`
- Added `is_active` column (BOOLEAN, default: true)
- Added `archived_at` column (TIMESTAMP WITH TIME ZONE, nullable)
- Added `idx_episodes_is_active` index for efficient filtering

**Existing Fields Used** (No additional migration needed):

```sql
-- podcasts table
- cover_image_url VARCHAR(500) -- Stores cover image path
- episode_frequency VARCHAR(20) -- 'daily', 'weekly', 'monthly', 'manual'
- publication_schedule JSONB -- {"day_of_week": 0, "time_of_day": "09:00"}
- is_active BOOLEAN -- For soft delete

-- casters table
- voice_sample VARCHAR(500) -- Primary voice sample path (nullable)
- caster_ref_id INTEGER -- FK to casters_ref (fallback)
- caster_bio TEXT
- personality_traits TEXT[]
- expertise_areas TEXT[]

-- casters_ref table
- voice_sample VARCHAR(500) -- Reference voice sample (fallback)

-- episodes table
- is_active BOOLEAN -- For soft delete
- title VARCHAR(500)
- description TEXT

-- episode_segments table
- audio_file_path VARCHAR(500) -- Individual segment MP3 path
- duration_seconds INTEGER
```

**Configuration Check**:

```sql
-- podforger_config table
SELECT config_value
FROM podforger_config
WHERE config_key = 'max_content_areas';
-- If not exists, default to 5 in application code
```

### Database Migration

**Alembic Migration**: `2025_11_12_0000_f058_add_episode_soft_delete.py`

**Changes**:
- ✅ Added `is_active` column to `episodes` table
- ✅ Added `archived_at` column to `episodes` table
- ✅ Created `idx_episodes_is_active` index for efficient filtering

**Rationale**: Episode soft delete requires these fields to maintain consistency with the existing podcasts table soft delete pattern. The migration enables data preservation and audit tracking for archived episodes.

**Verification**:
- ✅ Migration created and documented
- ✅ All other required fields exist
- ✅ No new tables needed
- ✅ Soft delete pattern consistent across podcasts and episodes

---

## API Endpoints

### 1. Enhanced Podcast Detail

**Endpoint**: `GET /api/v1/podcasts/{podcast_id}`

**Purpose**: Retrieve podcast with all relationships (casters, content areas, schedule, episodes)

**Authentication**: Required (JWT Bearer token)

**Authorization**: User must own the podcast

**Query Parameters**: None

**Response** (200 OK):

```json
{
  "podcast_id": 123,
  "title": "Tech News Daily",
  "description": "Daily technology news and analysis",
  "language_code": "en",
  "cover_image_url": "/api/v1/podcasts/123/cover",
  "is_active": true,

  "schedule": {
    "frequency": "weekly",
    "day_of_week": 0,
    "time_of_day": "09:00"
  },

  "casters": [
    {
      "caster_id": 1,
      "caster_name": "Alex Johnson",
      "caster_bio": "Tech enthusiast with 10 years in software",
      "personality_traits": ["enthusiastic", "knowledgeable"],
      "expertise_areas": ["AI", "Software Development"],
      "voice_sample_url": "/api/v1/casters/1/voice-sample",
      "caster_ref_id": 5
    }
  ],

  "content_areas": [
    {
      "content_area_id": 1,
      "name": "Technology",
      "slug": "technology",
      "icon_name": "🔬",
      "description": "Latest tech innovations"
    },
    {
      "content_area_id": 3,
      "name": "Business",
      "slug": "business",
      "icon_name": "💼",
      "description": "Business and finance news"
    }
  ],

  "episode_stats": {
    "total": 42,
    "completed": 40,
    "failed": 2,
    "last_generated_date": "2025-11-10T10:00:00Z"
  },

  "created_date": "2025-01-15T10:00:00Z",
  "updated_date": "2025-11-10T09:00:00Z"
}
```

**Implementation Notes**:
- Use SQLAlchemy `joinedload()` for eager loading (avoid N+1 queries)
- Load: casters, content_areas (via junction table), episode stats
- Calculate episode stats with aggregation query
- Return 404 if podcast not found
- Return 403 if user doesn't own podcast

---

### 2. Update Podcast

**Endpoint**: `PUT /api/v1/podcasts/{podcast_id}`

**Purpose**: Update podcast configuration (description, casters, content areas, schedule)

**Authentication**: Required (JWT Bearer token)

**Authorization**: User must own the podcast

**Request Body**:

```json
{
  "title": "Tech News Daily - Updated",
  "description": "Updated description with more details",

  "schedule": {
    "frequency": "daily",
    "day_of_week": null,
    "time_of_day": "08:00"
  },

  "caster_ids": [1, 2, 3],

  "content_area_ids": [1, 3, 5, 7, 9]
}
```

**Validation Rules**:
- `title`: Required, 3-200 chars
- `description`: Optional, max 2000 chars
- `schedule.frequency`: Required, one of ['daily', 'weekly', 'monthly', 'manual']
- `schedule.day_of_week`: Required if frequency='weekly' (0-6), null otherwise
- `schedule.time_of_day`: Required if frequency != 'manual', format "HH:MM"
- `caster_ids`: At least 1 caster, casters must exist and belong to user
- `content_area_ids`: 1-5 content areas (enforced), content areas must exist

**Response** (200 OK):

```json
{
  "podcast_id": 123,
  "title": "Tech News Daily - Updated",
  "description": "Updated description",
  "updated_date": "2025-11-11T10:30:00Z",
  "message": "Podcast updated successfully"
}
```

**Error Responses**:
- `400 Bad Request`: Validation errors
- `403 Forbidden`: User doesn't own podcast
- `404 Not Found`: Podcast not found
- `422 Unprocessable Entity`: Invalid caster/content area IDs

**Implementation Notes**:
- Validate max content areas from `podforger_config.max_content_areas` (default: 5)
- Update junction table `podcast_content_areas` (delete old, insert new)
- Update `publication_schedule` JSONB field
- Transaction: Rollback all changes if any update fails

---

### 3. Upload Cover Image

**Endpoint**: `POST /api/v1/podcasts/{podcast_id}/cover`

**Purpose**: Upload and crop podcast cover image

**Authentication**: Required (JWT Bearer token)

**Authorization**: User must own the podcast

**Request**: Multipart form data

```
Content-Type: multipart/form-data

file: [binary image data]
crop_x: 0 (optional)
crop_y: 0 (optional)
crop_width: 512 (optional)
crop_height: 512 (optional)
```

**Validation Rules**:
- `file`: Required, image file (JPEG, PNG, WebP)
- Max size: 5MB
- Min dimensions: 512x512 (before crop)
- Crop dimensions: Must be within image bounds

**Response** (200 OK):

```json
{
  "podcast_id": 123,
  "cover_image_url": "/api/v1/podcasts/123/cover?v=1731321000",
  "message": "Cover image uploaded successfully"
}
```

**Error Responses**:
- `400 Bad Request`: Invalid file type or size
- `403 Forbidden`: User doesn't own podcast
- `413 Payload Too Large`: File exceeds 5MB

**Implementation Notes**:
- Use PIL/Pillow for image processing
- Crop image using provided parameters
- Resize to 1024x1024 (high quality) and 256x256 (thumbnail)
- Save both versions to storage (filesystem or S3)
- Store path in `podcasts.cover_image_url`
- Generate unique filename: `podcast_{id}_cover_{timestamp}.jpg`
- Add cache-busting query parameter `?v={timestamp}` to URL

---

### 4. Get Cover Image

**Endpoint**: `GET /api/v1/podcasts/{podcast_id}/cover`

**Purpose**: Stream podcast cover image

**Authentication**: Required (JWT Bearer token)

**Authorization**: User must own the podcast (or podcast is public)

**Query Parameters**:
- `size` (optional): 'thumbnail' (256x256) or 'full' (1024x1024), default: 'full'
- `v` (optional): Cache-busting timestamp

**Response** (200 OK):
- Binary image data (image/jpeg)
- Headers:
  ```
  Content-Type: image/jpeg
  Cache-Control: public, max-age=31536000
  Last-Modified: Mon, 11 Nov 2025 10:30:00 GMT
  ```

**Error Responses**:
- `404 Not Found`: No cover image set
- `403 Forbidden`: User doesn't have access to podcast

**Implementation Notes**:
- Use `FileResponse` or `StreamingResponse` for efficient streaming
- Set appropriate cache headers
- Support conditional requests (If-Modified-Since)

---

### 5. Stream Voice Sample

**Endpoint**: `GET /api/v1/casters/{caster_id}/voice-sample`

**Purpose**: Stream caster voice sample with fallback to casters_ref

**Authentication**: Required (JWT Bearer token)

**Authorization**: User must own the podcast that contains the caster

**Fallback Logic**:

```python
# Pseudocode
caster = get_caster_by_id(caster_id)

if caster.voice_sample is not None:
    return stream_file(caster.voice_sample)
else:
    caster_ref = get_caster_ref_by_id(caster.caster_ref_id)
    return stream_file(caster_ref.voice_sample)
```

**Response** (200 OK):
- Binary audio data (audio/mpeg, audio/wav, or audio/webm)
- Headers:
  ```
  Content-Type: audio/mpeg
  Cache-Control: public, max-age=86400
  Content-Length: 150000
  ```

**Error Responses**:
- `404 Not Found`: Caster not found or no voice sample available
- `403 Forbidden`: User doesn't have access to this caster

**Implementation Notes**:
- Determine MIME type from file extension
- Use `FileResponse` for efficient streaming
- Support range requests (HTTP 206 Partial Content) for seeking
- Set appropriate cache headers

---

### 6. Get Episode Segments

**Endpoint**: `GET /api/v1/episodes/{episode_id}/segments`

**Purpose**: Retrieve all segments for an episode with audio paths

**Authentication**: Required (JWT Bearer token)

**Authorization**: User must own the podcast that contains the episode

**Response** (200 OK):

```json
{
  "episode_id": 456,
  "segments": [
    {
      "segment_id": 1001,
      "segment_type": "intro",
      "segment_order": 1,
      "script_text": "Welcome to Tech News Daily...",
      "audio_file_path": "/output/episodes/456/segment_1001.wav",
      "audio_url": "/api/v1/segments/1001/audio",
      "duration_seconds": 30,
      "caster_ids": [1]
    },
    {
      "segment_id": 1002,
      "segment_type": "topic",
      "segment_order": 2,
      "script_text": "Today's first story...",
      "audio_file_path": "/output/episodes/456/segment_1002.wav",
      "audio_url": "/api/v1/segments/1002/audio",
      "duration_seconds": 210,
      "caster_ids": [1, 2]
    }
  ],
  "total_duration_seconds": 900
}
```

**Implementation Notes**:
- Order segments by `segment_order` ASC
- Calculate total duration by summing all segments
- Include audio URL for frontend streaming
- Join with casters to get caster IDs per segment

---

### 7. Stream Segment Audio

**Endpoint**: `GET /api/v1/segments/{segment_id}/audio`

**Purpose**: Stream individual segment audio file

**Authentication**: Required (JWT Bearer token)

**Authorization**: User must own the podcast that contains the episode

**Response** (200 OK):
- Binary audio data (audio/wav or audio/mpeg)
- Headers:
  ```
  Content-Type: audio/wav
  Accept-Ranges: bytes
  Content-Length: 2500000
  Cache-Control: public, max-age=86400
  ```

**Error Responses**:
- `404 Not Found`: Segment not found or audio not generated
- `403 Forbidden`: User doesn't have access to this segment

**Implementation Notes**:
- Support HTTP range requests for seeking (RFC 7233)
- Use `FileResponse` for efficient streaming
- Handle both local filesystem and S3 storage paths

---

### 8. Update Episode Metadata

**Endpoint**: `PATCH /api/v1/episodes/{episode_id}/metadata`

**Purpose**: Update episode title and description

**Authentication**: Required (JWT Bearer token)

**Authorization**: User must own the podcast that contains the episode

**Request Body**:

```json
{
  "title": "Episode 42: AI Breakthroughs - Updated",
  "description": "Updated description with more context"
}
```

**Validation Rules**:
- `title`: Optional, 3-500 chars
- `description`: Optional, max 2000 chars
- At least one field must be provided

**Response** (200 OK):

```json
{
  "episode_id": 456,
  "title": "Episode 42: AI Breakthroughs - Updated",
  "description": "Updated description",
  "updated_date": "2025-11-11T10:45:00Z",
  "message": "Episode metadata updated successfully"
}
```

**Error Responses**:
- `400 Bad Request`: Validation errors or no fields provided
- `403 Forbidden`: User doesn't own the episode
- `404 Not Found`: Episode not found

---

### 9. Generate Share Link

**Endpoint**: `POST /api/v1/episodes/{episode_id}/share`

**Purpose**: Generate shareable link for episode

**Authentication**: Required (JWT Bearer token)

**Authorization**: User must own the podcast that contains the episode

**Request Body** (optional):

```json
{
  "platform": "twitter"
}
```

**Response** (200 OK):

```json
{
  "episode_id": 456,
  "share_link": "https://podforger.com/podcasts/123/episodes/456",
  "share_text": "Check out Episode 42: AI Breakthroughs on Tech News Daily",
  "twitter_share_url": "https://twitter.com/intent/tweet?text=...",
  "linkedin_share_url": "https://www.linkedin.com/sharing/share-offsite/?url=...",
  "email_subject": "Episode 42: AI Breakthroughs",
  "email_body": "I thought you might enjoy this podcast episode..."
}
```

**Implementation Notes**:
- Generate canonical URL: `{BASE_URL}/podcasts/{podcast_id}/episodes/{episode_id}`
- URL-encode text for social media share URLs
- Include episode title, description, and podcast name in share text

---

### 10. Archive Podcast (Soft Delete)

**Endpoint**: `DELETE /api/v1/podcasts/{podcast_id}`

**Purpose**: Soft delete (archive) a podcast

**Authentication**: Required (JWT Bearer token)

**Authorization**: User must own the podcast

**Response** (200 OK):

```json
{
  "podcast_id": 123,
  "message": "Podcast archived successfully"
}
```

**Error Responses**:
- `403 Forbidden`: User doesn't own the podcast
- `404 Not Found`: Podcast not found

**Implementation Notes**:
- Set `podcasts.is_active = false` (soft delete)
- Do NOT delete episodes or audio files
- Archived podcasts can be restored by setting `is_active = true`
- Update `updated_date` timestamp

---

### 11. Archive Episode (Soft Delete)

**Endpoint**: `DELETE /api/v1/episodes/{episode_id}`

**Purpose**: Soft delete (archive) an episode

**Authentication**: Required (JWT Bearer token)

**Authorization**: User must own the podcast that contains the episode

**Response** (200 OK):

```json
{
  "episode_id": 456,
  "message": "Episode archived successfully"
}
```

**Error Responses**:
- `403 Forbidden`: User doesn't own the episode
- `404 Forbidden`: Episode not found

**Implementation Notes**:
- Set `episodes.is_active = false` (soft delete)
- Do NOT delete audio files or segments
- Archived episodes can be restored
- Update `updated_date` timestamp

---

## Service Layer

### PodcastService

**File**: `backend/app/services/podcast_service.py`

#### New/Modified Methods

**`get_enhanced_detail(podcast_id: int, user_id: int) -> PodcastDetailResponse`**

Purpose: Retrieve podcast with all relationships loaded efficiently

```python
async def get_enhanced_detail(
    self,
    podcast_id: int,
    user_id: int
) -> PodcastDetailResponse:
    """
    Retrieve podcast with casters, content areas, schedule, and episode stats.

    Uses eager loading to avoid N+1 queries.
    Enforces ownership check.

    Args:
        podcast_id: Podcast ID
        user_id: Authenticated user ID

    Returns:
        PodcastDetailResponse with all relationships

    Raises:
        NotFoundException: Podcast not found
        ForbiddenException: User doesn't own podcast
    """
    # Implementation details...
```

**`update_podcast(podcast_id: int, user_id: int, update_data: PodcastUpdateRequest) -> Podcast`**

Purpose: Update podcast with validation and transaction safety

```python
async def update_podcast(
    self,
    podcast_id: int,
    user_id: int,
    update_data: PodcastUpdateRequest
) -> Podcast:
    """
    Update podcast configuration with validation.

    Validates:
    - Content area count <= max_content_areas (configurable)
    - Casters exist and are accessible
    - Schedule format and constraints

    Uses transaction: Rollback if any update fails.

    Args:
        podcast_id: Podcast ID
        user_id: Authenticated user ID
        update_data: Update request data

    Returns:
        Updated Podcast model

    Raises:
        ValidationException: Invalid data
        ForbiddenException: User doesn't own podcast
    """
    # Implementation details...
```

**`archive_podcast(podcast_id: int, user_id: int) -> None`**

Purpose: Soft delete podcast

```python
async def archive_podcast(
    self,
    podcast_id: int,
    user_id: int
) -> None:
    """
    Archive (soft delete) a podcast.

    Sets is_active = false without deleting data.

    Args:
        podcast_id: Podcast ID
        user_id: Authenticated user ID

    Raises:
        ForbiddenException: User doesn't own podcast
    """
    # Implementation details...
```

---

### CoverImageService

**File**: `backend/app/services/cover_image_service.py` (NEW)

#### Methods

**`upload_and_crop(podcast_id: int, image_file: UploadFile, crop_params: CropParams) -> str`**

Purpose: Upload, crop, and save podcast cover image

```python
async def upload_and_crop(
    self,
    podcast_id: int,
    image_file: UploadFile,
    crop_params: Optional[CropParams] = None
) -> str:
    """
    Upload and process podcast cover image.

    Steps:
    1. Validate file type and size
    2. Load image with PIL
    3. Crop if parameters provided
    4. Resize to 1024x1024 (full) and 256x256 (thumbnail)
    5. Save to storage (filesystem or S3)
    6. Update database with new path

    Args:
        podcast_id: Podcast ID
        image_file: Uploaded image file
        crop_params: Optional crop parameters (x, y, width, height)

    Returns:
        Cover image URL path

    Raises:
        ValidationException: Invalid file type or size
        ImageProcessingException: Failed to process image
    """
    # Implementation details...
```

**`get_image(podcast_id: int, size: str = 'full') -> FileResponse`**

Purpose: Retrieve cover image for streaming

```python
def get_image(
    self,
    podcast_id: int,
    size: str = 'full'
) -> FileResponse:
    """
    Get cover image file for streaming.

    Args:
        podcast_id: Podcast ID
        size: 'full' (1024x1024) or 'thumbnail' (256x256)

    Returns:
        FileResponse with image data

    Raises:
        NotFoundException: Image not found
    """
    # Implementation details...
```

---

### CasterService

**File**: `backend/app/services/caster_service.py`

#### New Methods

**`get_voice_sample(caster_id: int, user_id: int) -> FileResponse`**

Purpose: Stream voice sample with fallback logic

```python
async def get_voice_sample(
    self,
    caster_id: int,
    user_id: int
) -> FileResponse:
    """
    Stream caster voice sample with fallback to casters_ref.

    Logic:
    1. Fetch caster with eager loading of caster_ref
    2. If caster.voice_sample exists → stream it
    3. Else if caster_ref.voice_sample exists → stream it
    4. Else → raise NotFoundException

    Args:
        caster_id: Caster ID
        user_id: User ID (for ownership check)

    Returns:
        FileResponse with audio data

    Raises:
        NotFoundException: No voice sample available
        ForbiddenException: User doesn't have access
    """
    # Implementation details...
```

---

### EpisodeService

**File**: `backend/app/services/episode_service.py`

#### New/Modified Methods

**`get_segments_with_audio(episode_id: int, user_id: int) -> EpisodeSegmentsResponse`**

Purpose: Retrieve all segments for episode with audio URLs

```python
async def get_segments_with_audio(
    self,
    episode_id: int,
    user_id: int
) -> EpisodeSegmentsResponse:
    """
    Get all segments for episode with audio URLs.

    Args:
        episode_id: Episode ID
        user_id: User ID (for ownership check)

    Returns:
        EpisodeSegmentsResponse with segments and total duration

    Raises:
        NotFoundException: Episode not found
        ForbiddenException: User doesn't own episode
    """
    # Implementation details...
```

**`update_metadata(episode_id: int, user_id: int, update_data: EpisodeMetadataUpdate) -> Episode`**

Purpose: Update episode title and description

```python
async def update_metadata(
    self,
    episode_id: int,
    user_id: int,
    update_data: EpisodeMetadataUpdate
) -> Episode:
    """
    Update episode metadata (title, description).

    Args:
        episode_id: Episode ID
        user_id: User ID (for ownership check)
        update_data: Update data

    Returns:
        Updated Episode model

    Raises:
        ValidationException: Invalid data
        ForbiddenException: User doesn't own episode
    """
    # Implementation details...
```

**`generate_share_link(episode_id: int, user_id: int, platform: Optional[str] = None) -> ShareLinkResponse`**

Purpose: Generate shareable links for episode

```python
async def generate_share_link(
    self,
    episode_id: int,
    user_id: int,
    platform: Optional[str] = None
) -> ShareLinkResponse:
    """
    Generate shareable links for episode.

    Generates:
    - Canonical episode URL
    - Twitter share URL
    - LinkedIn share URL
    - Email subject and body

    Args:
        episode_id: Episode ID
        user_id: User ID (for ownership check)
        platform: Optional platform hint ('twitter', 'linkedin')

    Returns:
        ShareLinkResponse with URLs and text
    """
    # Implementation details...
```

**`archive_episode(episode_id: int, user_id: int) -> None`**

Purpose: Soft delete episode

```python
async def archive_episode(
    self,
    episode_id: int,
    user_id: int
) -> None:
    """
    Archive (soft delete) an episode.

    Sets is_active = false without deleting audio files.

    Args:
        episode_id: Episode ID
        user_id: User ID (for ownership check)

    Raises:
        ForbiddenException: User doesn't own episode
    """
    # Implementation details...
```

---

### SegmentService

**File**: `backend/app/services/segment_service.py` (NEW)

#### Methods

**`get_audio_stream(segment_id: int, user_id: int) -> FileResponse`**

Purpose: Stream segment audio file

```python
async def get_audio_stream(
    self,
    segment_id: int,
    user_id: int
) -> FileResponse:
    """
    Stream segment audio file with range request support.

    Supports HTTP range requests for seeking (RFC 7233).

    Args:
        segment_id: Segment ID
        user_id: User ID (for ownership check)

    Returns:
        FileResponse with audio data

    Raises:
        NotFoundException: Segment or audio file not found
        ForbiddenException: User doesn't own segment
    """
    # Implementation details...
```

---

## Business Logic

### Content Area Validation

**Max Content Areas Enforcement**:

```python
# Fetch max from config
max_content_areas = await config_service.get_int('max_content_areas', default=5)

# Validate request
if len(update_data.content_area_ids) > max_content_areas:
    raise ValidationException(
        f"Maximum {max_content_areas} content areas allowed. "
        f"Provided: {len(update_data.content_area_ids)}"
    )
```

### Schedule Validation

**Frequency-Based Validation**:

```python
schedule = update_data.schedule

if schedule.frequency == 'weekly':
    if schedule.day_of_week is None:
        raise ValidationException("day_of_week required for weekly frequency")
    if not (0 <= schedule.day_of_week <= 6):
        raise ValidationException("day_of_week must be 0-6 (Mon-Sun)")

if schedule.frequency == 'manual':
    schedule.day_of_week = None
    schedule.time_of_day = None
else:
    if not schedule.time_of_day:
        raise ValidationException(f"time_of_day required for {schedule.frequency} frequency")
    if not re.match(r'^([01]\d|2[0-3]):[0-5]\d$', schedule.time_of_day):
        raise ValidationException("time_of_day must be in HH:MM format")
```

### Voice Sample Fallback Logic

**Caster → Caster Ref Fallback**:

```python
# Fetch caster with eager loading
caster = await session.execute(
    select(Caster)
    .options(joinedload(Caster.caster_ref))
    .where(Caster.caster_id == caster_id)
)
caster = caster.scalar_one_or_none()

if not caster:
    raise NotFoundException("Caster not found")

# Determine voice sample path
if caster.voice_sample:
    voice_sample_path = caster.voice_sample
elif caster.caster_ref and caster.caster_ref.voice_sample:
    voice_sample_path = caster.caster_ref.voice_sample
else:
    raise NotFoundException("No voice sample available for this caster")

# Stream file
return FileResponse(
    path=voice_sample_path,
    media_type=get_mime_type(voice_sample_path)
)
```

### Soft Delete Behavior

**Podcasts and Episodes**:

```python
# Soft delete (preserves data)
podcast.is_active = False
podcast.updated_date = datetime.utcnow()
await session.commit()

# Restore (future enhancement)
podcast.is_active = True
await session.commit()
```

**Rationale**:
- Preserves user data for recovery
- Maintains referential integrity
- Enables "undo" functionality
- Supports compliance requirements (data retention)

---

## TDD Requirements

### Unit Tests

**Target**: 90%+ code coverage for service layer

**Test Files**:
- `tests/unit/services/test_podcast_service.py`
- `tests/unit/services/test_cover_image_service.py`
- `tests/unit/services/test_caster_service.py`
- `tests/unit/services/test_episode_service.py`
- `tests/unit/services/test_segment_service.py`

**Test Categories**:

1. **Happy Path Tests**:
   - Successful podcast detail retrieval
   - Successful podcast update
   - Successful cover image upload
   - Voice sample fallback logic (both branches)
   - Episode metadata update
   - Share link generation
   - Soft delete

2. **Error Handling Tests**:
   - Podcast not found (404)
   - Unauthorized access (403)
   - Validation errors (400, 422)
   - Invalid image file (400)
   - Missing voice sample (404)
   - Max content areas exceeded (400)
   - Invalid schedule configuration (400)

3. **Edge Cases**:
   - Empty content area list (validation)
   - Null crop parameters (skip cropping)
   - Caster without caster_ref (NotFoundException)
   - Episode with no segments
   - Large image file (413)

**Example Test**:

```python
@pytest.mark.asyncio
async def test_get_voice_sample_uses_caster_voice_sample_when_available(
    podcast_service, db_session, user, podcast, caster
):
    """Should use caster.voice_sample when available (no fallback)"""
    # Arrange
    caster.voice_sample = "/audio/caster_custom_voice.mp3"
    await db_session.commit()

    # Act
    response = await podcast_service.get_voice_sample(
        caster_id=caster.caster_id,
        user_id=user.user_id
    )

    # Assert
    assert response.path == "/audio/caster_custom_voice.mp3"
    assert response.media_type == "audio/mpeg"


@pytest.mark.asyncio
async def test_get_voice_sample_falls_back_to_caster_ref(
    podcast_service, db_session, user, podcast, caster, caster_ref
):
    """Should fall back to caster_ref.voice_sample when caster.voice_sample is null"""
    # Arrange
    caster.voice_sample = None
    caster.caster_ref_id = caster_ref.caster_ref_id
    caster_ref.voice_sample = "/audio/ref_voice_sample.mp3"
    await db_session.commit()

    # Act
    response = await podcast_service.get_voice_sample(
        caster_id=caster.caster_id,
        user_id=user.user_id
    )

    # Assert
    assert response.path == "/audio/ref_voice_sample.mp3"
```

### Integration Tests

**Target**: Critical path coverage with database round-trip

**Test Files**:
- `tests/integration/api/test_podcasts_enhanced.py`
- `tests/integration/api/test_episodes_metadata.py`
- `tests/integration/services/test_cover_image_service.py`

**Test Scenarios**:

1. **End-to-End Podcast Update**:
   - Create podcast
   - Update with new casters, content areas, schedule
   - Verify junction table updates
   - Verify JSONB schedule storage

2. **Cover Image Upload Flow**:
   - Upload image via API
   - Verify file saved to storage
   - Verify database updated
   - Retrieve image and verify content

3. **Voice Sample Streaming**:
   - Create caster with custom voice sample
   - Stream via API, verify audio data
   - Create caster without voice sample (use ref)
   - Stream via API, verify fallback to ref

4. **Episode Metadata Update**:
   - Update title and description
   - Verify database changes
   - Verify updated_date timestamp

5. **Soft Delete Flow**:
   - Archive podcast
   - Verify is_active = false
   - Verify episodes still exist
   - Verify audio files preserved

---

## Security Requirements

### Authentication

**All endpoints require JWT bearer token** (except public endpoints in future).

```python
from fastapi import Depends
from app.auth.dependencies import get_current_user

@router.get("/podcasts/{podcast_id}")
async def get_podcast_detail(
    podcast_id: int,
    current_user: User = Depends(get_current_user)
):
    # current_user.user_id available
```

### Authorization

**Ownership checks required** for all resource access:

```python
# Check podcast ownership
podcast = await podcast_service.get_by_id(podcast_id)
if podcast.user_id != current_user.user_id:
    raise ForbiddenException("You don't have access to this podcast")
```

### Input Validation

**Pydantic schemas for all requests**:

```python
from pydantic import BaseModel, Field, validator

class PodcastUpdateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    schedule: ScheduleConfig
    caster_ids: List[int] = Field(..., min_length=1)
    content_area_ids: List[int] = Field(..., min_length=1, max_length=5)

    @validator('content_area_ids')
    def validate_content_areas(cls, v):
        if len(v) > 5:
            raise ValueError("Maximum 5 content areas allowed")
        return v
```

### File Upload Security

**Image Upload Validation**:

```python
# File type whitelist
ALLOWED_IMAGE_TYPES = {'image/jpeg', 'image/png', 'image/webp'}

# File size limit
MAX_IMAGE_SIZE = 5 * 1024 * 1024  # 5MB

# Validation
if file.content_type not in ALLOWED_IMAGE_TYPES:
    raise ValidationException("Invalid file type. Allowed: JPEG, PNG, WebP")

file_size = await file.read()
if len(file_size) > MAX_IMAGE_SIZE:
    raise ValidationException("File size exceeds 5MB limit")
```

**Path Traversal Prevention**:

```python
# Sanitize filename
import os
import uuid

def safe_filename(podcast_id: int, original_filename: str) -> str:
    ext = os.path.splitext(original_filename)[1].lower()
    if ext not in ['.jpg', '.jpeg', '.png', '.webp']:
        raise ValidationException("Invalid file extension")

    timestamp = int(datetime.utcnow().timestamp())
    return f"podcast_{podcast_id}_cover_{timestamp}{ext}"
```

### SQL Injection Prevention

**Use SQLAlchemy parameterized queries** (never string concatenation):

```python
# ✅ GOOD: Parameterized query
stmt = select(Podcast).where(Podcast.podcast_id == podcast_id)

# ❌ BAD: String concatenation (vulnerable to SQL injection)
query = f"SELECT * FROM podcasts WHERE podcast_id = {podcast_id}"
```

---

## Performance Requirements

### Database Query Optimization

**Avoid N+1 Queries**:

```python
# Use joinedload for eager loading
stmt = (
    select(Podcast)
    .options(
        joinedload(Podcast.casters),
        joinedload(Podcast.content_areas),
    )
    .where(Podcast.podcast_id == podcast_id)
)
```

**Indexing** (existing indexes used):

```sql
-- podcasts table
CREATE INDEX idx_podcasts_user_id ON podcasts(user_id);
CREATE INDEX idx_podcasts_is_active ON podcasts(is_active);

-- casters table
CREATE INDEX idx_casters_caster_ref_id ON casters(caster_ref_id);

-- episode_segments table
CREATE INDEX idx_segments_episode_id ON episode_segments(episode_id);
```

### Response Time Targets

| Endpoint | Target | Rationale |
|----------|--------|-----------|
| GET podcast detail | < 200ms | Database query + joins |
| PUT podcast update | < 500ms | Transaction with junction table updates |
| POST cover upload | < 2s | Image processing (crop + resize) |
| GET voice sample | < 100ms | File streaming (cached) |
| GET segment audio | < 200ms | File streaming (range requests) |

### Caching Strategy

**HTTP Caching Headers**:

```python
# Static assets (images, audio)
@router.get("/podcasts/{podcast_id}/cover")
async def get_cover_image(podcast_id: int):
    return FileResponse(
        path=image_path,
        media_type="image/jpeg",
        headers={
            "Cache-Control": "public, max-age=31536000",  # 1 year
            "Last-Modified": last_modified_date,
        }
    )
```

**Application-Level Caching** (optional future enhancement):

```python
# Redis cache for podcast detail
@cached(ttl=300)  # 5 minutes
async def get_podcast_detail(podcast_id: int):
    # ...
```

---

## Error Handling

### Standard Error Responses

**Use FastAPI HTTPException**:

```python
from fastapi import HTTPException, status

# 404 Not Found
if not podcast:
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Podcast not found"
    )

# 403 Forbidden
if podcast.user_id != current_user.user_id:
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You don't have permission to access this podcast"
    )

# 400 Bad Request
if len(content_area_ids) > max_content_areas:
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"Maximum {max_content_areas} content areas allowed"
    )
```

### Validation Error Responses

**Pydantic validation errors** (422 Unprocessable Entity):

```json
{
  "detail": [
    {
      "loc": ["body", "schedule", "time_of_day"],
      "msg": "time_of_day must be in HH:MM format",
      "type": "value_error"
    }
  ]
}
```

### Transaction Rollback

**Use database transactions** for multi-table updates:

```python
async with db_session.begin():
    # Update podcast
    podcast.title = update_data.title

    # Update junction table
    await db_session.execute(
        delete(PodcastContentArea).where(
            PodcastContentArea.podcast_id == podcast_id
        )
    )

    for content_area_id in update_data.content_area_ids:
        db_session.add(
            PodcastContentArea(
                podcast_id=podcast_id,
                content_area_id=content_area_id
            )
        )

    # If any error occurs, entire transaction is rolled back
```

---

## Documentation Updates

### Required Updates

**1. docs/api-design.md**:

Add all new endpoints with request/response schemas:
- Enhanced podcast detail endpoint
- Cover image upload/download endpoints
- Voice sample streaming endpoint
- Episode segments endpoint
- Segment audio streaming endpoint
- Episode metadata update endpoint
- Share link generation endpoint
- Soft delete endpoints

**2. docs/db_datamodel.md**:

**No schema changes required**, but verify existing tables are documented:
- Confirm `podcasts.cover_image_url` documented
- Confirm `podcasts.publication_schedule` JSONB structure documented
- Confirm `casters.voice_sample` and fallback relationship documented
- Confirm soft delete fields (`is_active`) documented

**3. CLAUDE.md**:

Update if new patterns introduced:
- Cover image upload pattern (if reusable)
- Voice sample fallback pattern (if reusable)

---

## Implementation Checklist

### Pre-Implementation

- [ ] Read F058-Overview-Enhanced-Podcast-View.md
- [ ] Read docs/db_datamodel.md (verify tables exist)
- [ ] Read docs/api-design.md (understand API conventions)
- [ ] Read CLAUDE.md (understand TDD requirements)

### TDD Workflow (RED-GREEN-REFACTOR)

**For each endpoint/service method**:

1. **🔴 RED: Write failing test first**
   - [ ] Write unit test for service method
   - [ ] Run test, verify it fails
   - [ ] Commit: "test: add failing test for {feature}"

2. **🟢 GREEN: Minimal implementation**
   - [ ] Implement service method to pass test
   - [ ] Run test, verify it passes
   - [ ] Commit: "feat: implement {feature}"

3. **🔵 REFACTOR: Clean up code**
   - [ ] Refactor for clarity and performance
   - [ ] Run tests, verify all still pass
   - [ ] Commit: "refactor: improve {feature}"

### Service Layer Implementation Order

- [ ] CoverImageService (upload, crop, save, retrieve)
- [ ] PodcastService.get_enhanced_detail()
- [ ] PodcastService.update_podcast()
- [ ] PodcastService.archive_podcast()
- [ ] CasterService.get_voice_sample()
- [ ] EpisodeService.get_segments_with_audio()
- [ ] SegmentService.get_audio_stream()
- [ ] EpisodeService.update_metadata()
- [ ] EpisodeService.generate_share_link()
- [ ] EpisodeService.archive_episode()

### API Endpoints Implementation Order

- [ ] GET /api/v1/podcasts/{podcast_id} (enhanced)
- [ ] PUT /api/v1/podcasts/{podcast_id}
- [ ] POST /api/v1/podcasts/{podcast_id}/cover
- [ ] GET /api/v1/podcasts/{podcast_id}/cover
- [ ] GET /api/v1/casters/{caster_id}/voice-sample
- [ ] GET /api/v1/episodes/{episode_id}/segments
- [ ] GET /api/v1/segments/{segment_id}/audio
- [ ] PATCH /api/v1/episodes/{episode_id}/metadata
- [ ] POST /api/v1/episodes/{episode_id}/share
- [ ] DELETE /api/v1/podcasts/{podcast_id} (soft delete)
- [ ] DELETE /api/v1/episodes/{episode_id} (soft delete)

### Testing

- [ ] Unit tests: 90%+ coverage for services
- [ ] Integration tests: API round-trip tests
- [ ] Test voice sample fallback logic (both branches)
- [ ] Test soft delete behavior (data preserved)
- [ ] Test content area max limit enforcement
- [ ] Test schedule validation (all frequencies)
- [ ] Test image upload validation (type, size, dimensions)
- [ ] Run full test suite: `pytest --cov=backend --cov-report=term-missing`

### Documentation

- [ ] Update docs/api-design.md with all new endpoints
- [ ] Verify docs/db_datamodel.md is accurate (no changes needed)
- [ ] Generate implementation report: docs/reports/F058-Backend-implementation-report.md

### Code Review Preparation

- [ ] Run linter: `ruff check backend/`
- [ ] Run type checker: `mypy backend/`
- [ ] Run security scanner: `bandit -r backend/`
- [ ] Verify test coverage >= 85%
- [ ] Verify all critical paths tested
- [ ] Self-review code for quality

---

## Definition of Done

**Feature F058-Backend is complete when**:

✅ All service methods implemented with TDD
✅ All API endpoints implemented and tested
✅ Unit test coverage >= 90% for services
✅ Integration tests cover critical user flows
✅ Voice sample fallback logic tested (both branches)
✅ Soft delete preserves data (verified in tests)
✅ Content area max limit enforced (verified in tests)
✅ Image upload validates type, size, dimensions
✅ Schedule validation covers all frequencies
✅ docs/api-design.md updated with all endpoints
✅ docs/db_datamodel.md verified (no changes needed)
✅ All tests passing (pytest shows 100% pass rate)
✅ Linter passes (ruff check clean)
✅ Type checker passes (mypy clean)
✅ Security scanner passes (bandit clean)
✅ Implementation report generated

---

**Document Status**: Ready for Implementation
**Approved By**: [To be filled after review]
**Implementation Start**: [To be scheduled]
