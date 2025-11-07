# Design Document: Podcast Creation Wizard - Backend Phase 3

**Document ID**: `DD-F004-Backend-Phase3-API-Endpoints`
**Status**: `DRAFT`
**Created**: 2025-11-06
**Prerequisites**: Phase 1 (Database) + Phase 2 (Schemas & Services)

---

## Overview

This document specifies all 12 REST API endpoints for the podcast creation wizard, including:
- Cover image upload/download/placeholder
- Podcast CRUD operations with camelCase responses
- Content area listing
- Caster reference listing and media streaming
- Public/private toggling and archival

**Related Documents**:
- Phase 1: DD-F004-Backend-Podcast-Creation-Wizard.md
- Phase 2: DD-F004-Backend-Phase2-Schemas-Services.md
- Phase 4: DD-F004-Backend-Phase4-Scheduling-Integration.md

---

## 1. API Endpoint Specifications

### 1.1 Cover Image Endpoints

#### **POST /api/v1/podcasts/upload-cover**

Upload and validate cover image, return base64 data URL for preview.

**Authentication**: Required (JWT)

**Request**:
```http
POST /api/v1/podcasts/upload-cover
Content-Type: multipart/form-data
Authorization: Bearer <token>

file: <binary image data>
```

**Response** (200 OK):
```json
{
  "url": "data:image/jpeg;base64,/9j/4AAQSkZJRg...",
  "contentType": "image/jpeg",
  "sizeBytes": 245678
}
```

**Errors**:
- 400: Invalid image type, size exceeds limit, corrupted file
- 401: Unauthorized
- 413: Payload too large (if > nginx limit)

**Implementation**:
```python
@router.post("/upload-cover", response_model=CoverImageUploadResponse)
async def upload_cover_image(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Upload cover image and return base64 data URL"""
    # Read file
    contents = await file.read()
    content_type = file.content_type

    # Validate
    await validate_cover_image(db, contents, content_type)

    # Encode to base64 for preview
    data_url = encode_image_to_base64(contents, content_type)

    return CoverImageUploadResponse(
        url=data_url,
        contentType=content_type,
        sizeBytes=len(contents)
    )
```

---

#### **GET /api/v1/podcasts/{podcast_id}/cover**

Stream podcast cover image.

**Authentication**: Optional (public images accessible without auth)

**Response** (200 OK):
```http
Content-Type: image/jpeg
Content-Length: 245678
Cache-Control: public, max-age=86400

<binary image data>
```

**Errors**:
- 404: Podcast not found or no cover image

**Implementation**:
```python
from fastapi.responses import StreamingResponse
from io import BytesIO

@router.get("/{podcast_id}/cover")
async def get_podcast_cover(
    podcast_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Stream podcast cover image"""
    result = await db.execute(
        select(Podcast).where(Podcast.podcast_id == podcast_id)
    )
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(404, "Podcast not found")

    if not podcast.cover_image:
        # Fallback to placeholder
        return RedirectResponse(url="/api/v1/podcasts/placeholder-cover")

    return StreamingResponse(
        BytesIO(podcast.cover_image),
        media_type=podcast.cover_image_content_type or "image/jpeg",
        headers={
            "Cache-Control": "public, max-age=86400",  # 24 hours
            "Content-Length": str(len(podcast.cover_image))
        }
    )
```

---

#### **GET /api/v1/podcasts/placeholder-cover**

Return default placeholder image for podcasts without covers.

**Authentication**: None

**Response** (200 OK):
```http
Content-Type: image/jpeg
Cache-Control: public, max-age=604800

<placeholder image binary>
```

**Implementation**:
```python
@router.get("/placeholder-cover")
async def get_placeholder_cover():
    """Return default placeholder cover image"""
    image_bytes, content_type = generate_placeholder_image()

    return StreamingResponse(
        BytesIO(image_bytes),
        media_type=content_type,
        headers={
            "Cache-Control": "public, max-age=604800"  # 7 days
        }
    )
```

---

### 1.2 Podcast CRUD Endpoints

#### **POST /api/v1/podcasts**

Create new podcast from wizard data.

**Authentication**: Required

**Request**:
```json
{
  "title": "Tech News Daily",
  "description": "Daily technology news and analysis",
  "language": "en",
  "coverImageData": "data:image/jpeg;base64,...",
  "targetDurationMinutes": 30,
  "segmentMix": { /* ... */ },
  "episodeFrequency": "daily",
  "publicationSchedule": {"timeOfDay": "09:00"},
  "hostCasterId": 1,
  "guestCasterIds": [2, 3],
  "contentAreaIds": [1, 2]
}
```

**Response** (201 Created):
```json
{
  "podcastId": 1,
  "userId": 1,
  "title": "Tech News Daily",
  "language": "en",
  "coverImageUrl": "/api/v1/podcasts/1/cover",
  "status": "active",
  "isPublic": false,
  /* ... other fields in camelCase */
}
```

**Errors**:
- 400: Validation error (invalid segment config, etc.)
- 401: Unauthorized
- 404: Referenced caster or content area not found
- 422: Business logic error

**Implementation**:
```python
@router.post("", response_model=PodcastResponse, status_code=status.HTTP_201_CREATED)
async def create_podcast(
    request: PodcastCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create new podcast from wizard data"""
    # Validate casters exist
    await validate_casters_exist(db, request.hostCasterId, request.guestCasterIds)

    # Validate content areas exist
    await validate_content_areas_exist(db, request.contentAreaIds)

    # Decode cover image if provided
    cover_image_bytes = None
    cover_image_type = None
    if request.coverImageData:
        cover_image_bytes, cover_image_type = decode_base64_image(request.coverImageData)
        await validate_cover_image(db, cover_image_bytes, cover_image_type)

    # Create podcast
    podcast = Podcast(
        user_id=current_user.id,
        title=request.title,
        description=request.description,
        language_code=request.language,
        cover_image=cover_image_bytes,
        cover_image_content_type=cover_image_type,
        target_duration_minutes=request.targetDurationMinutes,
        segment_mix=request.segmentMix.model_dump(),
        episode_frequency=request.episodeFrequency,
        publication_schedule=request.publicationSchedule.model_dump() if request.publicationSchedule else None,
        eligible_host_casters=[request.hostCasterId],
        eligible_guest_casters=request.guestCasterIds,
        status='active',
        is_public=False,  # Default to private
        is_active=True
    )
    db.add(podcast)

    # Create caster instances
    await create_podcast_casters(db, podcast, request.hostCasterId, request.guestCasterIds)

    # Link content areas
    await link_content_areas(db, podcast, request.contentAreaIds)

    await db.commit()
    await db.refresh(podcast)

    # Build response
    return build_podcast_response(podcast)
```

---

#### **GET /api/v1/podcasts**

List podcasts for current user with pagination.

**Authentication**: Required

**Query Parameters**:
- `page` (int, default=1): Page number
- `pageSize` (int, default=20, max=100): Items per page
- `status` (string, optional): Filter by status ('active', 'archived')
- `isPublic` (bool, optional): Filter by public/private

**Response** (200 OK):
```json
{
  "items": [
    { "podcastId": 1, /* ... */ },
    { "podcastId": 2, /* ... */ }
  ],
  "totalCount": 15,
  "page": 1,
  "pageSize": 20,
  "totalPages": 1
}
```

**Implementation**:
```python
@router.get("", response_model=PodcastListResponse)
async def list_podcasts(
    page: int = Query(1, ge=1),
    pageSize: int = Query(20, ge=1, le=100),
    status: Optional[str] = Query(None, pattern="^(active|archived)$"),
    isPublic: Optional[bool] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List podcasts for current user with filters"""
    query = select(Podcast).where(Podcast.user_id == current_user.id)

    if status:
        query = query.where(Podcast.status == status)
    if isPublic is not None:
        query = query.where(Podcast.is_public == isPublic)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_count = await db.scalar(count_query)

    # Paginate
    offset = (page - 1) * pageSize
    query = query.offset(offset).limit(pageSize).order_by(Podcast.created_date.desc())

    result = await db.execute(query)
    podcasts = result.scalars().all()

    return PodcastListResponse(
        items=[build_podcast_response(p) for p in podcasts],
        totalCount=total_count,
        page=page,
        pageSize=pageSize,
        totalPages=(total_count + pageSize - 1) // pageSize
    )
```

---

#### **GET /api/v1/podcasts/{podcast_id}**

Get podcast details by ID.

**Authentication**: Required

**Response** (200 OK): Same as PodcastResponse

**Errors**:
- 404: Podcast not found
- 403: Not authorized (podcast belongs to different user)

---

#### **PATCH /api/v1/podcasts/{podcast_id}**

Partial update of podcast.

**Authentication**: Required

**Request**: Any subset of PodcastUpdateRequest fields

**Response** (200 OK): Updated PodcastResponse

---

#### **DELETE /api/v1/podcasts/{podcast_id}**

Soft delete podcast (set status=archived, is_public=false).

**Authentication**: Required

**Response** (204 No Content)

**Implementation**:
```python
@router.delete("/{podcast_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_podcast(
    podcast_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Soft delete podcast (archive)"""
    podcast = await get_podcast_or_404(db, podcast_id, current_user.id)

    podcast.status = 'archived'
    podcast.is_public = False
    podcast.archived_at = func.now()

    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
```

---

#### **PATCH /api/v1/podcasts/{podcast_id}/publish**

Toggle podcast public/private status.

**Authentication**: Required

**Request**:
```json
{
  "isPublic": true
}
```

**Response** (200 OK): Updated PodcastResponse

**Implementation**:
```python
@router.patch("/{podcast_id}/publish", response_model=PodcastResponse)
async def publish_podcast(
    podcast_id: int,
    request: PodcastPublishRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Toggle podcast public/private status"""
    podcast = await get_podcast_or_404(db, podcast_id, current_user.id)

    # Cannot publish archived podcasts
    if podcast.status == 'archived':
        raise HTTPException(400, "Cannot publish archived podcast")

    podcast.is_public = request.isPublic
    await db.commit()
    await db.refresh(podcast)

    return build_podcast_response(podcast)
```

---

### 1.3 Content Area Endpoints

#### **GET /api/v1/content-areas**

List all active content areas for wizard selection.

**Authentication**: Required

**Response** (200 OK):
```json
[
  {
    "contentAreaId": 1,
    "name": "Technology",
    "slug": "technology",
    "description": "Tech news and innovations",
    "iconName": "cpu",
    "displayOrder": 1,
    "isActive": true
  },
  /* ... */
]
```

**Implementation**:
```python
@router.get("/content-areas", response_model=List[ContentAreaResponse])
async def list_content_areas(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List all active content areas"""
    result = await db.execute(
        select(ContentArea)
        .where(ContentArea.is_active == True)
        .order_by(ContentArea.display_order, ContentArea.name)
    )
    content_areas = result.scalars().all()

    return [ContentAreaResponse.model_validate(ca) for ca in content_areas]
```

---

### 1.4 Caster Reference Endpoints

#### **GET /api/v1/casters/references**

List caster references filtered by content areas.

**Authentication**: Required

**Query Parameters**:
- `contentAreaSlugs` (array of strings, optional): Filter by content areas

**Response** (200 OK):
```json
[
  {
    "casterRefId": 1,
    "contentAreaSlug": "technology",
    "casterName": "Alex Thompson",
    "casterBio": "Tech journalist...",
    "personalityTraits": "Analytical, curious",
    "expertiseAreas": ["AI", "Software"],
    "voiceFilename": "alex_tech_voice.wav",
    "languageCode": "en",
    "isActive": true,
    "hasAvatar": true,
    "hasVoiceSample": true,
    "avatarUrl": "/api/v1/casters/references/1/avatar",
    "voiceSampleUrl": "/api/v1/casters/references/1/voice-sample"
  },
  /* ... */
]
```

**Implementation**:
```python
@router.get("/casters/references", response_model=List[CasterReferenceResponse])
async def list_caster_references(
    contentAreaSlugs: Optional[List[str]] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List caster references, optionally filtered by content areas"""
    if contentAreaSlugs:
        casters = await get_casters_by_content_areas(db, contentAreaSlugs)
    else:
        casters = await get_all_active_casters(db)

    base_url = "/api/v1"
    return [build_caster_response(c, base_url) for c in casters]
```

---

#### **GET /api/v1/casters/references/{caster_ref_id}/avatar**

Stream caster avatar image.

**Authentication**: Required

**Response** (200 OK):
```http
Content-Type: image/jpeg
Cache-Control: public, max-age=86400

<binary image data>
```

**Errors**:
- 404: Caster or avatar not found

**Implementation**:
```python
@router.get("/casters/references/{caster_ref_id}/avatar")
async def get_caster_avatar(
    caster_ref_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Stream caster avatar image"""
    image_bytes, content_type = await get_caster_avatar(db, caster_ref_id)

    return StreamingResponse(
        BytesIO(image_bytes),
        media_type=content_type,
        headers={"Cache-Control": "public, max-age=86400"}
    )
```

---

#### **GET /api/v1/casters/references/{caster_ref_id}/voice-sample**

Stream caster voice sample audio.

**Authentication**: Required

**Response** (200 OK):
```http
Content-Type: audio/mpeg
Cache-Control: public, max-age=86400

<binary audio data>
```

**Errors**:
- 404: Caster or voice sample not found

**Implementation**:
```python
@router.get("/casters/references/{caster_ref_id}/voice-sample")
async def get_caster_voice_sample(
    caster_ref_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Stream caster voice sample audio"""
    audio_bytes, content_type = await get_caster_voice_sample(db, caster_ref_id)

    return StreamingResponse(
        BytesIO(audio_bytes),
        media_type=content_type,
        headers={"Cache-Control": "public, max-age=86400"}
    )
```

---

## 2. Helper Functions

### 2.1 Podcast Response Builder

**File**: `backend/app/services/podcast_service.py`

```python
def build_podcast_response(podcast: Podcast) -> PodcastResponse:
    """
    Build PodcastResponse from Podcast model with camelCase conversion.

    Args:
        podcast: Podcast model instance

    Returns:
        PodcastResponse with all fields properly mapped
    """
    # Extract host and guests from eligible arrays
    host_caster_id = podcast.eligible_host_casters[0] if podcast.eligible_host_casters else None
    guest_caster_ids = podcast.eligible_guest_casters or []

    # Build cover image URL
    cover_image_url = None
    if podcast.cover_image:
        cover_image_url = f"/api/v1/podcasts/{podcast.podcast_id}/cover"
    else:
        cover_image_url = "/api/v1/podcasts/placeholder-cover"

    # Get content area IDs from junction table (TODO: implement query)
    content_area_ids = []  # Query podcast_content_areas table

    return PodcastResponse(
        podcastId=podcast.podcast_id,
        userId=podcast.user_id,
        title=podcast.title,
        description=podcast.description,
        language=podcast.language_code,  # Map language_code → language
        coverImageUrl=cover_image_url,
        status=podcast.status,
        isPublic=podcast.is_public,
        targetDurationMinutes=podcast.target_duration_minutes,
        segmentMix=podcast.segment_mix,
        episodeFrequency=podcast.episode_frequency,
        publicationSchedule=podcast.publication_schedule,
        hostCasterId=host_caster_id,
        guestCasterIds=guest_caster_ids,
        contentAreaIds=content_area_ids,
        isActive=podcast.is_active,
        createdDate=podcast.created_date,
        archivedAt=podcast.archived_at
    )
```

### 2.2 Validation Helpers

```python
async def validate_casters_exist(
    db: AsyncSession,
    host_id: int,
    guest_ids: List[int]
) -> None:
    """Validate all caster reference IDs exist"""
    all_ids = [host_id] + guest_ids

    result = await db.execute(
        select(func.count())
        .select_from(CasterReference)
        .where(
            CasterReference.caster_ref_id.in_(all_ids),
            CasterReference.is_active == True
        )
    )
    count = result.scalar()

    if count != len(all_ids):
        raise HTTPException(404, "One or more caster references not found")


async def validate_content_areas_exist(
    db: AsyncSession,
    content_area_ids: List[int]
) -> None:
    """Validate all content area IDs exist"""
    result = await db.execute(
        select(func.count())
        .select_from(ContentArea)
        .where(
            ContentArea.content_area_id.in_(content_area_ids),
            ContentArea.is_active == True
        )
    )
    count = result.scalar()

    if count != len(content_area_ids):
        raise HTTPException(404, "One or more content areas not found")


async def get_podcast_or_404(
    db: AsyncSession,
    podcast_id: int,
    user_id: int
) -> Podcast:
    """Get podcast or raise 404, verify ownership"""
    result = await db.execute(
        select(Podcast).where(Podcast.podcast_id == podcast_id)
    )
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(404, "Podcast not found")

    if podcast.user_id != user_id:
        raise HTTPException(403, "Not authorized to access this podcast")

    return podcast
```

### 2.3 Caster Creation

```python
async def create_podcast_casters(
    db: AsyncSession,
    podcast: Podcast,
    host_ref_id: int,
    guest_ref_ids: List[int]
) -> None:
    """
    Create Caster instances for podcast from caster references.

    Args:
        db: Database session
        podcast: Podcast instance
        host_ref_id: Host caster reference ID
        guest_ref_ids: Guest caster reference IDs
    """
    # Create host caster
    host_ref = await get_caster_reference_by_id(db, host_ref_id)
    host_caster = Caster(
        podcast_id=podcast.podcast_id,
        caster_ref_id=host_ref_id,
        caster_name=host_ref.caster_name,
        caster_bio=host_ref.caster_bio,
        role='host',
        personality_traits=host_ref.personality_traits,
        expertise_areas=host_ref.expertise_areas,
        voice_provider='vibevoice',  # TODO: from config
        voice_id=host_ref.voice_filename,
        language_code=host_ref.language_code,
        is_active=True
    )
    db.add(host_caster)

    # Create guest casters
    for guest_ref_id in guest_ref_ids:
        guest_ref = await get_caster_reference_by_id(db, guest_ref_id)
        guest_caster = Caster(
            podcast_id=podcast.podcast_id,
            caster_ref_id=guest_ref_id,
            caster_name=guest_ref.caster_name,
            caster_bio=guest_ref.caster_bio,
            role='guest',
            personality_traits=guest_ref.personality_traits,
            expertise_areas=guest_ref.expertise_areas,
            voice_provider='vibevoice',
            voice_id=guest_ref.voice_filename,
            language_code=guest_ref.language_code,
            is_active=True
        )
        db.add(guest_caster)
```

---

## 3. Testing Strategy

### 3.1 Integration Tests

**File**: `tests/integration/api/test_podcast_wizard_api.py`

**Key Test Scenarios**:
```python
async def test_create_podcast_full_wizard_flow(test_client, auth_headers, test_db):
    """
    Test complete wizard flow:
    1. List content areas
    2. List casters for selected areas
    3. Upload cover image
    4. Create podcast
    5. Verify response has camelCase
    6. Verify database entries
    """

async def test_create_podcast_without_cover_image(test_client, auth_headers):
    """Should create podcast with placeholder cover URL"""

async def test_create_podcast_validates_segment_duration(test_client, auth_headers):
    """Should reject if news + topics duration exceeds total"""

async def test_publish_podcast_toggle(test_client, auth_headers, test_db):
    """
    Should toggle is_public:
    1. Create podcast (is_public=false)
    2. Publish (is_public=true)
    3. Unpublish (is_public=false)
    """

async def test_archive_podcast_sets_public_false(test_client, auth_headers, test_db):
    """Archiving should automatically set is_public=false"""

async def test_list_podcasts_pagination(test_client, auth_headers, test_db):
    """Should paginate correctly with page and pageSize params"""

async def test_list_podcasts_filters_by_status(test_client, auth_headers, test_db):
    """Should filter podcasts by active/archived status"""

async def test_stream_cover_image_caches_correctly(test_client, test_db):
    """Should set Cache-Control headers for cover images"""

async def test_stream_voice_sample_returns_audio(test_client, auth_headers, test_db):
    """Should stream audio/mpeg with correct headers"""

async def test_unauthorized_access_returns_401(test_client):
    """All protected endpoints should return 401 without auth"""

async def test_access_other_user_podcast_returns_403(test_client, auth_headers, test_db):
    """Should not allow access to other users' private podcasts"""
```

### 3.2 Contract Tests

**File**: `tests/contracts/test_podcast_api_contracts.py`

```python
def test_podcast_response_matches_frontend_type():
    """Verify PodcastResponse matches frontend Podcast interface"""

def test_caster_reference_response_matches_frontend():
    """Verify CasterReferenceResponse matches frontend Caster type"""

def test_all_fields_use_camelcase():
    """Verify no snake_case fields leak to API responses"""
```

---

## 4. Implementation Checklist

### Phase 3.1: Cover Image Endpoints
- [ ] Implement POST /podcasts/upload-cover
- [ ] Implement GET /podcasts/{id}/cover with streaming
- [ ] Implement GET /podcasts/placeholder-cover
- [ ] Add proper Cache-Control headers
- [ ] Write integration tests (5+ tests)

### Phase 3.2: Podcast CRUD
- [ ] Implement POST /podcasts (create with wizard data)
- [ ] Implement GET /podcasts (list with pagination)
- [ ] Implement GET /podcasts/{id} (detail)
- [ ] Implement PATCH /podcasts/{id} (partial update)
- [ ] Implement DELETE /podcasts/{id} (soft delete/archive)
- [ ] Implement PATCH /podcasts/{id}/publish (toggle public)
- [ ] Write integration tests (15+ tests)

### Phase 3.3: Content Areas
- [ ] Implement GET /content-areas
- [ ] Write integration tests (3+ tests)

### Phase 3.4: Caster References
- [ ] Implement GET /casters/references with filtering
- [ ] Implement GET /casters/references/{id}/avatar
- [ ] Implement GET /casters/references/{id}/voice-sample
- [ ] Write integration tests (8+ tests)

### Phase 3.5: Helper Functions
- [ ] Implement build_podcast_response()
- [ ] Implement validate_casters_exist()
- [ ] Implement validate_content_areas_exist()
- [ ] Implement get_podcast_or_404()
- [ ] Implement create_podcast_casters()
- [ ] Implement link_content_areas()
- [ ] Write unit tests for helpers (10+ tests)

### Phase 3.6: Error Handling
- [ ] Consistent HTTPException usage
- [ ] Clear error messages for validation
- [ ] Proper status codes (400, 401, 403, 404, 422)
- [ ] Test error scenarios (10+ tests)

### Phase 3.7: Documentation
- [ ] Update OpenAPI/Swagger docs
- [ ] Add request/response examples
- [ ] Document all query parameters
- [ ] Update CLAUDE.md with API patterns
- [ ] Update docs/api-design.md

---

## 5. Performance Considerations

### 5.1 Caching Strategy
- Cover images: 24 hours (`max-age=86400`)
- Placeholder image: 7 days (`max-age=604800`)
- Caster avatars: 24 hours
- Voice samples: 24 hours

### 5.2 Pagination
- Default page size: 20
- Maximum page size: 100
- Use offset/limit for simplicity (optimize later if needed)

### 5.3 Database Queries
- Use eager loading for relationships to avoid N+1
- Create indexes on frequently queried fields
- Consider caching user's podcast list

---

## 6. Security Considerations

### 6.1 Authorization
- All endpoints require authentication (except placeholder)
- Users can only access/modify their own podcasts
- Validation of all foreign key references

### 6.2 Input Validation
- Pydantic schemas validate all inputs
- File uploads: type, size, content validation
- SQL injection prevention (parameterized queries)

### 6.3 Rate Limiting
- Consider rate limiting file uploads
- Prevent abuse of streaming endpoints

---

**Status**: Ready for implementation
**Next Phase**: DD-F004-Backend-Phase4-Scheduling-Integration.md
