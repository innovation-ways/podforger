# F058-Backend Implementation Prompt

**Feature**: F058 - Enhanced Podcast View (Backend)
**Task**: Implement backend API endpoints and services
**Developer Agent Type**: backend-architect or python-expert
**Estimated Effort**: 2-3 days (with TDD)

---

## Your Mission

You are implementing the **backend API layer** for F058: Enhanced Podcast View. Your code will power a Spotify-inspired podcast management interface.

**READ THESE DOCUMENTS FIRST** (in order):
1. `docs/design/F058-Overview-Enhanced-Podcast-View.md` - Understand the UX and user flows
2. `docs/design/F058-Backend-Enhanced-Podcast-View.md` - YOUR IMPLEMENTATION SPEC
3. `docs/db_datamodel.md` - Database schema reference
4. `docs/api-design.md` - API conventions
5. `CLAUDE.md` - PodForger coding guidelines

---

## Strict Requirements

### 1. TDD is MANDATORY (RED-GREEN-REFACTOR)

**You MUST follow this cycle for every feature**:

🔴 **RED**: Write failing test first
- Write unit test for service method
- Run test: `pytest tests/unit/services/test_podcast_service.py::test_get_enhanced_detail`
- Verify test FAILS (proves it's testing something)
- Commit: `test: add failing test for enhanced podcast detail endpoint`

🟢 **GREEN**: Minimal implementation to pass
- Implement service method to make test pass
- Run test again, verify it PASSES
- Commit: `feat: implement enhanced podcast detail endpoint`

🔵 **REFACTOR**: Clean up code
- Refactor for clarity, performance, maintainability
- Run ALL tests, verify they still pass
- Commit: `refactor: optimize podcast detail query with eager loading`

**NO EXCEPTIONS**: If you write implementation code before tests, STOP and delete it. Start with tests.

### 2. Database Documentation Updates

**CRITICAL**: Even though no schema changes are needed for F058, you MUST:

✅ Verify `docs/db_datamodel.md` accurately documents these tables:
- `podcasts` (especially `cover_image_url`, `publication_schedule` JSONB)
- `casters` (especially `voice_sample`, `caster_ref_id` fallback)
- `casters_ref` (voice sample fallback source)
- `episode_segments` (`audio_file_path` for individual MP3s)
- `podcast_content_areas` (junction table)

✅ If you discover ANY inaccuracies or missing fields, UPDATE `db_datamodel.md`

### 3. API Documentation Updates

**REQUIRED**: Update `docs/api-design.md` with ALL new endpoints:

Add these sections:
- Enhanced podcast detail endpoint (`GET /api/v1/podcasts/{podcast_id}`)
- Podcast update endpoint (`PUT /api/v1/podcasts/{podcast_id}`)
- Cover image upload (`POST /api/v1/podcasts/{podcast_id}/cover`)
- Cover image retrieve (`GET /api/v1/podcasts/{podcast_id}/cover`)
- Voice sample streaming (`GET /api/v1/casters/{caster_id}/voice-sample`)
- Episode segments (`GET /api/v1/episodes/{episode_id}/segments`)
- Segment audio streaming (`GET /api/v1/segments/{segment_id}/audio`)
- Episode metadata update (`PATCH /api/v1/episodes/{episode_id}/metadata`)
- Share link generation (`POST /api/v1/episodes/{episode_id}/share`)
- Soft delete endpoints (podcasts and episodes)

**Format**: Follow existing api-design.md patterns (request/response examples, error codes, validation rules)

---

## Implementation Checklist

Use this as your task list (complete in order):

### Phase 1: Service Layer (TDD)

- [ ] **CoverImageService** (new service)
  - [ ] 🔴 Test: `test_upload_and_crop_validates_file_type`
  - [ ] 🟢 Implement: File type validation (JPEG, PNG, WebP only)
  - [ ] 🔴 Test: `test_upload_and_crop_validates_file_size`
  - [ ] 🟢 Implement: File size validation (max 5MB)
  - [ ] 🔴 Test: `test_upload_and_crop_processes_image`
  - [ ] 🟢 Implement: PIL image processing, crop, resize (1024x1024, 256x256)
  - [ ] 🔴 Test: `test_get_image_returns_file_response`
  - [ ] 🟢 Implement: Image retrieval with size parameter

- [ ] **PodcastService.get_enhanced_detail()**
  - [ ] 🔴 Test: `test_get_enhanced_detail_loads_all_relationships`
  - [ ] 🟢 Implement: Eager load casters, content_areas, episode_stats
  - [ ] 🔴 Test: `test_get_enhanced_detail_raises_404_if_not_found`
  - [ ] 🟢 Implement: 404 handling
  - [ ] 🔴 Test: `test_get_enhanced_detail_raises_403_if_not_owner`
  - [ ] 🟢 Implement: Ownership check

- [ ] **PodcastService.update_podcast()**
  - [ ] 🔴 Test: `test_update_podcast_validates_content_area_max`
  - [ ] 🟢 Implement: Max 5 content areas validation
  - [ ] 🔴 Test: `test_update_podcast_validates_schedule_format`
  - [ ] 🟢 Implement: Schedule validation (frequency-dependent)
  - [ ] 🔴 Test: `test_update_podcast_updates_junction_table`
  - [ ] 🟢 Implement: Transaction-safe junction table update

- [ ] **CasterService.get_voice_sample()**
  - [ ] 🔴 Test: `test_get_voice_sample_uses_caster_voice_when_available`
  - [ ] 🟢 Implement: Primary voice sample streaming
  - [ ] 🔴 Test: `test_get_voice_sample_falls_back_to_caster_ref`
  - [ ] 🟢 Implement: Fallback to casters_ref.voice_sample
  - [ ] 🔴 Test: `test_get_voice_sample_raises_404_if_none_available`
  - [ ] 🟢 Implement: 404 when no voice sample exists

- [ ] **EpisodeService methods**
  - [ ] get_segments_with_audio() (with tests first)
  - [ ] update_metadata() (with tests first)
  - [ ] generate_share_link() (with tests first)
  - [ ] archive_episode() (with tests first)

- [ ] **SegmentService.get_audio_stream()** (new service)
  - [ ] Stream segment MP3 with HTTP range support (with tests first)

### Phase 2: API Endpoints (TDD)

- [ ] `GET /api/v1/podcasts/{podcast_id}` (enhanced)
  - [ ] 🔴 Integration test: Full round-trip with database
  - [ ] 🟢 Implement endpoint with authentication/authorization
  - [ ] Verify response matches design spec exactly

- [ ] `PUT /api/v1/podcasts/{podcast_id}`
  - [ ] Integration tests for validation, success, errors
  - [ ] Implement with transaction safety

- [ ] `POST /api/v1/podcasts/{podcast_id}/cover`
  - [ ] Integration test with actual file upload
  - [ ] Implement multipart form handling

- [ ] `GET /api/v1/podcasts/{podcast_id}/cover`
  - [ ] Test with different size parameters
  - [ ] Implement with cache headers

- [ ] `GET /api/v1/casters/{caster_id}/voice-sample`
  - [ ] Test both fallback branches
  - [ ] Implement with proper MIME type detection

- [ ] `GET /api/v1/episodes/{episode_id}/segments`
- [ ] `GET /api/v1/segments/{segment_id}/audio`
- [ ] `PATCH /api/v1/episodes/{episode_id}/metadata`
- [ ] `POST /api/v1/episodes/{episode_id}/share`
- [ ] `DELETE /api/v1/podcasts/{podcast_id}` (soft delete)
- [ ] `DELETE /api/v1/episodes/{episode_id}` (soft delete)

### Phase 3: Quality Assurance

- [ ] Run full test suite: `pytest --cov=backend --cov-report=term-missing`
- [ ] Verify coverage >= 90% for services, >= 85% overall
- [ ] Run linter: `ruff check backend/`
- [ ] Run type checker: `mypy backend/`
- [ ] Run security scanner: `bandit -r backend/`
- [ ] No CRITICAL or HIGH severity issues

### Phase 4: Documentation

- [ ] Update `docs/api-design.md` with all new endpoints (full specs)
- [ ] Verify `docs/db_datamodel.md` is accurate (no changes needed, but verify)
- [ ] Generate implementation report: `docs/reports/F058-Backend-implementation-report.md`

---

## Critical Implementation Notes

### Voice Sample Fallback Logic

**MUST implement exactly as specified**:

```python
# Fetch caster with eager loading of caster_ref
caster = await session.execute(
    select(Caster)
    .options(joinedload(Caster.caster_ref))
    .where(Caster.caster_id == caster_id)
)
caster = caster.scalar_one_or_none()

if not caster:
    raise NotFoundException("Caster not found")

# Fallback logic: caster.voice_sample → caster_ref.voice_sample → 404
if caster.voice_sample:
    voice_sample_path = caster.voice_sample
elif caster.caster_ref and caster.caster_ref.voice_sample:
    voice_sample_path = caster.caster_ref.voice_sample
else:
    raise NotFoundException("No voice sample available")

return FileResponse(path=voice_sample_path, media_type=get_mime_type(voice_sample_path))
```

### Content Area Max Validation

**Fetch from config, default to 5**:

```python
max_content_areas = await config_service.get_int('max_content_areas', default=5)

if len(update_data.content_area_ids) > max_content_areas:
    raise ValidationException(
        f"Maximum {max_content_areas} content areas allowed. "
        f"Provided: {len(update_data.content_area_ids)}"
    )
```

### Schedule Validation

**Frequency-dependent field requirements**:

```python
if schedule.frequency == 'weekly':
    if schedule.day_of_week is None or not (0 <= schedule.day_of_week <= 6):
        raise ValidationException("day_of_week required for weekly (0-6)")
elif schedule.frequency == 'manual':
    schedule.day_of_week = None
    schedule.time_of_day = None
else:  # daily, monthly
    if not schedule.time_of_day:
        raise ValidationException("time_of_day required")
    if not re.match(r'^([01]\d|2[0-3]):[0-5]\d$', schedule.time_of_day):
        raise ValidationException("time_of_day must be HH:MM format")
```

### Soft Delete (NOT Hard Delete)

**Set is_active = false, preserve data**:

```python
async def archive_podcast(podcast_id: int, user_id: int):
    podcast = await get_podcast_by_id(podcast_id)

    if podcast.user_id != user_id:
        raise ForbiddenException("You don't own this podcast")

    podcast.is_active = False
    podcast.updated_date = datetime.utcnow()
    await session.commit()
```

### Image Upload Security

**Validate file type and size BEFORE processing**:

```python
ALLOWED_TYPES = {'image/jpeg', 'image/png', 'image/webp'}
MAX_SIZE = 5 * 1024 * 1024  # 5MB

if file.content_type not in ALLOWED_TYPES:
    raise ValidationException("Invalid file type")

content = await file.read()
if len(content) > MAX_SIZE:
    raise ValidationException("File exceeds 5MB")
```

### Database Query Optimization

**Use joinedload() to avoid N+1 queries**:

```python
stmt = (
    select(Podcast)
    .options(
        joinedload(Podcast.casters).joinedload(Caster.caster_ref),
        joinedload(Podcast.content_areas),
    )
    .where(Podcast.podcast_id == podcast_id)
)
```

---

## Testing Standards

### Unit Test Example

```python
@pytest.mark.asyncio
async def test_get_enhanced_detail_loads_all_relationships(
    podcast_service,
    db_session,
    user,
    podcast,
    casters,
    content_areas
):
    """Should eager load casters, content areas, and calculate episode stats"""
    # Arrange: Create test data
    podcast = await create_podcast(user_id=user.user_id)
    caster1 = await create_caster(podcast_id=podcast.podcast_id)
    caster2 = await create_caster(podcast_id=podcast.podcast_id)
    await link_content_areas(podcast.podcast_id, [1, 3, 5])

    # Act
    result = await podcast_service.get_enhanced_detail(
        podcast_id=podcast.podcast_id,
        user_id=user.user_id
    )

    # Assert
    assert result.podcast_id == podcast.podcast_id
    assert len(result.casters) == 2
    assert caster1.caster_id in [c.caster_id for c in result.casters]
    assert len(result.content_areas) == 3
    assert result.episode_stats is not None
    # Verify no N+1 queries (check query count)
```

### Integration Test Example

```python
@pytest.mark.asyncio
async def test_update_podcast_endpoint_validates_content_area_max(
    client,
    auth_headers,
    podcast
):
    """Should reject update with > 5 content areas"""
    # Arrange
    update_data = {
        "title": "Updated Title",
        "content_area_ids": [1, 2, 3, 4, 5, 6]  # 6 areas (too many)
    }

    # Act
    response = await client.put(
        f"/api/v1/podcasts/{podcast.podcast_id}",
        json=update_data,
        headers=auth_headers
    )

    # Assert
    assert response.status_code == 400
    assert "Maximum 5 content areas allowed" in response.json()["detail"]
```

### Coverage Requirements

Run this command and ensure >= 85%:

```bash
pytest --cov=backend/app/services --cov=backend/app/api --cov-report=term-missing
```

Expected output:

```
Name                                Stmts   Miss  Cover   Missing
-----------------------------------------------------------------
backend/app/services/podcast.py       145      8    94%   112, 245-248
backend/app/services/caster.py         87      5    94%   34, 89-91
backend/app/api/v1/podcasts.py        234     15    93%   89, 145-152, 234
-----------------------------------------------------------------
TOTAL                                 812     45    94%
```

---

## Common Pitfalls to Avoid

❌ **DON'T**:
- Write implementation before tests (TDD violation)
- Skip updating docs/api-design.md (required)
- Use string concatenation for SQL (SQL injection risk)
- Hard delete data (use soft delete with is_active=false)
- Forget ownership checks (security risk)
- Ignore file upload validation (security risk)
- Return 500 errors for expected failures (use 400/403/404)
- Leave TODO comments (complete all implementations)

✅ **DO**:
- Write test first, implementation second (RED-GREEN-REFACTOR)
- Update docs/api-design.md with all new endpoints
- Use SQLAlchemy parameterized queries
- Soft delete with is_active=false
- Check user_id == resource.user_id for ownership
- Validate file type, size, dimensions before processing
- Return appropriate HTTP status codes
- Complete all implementations (no TODOs, no stubs)

---

## Success Criteria

**Your implementation is complete when**:

✅ All service methods implemented with TDD (90%+ coverage)
✅ All API endpoints implemented and tested (85%+ coverage)
✅ Voice sample fallback logic works (both branches tested)
✅ Content area max limit enforced (tested with 6 areas)
✅ Schedule validation covers all frequencies (tested)
✅ Image upload validates type, size, dimensions (tested)
✅ Soft delete preserves data (verified in tests)
✅ docs/api-design.md updated with all endpoints
✅ docs/db_datamodel.md verified accurate
✅ All tests passing: `pytest` shows 100% pass rate
✅ Linter passing: `ruff check backend/` clean
✅ Type checker passing: `mypy backend/` clean
✅ Security scanner passing: `bandit -r backend/` clean
✅ Implementation report generated

---

## Final Steps

1. Run full test suite one last time
2. Generate implementation report (see template in docs/reports/template/)
3. Commit all changes
4. Signal completion: "F058-Backend implementation complete, ready for code review"

---

**Good luck! Remember: TDD is not optional. Test first, always.**
