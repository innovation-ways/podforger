# Implementation Prompt: F030-Part1 - Backend Download API

**Feature**: Backend Download API - Episode Offline Download
**Design Document**: `docs/design/F030-Part1-Backend-Download-API.md`
**Assigned To**: AI Developer Agent
**Estimated Effort**: 1-2 days
**Target Coverage**: 85%+

---

## Instructions for AI Developer Agent

You are implementing the backend API for episode audio file downloads. Read the design document completely before starting implementation.

### Critical Requirements

1. **TDD MANDATORY**: Write tests BEFORE implementation (RED-GREEN-REFACTOR)
2. **Complete Implementation**: No TODOs, no placeholders, no stub functions
3. **Security First**: Authorization checks, path traversal prevention, rate limiting
4. **85%+ Test Coverage**: Unit tests, integration tests, security tests
5. **Follow PodForger Guidelines**: See `CLAUDE.md`, `docs/AI_DEVELOPMENT_GUIDELINE.md`

---

## Implementation Checklist

### Phase 1: Database Migration (Optional)

- [ ] Create Alembic migration: `backend/alembic/versions/2025_11_09_add_download_count_to_episodes.py`
- [ ] Add `download_count` column to `episodes` table (default 0)
- [ ] Test migration: `alembic upgrade head`
- [ ] Test rollback: `alembic downgrade -1`
- [ ] Update `docs/db_datamodel.md` with new column

### Phase 2: Services Implementation

- [ ] Create `backend/app/services/episode_authorization_service.py`
  - [ ] `can_download_episode(episode_id, user)` method
  - [ ] Check public vs private podcast
  - [ ] Check podcast ownership for private podcasts
- [ ] Create `backend/app/services/audio_file_service.py`
  - [ ] `get_audio_file_path(episode_id, db)` method
  - [ ] `serve_audio_file(file_path, filename, inline)` method
  - [ ] `increment_download_count(episode_id, db)` method
  - [ ] Validate file path (path traversal prevention)
- [ ] Update `backend/app/core/rate_limiting.py`
  - [ ] Add `download_rate_limiter` dependency
  - [ ] Free tier: 50 downloads/day
  - [ ] Pro tier: 200 downloads/day
  - [ ] Admin: unlimited

### Phase 3: API Endpoint Implementation

- [ ] Update `backend/app/api/v1/episodes.py`
  - [ ] Add `GET /episodes/{episode_id}/download` endpoint
  - [ ] Add optional `inline` query parameter
  - [ ] Implement authorization checks
  - [ ] Implement rate limiting
  - [ ] Serve file with proper headers (Content-Type, Content-Disposition, Cache-Control)
  - [ ] Increment download count
  - [ ] Add audit logging
  - [ ] Handle errors (401, 403, 404, 429, 500)

### Phase 4: Unit Tests (RED-GREEN-REFACTOR)

Write tests in this order (test FIRST, then implement):

#### File: `backend/tests/unit/api/test_episode_download.py`

1. **Authorization Tests** (write these tests FIRST):
   - [ ] `test_download_public_podcast_episode_without_auth_succeeds`
   - [ ] `test_download_private_podcast_episode_without_auth_returns_401`
   - [ ] `test_download_private_podcast_episode_as_owner_succeeds`
   - [ ] `test_download_private_podcast_episode_as_non_owner_returns_403`

2. **File Existence Tests**:
   - [ ] `test_download_episode_without_audio_file_path_returns_404`
   - [ ] `test_download_episode_with_missing_file_returns_404`
   - [ ] `test_download_pending_episode_returns_400`

3. **Response Headers Tests**:
   - [ ] `test_download_response_has_content_type_audio_mpeg`
   - [ ] `test_download_response_has_content_disposition_attachment`
   - [ ] `test_download_inline_parameter_sets_disposition_inline`
   - [ ] `test_download_response_has_cache_control_headers`

4. **Download Count Tests**:
   - [ ] `test_download_increments_download_count`
   - [ ] `test_download_count_not_incremented_on_failure`

5. **Rate Limiting Tests**:
   - [ ] `test_download_rate_limit_enforced_for_free_tier`
   - [ ] `test_download_exceeding_rate_limit_returns_429`

#### File: `backend/tests/unit/services/test_episode_authorization_service.py`

- [ ] `test_can_download_public_podcast_returns_true`
- [ ] `test_can_download_private_podcast_as_owner_returns_true`
- [ ] `test_can_download_private_podcast_as_non_owner_returns_false`
- [ ] `test_can_download_nonexistent_episode_returns_false`

#### File: `backend/tests/unit/services/test_audio_file_service.py`

- [ ] `test_get_audio_file_path_returns_correct_path`
- [ ] `test_get_audio_file_path_returns_none_for_missing_episode`
- [ ] `test_serve_audio_file_returns_file_response`
- [ ] `test_serve_audio_file_with_inline_sets_inline_disposition`
- [ ] `test_increment_download_count_increments_by_one`
- [ ] `test_validate_file_path_rejects_traversal_attempt`

### Phase 5: Integration Tests

#### File: `backend/tests/integration/test_episode_download_flow.py`

- [ ] `test_complete_episode_download_flow_authenticated_user`
- [ ] `test_complete_episode_download_flow_public_podcast`
- [ ] `test_download_after_episode_generation_completes`
- [ ] `test_download_serves_actual_mp3_file`
- [ ] `test_download_file_content_matches_original`

### Phase 6: Security Tests

#### File: `backend/tests/security/test_download_security.py`

- [ ] `test_download_rejects_path_traversal_attempt`
- [ ] `test_download_only_serves_files_in_output_directory`
- [ ] `test_cannot_access_other_users_private_episodes`
- [ ] `test_rate_limit_enforced_per_user_not_per_ip`

### Phase 7: Documentation Updates

- [ ] Update `docs/api-design.md` with download endpoint specification
- [ ] Update `docs/db_datamodel.md` with `download_count` column (if migration applied)
- [ ] Update `docs/architecture.md` with file serving architecture

### Phase 8: Final Validation

- [ ] Run all tests: `pytest backend/tests/ --cov=backend --cov-report=term-missing`
- [ ] Verify coverage ≥ 85%
- [ ] Run linting: `ruff check backend/`
- [ ] Run type checking: `mypy backend/`
- [ ] Test endpoint manually with curl/httpie
- [ ] Check structured logs for download events

---

## Pain Points to Avoid

From `docs/AI_DEVELOPMENT_GUIDELINE.md`:

### ❌ Pitfall 1: Tests Written After Implementation

**WRONG**:
```python
# Writing implementation first
async def download_episode(episode_id: int):
    # ... implementation ...
    return FileResponse(...)

# Then writing tests
def test_download_episode():
    # ... tests ...
```

**CORRECT**:
```python
# 🔴 RED: Write test first
def test_download_public_episode_returns_200():
    response = client.get(f"/api/v1/episodes/1/download")
    assert response.status_code == 200
    assert response.headers["Content-Type"] == "audio/mpeg"
    # Test fails - endpoint doesn't exist yet

# 🟢 GREEN: Minimal implementation
async def download_episode(episode_id: int):
    return FileResponse("/output/episode_1.mp3", media_type="audio/mpeg")
    # Test passes

# 🔵 REFACTOR: Full implementation
async def download_episode(episode_id: int, db, user):
    # Authorization checks
    # File validation
    # Download count increment
    return FileResponse(...)
```

### ❌ Pitfall 2: Partial Implementation

**WRONG**:
```python
async def download_episode(episode_id: int):
    # TODO: Add authorization checks
    # TODO: Implement rate limiting
    return FileResponse(file_path)
```

**CORRECT**:
```python
async def download_episode(episode_id: int, user, rate_limiter):
    # ✅ Complete authorization implementation
    if not await auth_service.can_download(episode_id, user):
        raise HTTPException(403)

    # ✅ Complete rate limiting
    await rate_limiter.check_limit(user)

    # ✅ Complete file serving
    return FileResponse(file_path, headers={...})
```

### ❌ Pitfall 3: Path Traversal Vulnerability

**WRONG**:
```python
# ❌ VULNERABLE - Never construct paths from user input
file_path = f"/output/{episode_id}.mp3"
```

**CORRECT**:
```python
# ✅ SECURE - Always query database for file path
episode = await db.get(Episode, episode_id)
if not episode or not episode.audio_file_path:
    raise HTTPException(404)

file_path = episode.audio_file_path

# Validate path is within allowed directory
if not file_path.startswith("/output/"):
    raise HTTPException(500, "Invalid file path")
```

---

## Code Style Guidelines

### FastAPI Endpoint Style

```python
@router.get(
    "/episodes/{episode_id}/download",
    summary="Download episode audio file",
    description="Serve episode audio file for offline downloading",
    response_class=FileResponse,
    responses={
        200: {"description": "Audio file download started"},
        401: {"description": "Authentication required"},
        403: {"description": "Permission denied"},
        404: {"description": "Episode or audio file not found"},
        429: {"description": "Rate limit exceeded"},
    },
    tags=["episodes"],
)
async def download_episode(
    episode_id: int = Path(..., description="Episode ID"),
    inline: bool = Query(False, description="Serve inline for playback"),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
    rate_limiter: RateLimiter = Depends(download_rate_limiter),
) -> FileResponse:
    """Download episode audio file."""
    # Implementation
```

### Service Class Style

```python
class EpisodeAuthorizationService:
    """Service for episode download authorization."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def can_download_episode(
        self,
        episode_id: int,
        user: Optional[User],
    ) -> bool:
        """
        Check if user can download episode.

        Args:
            episode_id: Episode ID
            user: Authenticated user (None if unauthenticated)

        Returns:
            True if user can download, False otherwise
        """
        # Implementation
```

### Structured Logging Style

```python
import structlog

log = structlog.get_logger()

log.info(
    "episode_download_success",
    episode_id=episode_id,
    user_id=user.user_id if user else None,
    podcast_id=podcast.podcast_id,
    file_size_bytes=file_size,
    download_count=episode.download_count,
    ip_address=request.client.host,
)
```

---

## Testing Best Practices

### AAA Pattern (Arrange-Act-Assert)

```python
async def test_download_private_podcast_episode_as_owner_succeeds():
    # Arrange
    user = await create_test_user(db)
    podcast = await create_test_podcast(db, user_id=user.user_id, is_public=False)
    episode = await create_test_episode(db, podcast_id=podcast.podcast_id, status="completed")

    # Act
    response = client.get(
        f"/api/v1/episodes/{episode.episode_id}/download",
        headers={"Authorization": f"Bearer {user.access_token}"}
    )

    # Assert
    assert response.status_code == 200
    assert response.headers["Content-Type"] == "audio/mpeg"
    assert "attachment" in response.headers["Content-Disposition"]
```

### Mock External Dependencies

```python
@pytest.mark.asyncio
async def test_download_increments_download_count(mock_file_exists):
    # Mock file system check
    mock_file_exists.return_value = True

    # Test download count increment
    initial_count = episode.download_count
    response = await download_episode(episode_id, db, user)

    episode_after = await db.get(Episode, episode_id)
    assert episode_after.download_count == initial_count + 1
```

---

## Success Criteria for Completion

Before marking this task complete, verify:

✅ All tests pass (100% pass rate)
✅ Test coverage ≥ 85%
✅ No linting errors (`ruff check`)
✅ No type errors (`mypy`)
✅ Endpoint works manually (test with curl)
✅ Authorization enforced (tested)
✅ Rate limiting enforced (tested)
✅ Documentation updated (`docs/api-design.md`, `docs/db_datamodel.md`)
✅ Structured logs present for download events
✅ No TODOs in code
✅ No placeholder functions
✅ Security checklist complete

---

## Implementation Report Template

After completing implementation, generate report in `docs/reports/F030-Part1-implementation-report.md`:

```markdown
# Implementation Report: F030-Part1 - Backend Download API

**Implemented By**: AI Developer Agent
**Date**: YYYY-MM-DD
**Status**: Complete

## Summary

[Brief summary of implementation]

## Files Created

- `backend/alembic/versions/2025_11_09_add_download_count_to_episodes.py`
- `backend/app/services/episode_authorization_service.py`
- `backend/app/services/audio_file_service.py`
- `backend/tests/unit/api/test_episode_download.py` (20 tests)
- `backend/tests/unit/services/test_episode_authorization_service.py` (5 tests)
- `backend/tests/unit/services/test_audio_file_service.py` (8 tests)
- `backend/tests/integration/test_episode_download_flow.py` (5 tests)
- `backend/tests/security/test_download_security.py` (4 tests)

## Files Modified

- `backend/app/api/v1/episodes.py` (added download endpoint)
- `backend/app/core/rate_limiting.py` (added download_rate_limiter)
- `docs/api-design.md` (added download endpoint documentation)
- `docs/db_datamodel.md` (added download_count column)

## Test Coverage

- Total tests: 42
- Coverage: XX%
- All tests passing: ✅

## Decisions Made

[Document any implementation decisions made]

## Blockers Encountered

[None / List any blockers]

## Ready for Code Review

✅ Yes
```

---

**Good luck! Remember: TDD, Complete Implementation, Security First.**
