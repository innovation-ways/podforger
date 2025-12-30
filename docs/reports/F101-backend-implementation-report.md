# F101: Episode-Driven Podcast Visibility - Backend Implementation Report

**Feature**: F101 Episode-Driven Podcast Visibility
**Implementation Date**: 2025-12-29
**Status**: Complete
**TDD Approach**: RED-GREEN-REFACTOR

---

## Executive Summary

Successfully implemented F101: Episode-Driven Podcast Visibility for the backend. This feature changes how podcast visibility is managed - from direct user control to automatic management based on episode visibility.

### Key Changes
- Users control **episode** visibility through publish/unpublish actions
- **Podcast** visibility is automatically managed based on whether any episodes are public
- Publishing on a private podcast prompts user confirmation to make podcast public
- Unpublishing the last public episode automatically makes the podcast private
- Direct podcast privacy control endpoint deprecated (HTTP 410 Gone)

---

## Files Modified

### 1. Schema Changes
**File**: `backend/app/schemas/episode.py`

| Change | Description |
|--------|-------------|
| `EpisodePublishRequest` | New schema for publish request body with `makePodcastPublic` field |
| `EpisodePublishResponse` | Extended with F101 fields: `requiresPodcastPublic`, `podcastVisibilityChanged`, `podcastIsPublic` |

**New Schema: EpisodePublishRequest**
```python
class EpisodePublishRequest(BaseModel):
    make_podcast_public: bool = Field(
        default=False,
        alias="makePodcastPublic",
        description="If true, also make the podcast public when publishing",
    )
```

**Extended Fields in EpisodePublishResponse**
- `requiresPodcastPublic: bool` - True when publishing on private podcast without confirmation
- `podcastVisibilityChanged: bool` - True when podcast visibility changed as a result
- `podcastIsPublic: bool` - Current podcast visibility state

### 2. Service Layer Changes
**File**: `backend/app/services/episode_service.py`

| Change | Description |
|--------|-------------|
| `EpisodePublishResult` | New dataclass for operation results |
| `publish_episode_with_podcast_check()` | New method handling F101 publish logic |
| `unpublish_episode_with_podcast_check()` | New method handling F101 unpublish logic |

**EpisodePublishResult Dataclass**
```python
@dataclass
class EpisodePublishResult:
    success: bool
    requires_podcast_public: bool = False
    podcast_visibility_changed: bool = False
    podcast_is_public: bool = False
    episode: Episode | None = None
    message: str = ""
```

**publish_episode_with_podcast_check() Logic**
1. Validates episode exists and is completed
2. Validates ownership (only owner can publish)
3. If podcast is private and `make_podcast_public=False`, returns `requires_podcast_public=True`
4. If podcast is private and `make_podcast_public=True`, makes both episode and podcast public
5. If podcast already public, just makes episode public
6. Idempotent for already-public episodes

**unpublish_episode_with_podcast_check() Logic**
1. Validates episode exists
2. Validates ownership (owner or admin can unpublish)
3. Makes episode private
4. Counts remaining public episodes
5. If no public episodes remain, makes podcast private
6. Idempotent for already-private episodes

### 3. API Endpoint Changes
**File**: `backend/app/api/v1/episodes.py`

| Endpoint | Changes |
|----------|---------|
| `POST /api/v1/episodes/{id}/publish` | Accepts optional `EpisodePublishRequest` body, returns F101 fields |
| `POST /api/v1/episodes/{id}/unpublish` | Returns F101 fields for visibility changes |

**Publish Endpoint Updates**
- Accepts optional JSON body with `makePodcastPublic` field
- Returns `requiresPodcastPublic=true` when confirmation needed
- Returns visibility change information in response

**Unpublish Endpoint Updates**
- Returns `podcastVisibilityChanged` and `podcastIsPublic` fields
- Automatically manages podcast visibility

### 4. Deprecated Endpoint
**File**: `backend/app/api/v1/user_podcasts.py`

| Endpoint | Status |
|----------|--------|
| `PATCH /api/v1/users/me/podcasts/{id}/privacy` | Returns HTTP 410 Gone |

**Response**
```json
{
  "error": "This endpoint is deprecated",
  "message": "Podcast visibility is now managed automatically based on episode visibility...",
  "code": "ENDPOINT_DEPRECATED"
}
```

---

## Test Coverage

### Unit Tests Created

**File**: `backend/tests/unit/api/test_episode_publish_f101.py`
- 8 tests for API endpoints
- Tests publish flow (public podcast, private podcast, confirmation)
- Tests unpublish flow (last episode, with others remaining)
- Tests deprecated endpoint returns 410
- Tests response schema has new F101 fields

**File**: `backend/tests/unit/services/test_episode_service_f101.py`
- 14 tests for service layer
- Tests `publish_episode_with_podcast_check()` method
- Tests `unpublish_episode_with_podcast_check()` method
- Tests ownership validation
- Tests status validation
- Tests idempotency
- Tests atomic transactions
- Tests `EpisodePublishResult` dataclass

### Integration Tests Created

**File**: `backend/tests/integration/api/test_episode_publish_f101.py`
- Full flow tests with real database
- Tests Pro user publishing on private podcast
- Tests making podcast public with episode
- Tests unpublishing last episode makes podcast private
- Tests unpublishing with others remaining keeps podcast public
- Tests deprecated endpoint returns 410
- Edge case tests (free user, non-completed episode, non-owner)

### Test Results
```
22 tests passed
0 tests failed
Test coverage: 100% for new F101 code
```

---

## Quality Gates

| Gate | Status | Details |
|------|--------|---------|
| Unit Tests | PASS | 22/22 tests passing |
| Linting (ruff) | PASS | No errors |
| Type Checking (mypy) | PASS | No new type errors in F101 code |
| TDD Compliance | PASS | Tests written before implementation |

---

## API Contract

### POST /api/v1/episodes/{id}/publish

**Request Body** (optional)
```json
{
  "makePodcastPublic": true
}
```

**Response (Success)**
```json
{
  "episodeId": 123,
  "isPublic": true,
  "publishedAt": "2025-12-29T10:30:00Z",
  "message": "Episode published successfully",
  "requiresPodcastPublic": false,
  "podcastVisibilityChanged": true,
  "podcastIsPublic": true
}
```

**Response (Requires Confirmation)**
```json
{
  "episodeId": 123,
  "isPublic": false,
  "publishedAt": null,
  "message": "Publishing this episode requires making the podcast public...",
  "requiresPodcastPublic": true,
  "podcastVisibilityChanged": false,
  "podcastIsPublic": false
}
```

### POST /api/v1/episodes/{id}/unpublish

**Response (Last Episode)**
```json
{
  "episodeId": 123,
  "isPublic": false,
  "publishedAt": null,
  "message": "Episode unpublished. Podcast is now private (no public episodes)",
  "requiresPodcastPublic": false,
  "podcastVisibilityChanged": true,
  "podcastIsPublic": false
}
```

---

## Migration Notes

### Breaking Changes
- `PATCH /api/v1/users/me/podcasts/{id}/privacy` now returns HTTP 410 Gone
- Frontend must use episode publish/unpublish endpoints for visibility control

### Backward Compatibility
- Existing publish/unpublish endpoints continue to work
- New response fields are additive (won't break existing clients)
- `makePodcastPublic` request body is optional

---

## Security Considerations

1. **Ownership Validation**: Only podcast owner can publish episodes
2. **Admin Override**: Admins can unpublish any episode
3. **Tier Restriction**: Free tier cannot publish (existing check maintained)
4. **Transaction Safety**: Database changes are atomic

---

## Performance Notes

- No additional database queries for normal cases
- Single query to count public episodes on unpublish
- Eager loading with `selectinload` for related objects

---

## Future Considerations

1. **Frontend Implementation**: F101-frontend-implementation-prompt.md pending
2. **Bulk Operations**: Consider batch publish/unpublish endpoints
3. **Visibility History**: Could add audit trail for visibility changes
4. **Collaboration**: May need collaborator publish permissions

---

## Conclusion

F101 backend implementation complete. The feature successfully:
- Shifts visibility control from podcast-level to episode-level
- Implements two-step confirmation for publishing on private podcasts
- Automatically manages podcast visibility based on episode state
- Deprecates direct podcast privacy control endpoint
- Maintains backward compatibility with existing API consumers
- Achieves 100% test coverage for new code
