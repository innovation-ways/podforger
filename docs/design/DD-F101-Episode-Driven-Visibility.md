# DD-F101: Episode-Driven Podcast Visibility

**Feature ID**: F101
**Version**: 1.0
**Created**: 2025-12-29
**Status**: Draft
**Workflow**: A (Full Pipeline - API contract changes + multi-component)

---

## 1. Overview

### 1.1 Problem Statement

Currently, podcast and episode visibility (public/private) are managed independently by users. This creates a confusing UX where:
- Users must manually keep podcast and episode visibility in sync
- A public episode on a private podcast is not visible in the public library
- A public podcast with no public episodes appears empty in the library

### 1.2 Solution

Implement **episode-driven visibility** where:
- Users control **only episode** visibility (publish/unpublish)
- Podcast visibility is **automatically managed** based on its episodes:
  - Publishing an episode on a private podcast → prompts user to make podcast public
  - Unpublishing the last public episode → automatically makes podcast private

### 1.3 Goals

1. Simplify UX by removing manual podcast visibility management
2. Ensure data consistency (no public podcasts without public episodes)
3. Provide clear feedback via toast notifications
4. Maintain backward compatibility with existing published content

### 1.4 Non-Goals

- Data migration for existing podcasts (owner will manage manually)
- Admin override capability
- Changes to public library filtering logic
- Changes to subscription flows

---

## 2. User Stories

### US-1: Publish Episode on Private Podcast
**As a** podcast owner with Pro tier
**I want to** publish an episode when my podcast is private
**So that** I can make my content publicly available

**Acceptance Criteria**:
- When I click "Publish Episode" and podcast is private
- I see a toast notification: "Make podcast public to publish this episode?"
- With buttons: "Make Public" | "Cancel"
- If I click "Make Public": both podcast and episode become public
- If I click "Cancel": nothing changes, episode stays private

### US-2: Unpublish Last Public Episode
**As a** podcast owner
**I want to** unpublish my last public episode
**So that** I can take my podcast fully private

**Acceptance Criteria**:
- When I click "Unpublish Episode" on the last public episode
- Episode becomes private
- Podcast automatically becomes private
- I see a toast notification: "Podcast is now private (no public episodes remaining)"

### US-3: Unpublish Episode with Others Remaining
**As a** podcast owner
**I want to** unpublish one episode while others remain public
**So that** my podcast stays in the public library

**Acceptance Criteria**:
- When I unpublish an episode and other public episodes exist
- Only that episode becomes private
- Podcast remains public
- Standard success toast shown (no special message)

---

## 3. Technical Design

### 3.1 Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                         FRONTEND                                 │
│  ┌─────────────────┐    ┌──────────────────────────────────┐   │
│  │  PublishButton  │───▶│  Toast Notification Component    │   │
│  │   Component     │    │  - "Make podcast public?" prompt │   │
│  └────────┬────────┘    │  - Action buttons                │   │
│           │             └──────────────────────────────────┘   │
│           ▼                                                     │
│  ┌─────────────────┐                                           │
│  │  episodes.ts    │  API Client                               │
│  │  - publishEpisode(id, makePodcastPublic?)                   │
│  │  - unpublishEpisode(id)                                     │
│  └────────┬────────┘                                           │
└───────────┼─────────────────────────────────────────────────────┘
            │ HTTP
            ▼
┌───────────────────────────────────────────────────────────────────┐
│                          BACKEND                                   │
│  ┌─────────────────────────────────────────────────────────────┐  │
│  │  POST /episodes/{id}/publish                                 │  │
│  │  - Check podcast.is_public                                   │  │
│  │  - If private & no makePodcastPublic → return needs_confirm  │  │
│  │  - If makePodcastPublic=true → set podcast.is_public=true    │  │
│  │  - Set episode.is_public=true, published_at=now()            │  │
│  └─────────────────────────────────────────────────────────────┘  │
│                                                                    │
│  ┌─────────────────────────────────────────────────────────────┐  │
│  │  POST /episodes/{id}/unpublish                               │  │
│  │  - Set episode.is_public=false, published_at=null            │  │
│  │  - Count remaining public episodes                           │  │
│  │  - If count=0 → set podcast.is_public=false                  │  │
│  │  - Return podcast_visibility_changed flag                    │  │
│  └─────────────────────────────────────────────────────────────┘  │
└───────────────────────────────────────────────────────────────────┘
```

### 3.2 API Changes

#### 3.2.1 POST /episodes/{episode_id}/publish

**Current Request**: No body required

**New Request Body** (optional):
```json
{
  "makePodcastPublic": boolean  // Optional, default: false
}
```

**Current Response**:
```json
{
  "episode_id": 123,
  "is_public": true,
  "published_at": "2025-12-29T10:00:00Z",
  "message": "Episode published successfully"
}
```

**New Response** (extended):
```json
{
  "episode_id": 123,
  "is_public": true,
  "published_at": "2025-12-29T10:00:00Z",
  "message": "Episode published successfully",
  "requires_podcast_public": false,
  "podcast_visibility_changed": true,
  "podcast_is_public": true
}
```

**New Response Fields**:
| Field | Type | Description |
|-------|------|-------------|
| `requires_podcast_public` | bool | True if podcast is private and `makePodcastPublic` was not provided |
| `podcast_visibility_changed` | bool | True if podcast visibility was changed by this operation |
| `podcast_is_public` | bool | Current podcast visibility after operation |

**New Behavior**:
1. If podcast is already public → publish episode normally
2. If podcast is private AND `makePodcastPublic=true` → set both to public
3. If podcast is private AND `makePodcastPublic` not provided → return `requires_podcast_public=true` with HTTP 200 (not error)

#### 3.2.2 POST /episodes/{episode_id}/unpublish

**Request**: No changes

**New Response** (extended):
```json
{
  "episode_id": 123,
  "is_public": false,
  "published_at": null,
  "message": "Episode unpublished successfully",
  "podcast_visibility_changed": true,
  "podcast_is_public": false
}
```

**New Response Fields**:
| Field | Type | Description |
|-------|------|-------------|
| `podcast_visibility_changed` | bool | True if podcast became private (was last public episode) |
| `podcast_is_public` | bool | Current podcast visibility after operation |

**New Behavior**:
1. Unpublish episode as before
2. Count remaining public episodes for this podcast
3. If count = 0 → set `podcast.is_public = false`
4. Return `podcast_visibility_changed=true` if podcast visibility changed

#### 3.2.3 PATCH /users/me/podcasts/{podcast_id}/privacy

**Action**: Deprecate (keep endpoint but return 410 Gone with migration message)

**Response**:
```json
{
  "error": "This endpoint is deprecated",
  "message": "Podcast visibility is now managed automatically based on episode visibility. Use POST /episodes/{id}/publish or /unpublish instead.",
  "code": "ENDPOINT_DEPRECATED"
}
```

### 3.3 Schema Changes

#### 3.3.1 Backend Schemas

**File**: `backend/app/schemas/episode.py`

```python
# New request schema for publish endpoint
class EpisodePublishRequest(BaseModel):
    """Request body for publishing an episode."""
    make_podcast_public: bool = Field(
        default=False,
        alias="makePodcastPublic",
        description="If true, also make the podcast public when publishing"
    )

    model_config = ConfigDict(populate_by_name=True)


# Extended response schema
class EpisodePublishResponse(BaseModel):
    """Response for publish/unpublish operations."""
    episode_id: int = Field(..., serialization_alias="episodeId")
    is_public: bool = Field(..., serialization_alias="isPublic")
    published_at: datetime | None = Field(None, serialization_alias="publishedAt")
    message: str

    # New fields for F101
    requires_podcast_public: bool = Field(
        default=False,
        serialization_alias="requiresPodcastPublic",
        description="True if podcast is private and confirmation needed"
    )
    podcast_visibility_changed: bool = Field(
        default=False,
        serialization_alias="podcastVisibilityChanged",
        description="True if podcast visibility was changed by this operation"
    )
    podcast_is_public: bool = Field(
        default=False,
        serialization_alias="podcastIsPublic",
        description="Current podcast public status"
    )

    model_config = ConfigDict(populate_by_name=True)
```

#### 3.3.2 Frontend Types

**File**: `frontend/src/types/api/episodes.generated.ts`

```typescript
// New request type for publish
export interface EpisodePublishRequest {
  makePodcastPublic?: boolean;
}

// Extended response type
export interface EpisodePublishResponse {
  episodeId: number;
  isPublic: boolean;
  publishedAt: string | null;
  message: string;

  // New fields for F101
  requiresPodcastPublic: boolean;
  podcastVisibilityChanged: boolean;
  podcastIsPublic: boolean;
}
```

### 3.4 Service Layer Changes

#### 3.4.1 Episode Service Updates

**File**: `backend/app/services/episode_service.py`

**New Method**: `publish_episode_with_podcast_check()`

```python
async def publish_episode_with_podcast_check(
    self,
    db: AsyncSession,
    episode_id: int,
    user_id: str,
    make_podcast_public: bool = False
) -> EpisodePublishResult:
    """
    Publish an episode with automatic podcast visibility management.

    Returns:
        EpisodePublishResult with:
        - success: bool
        - requires_podcast_public: bool (if podcast is private and not confirmed)
        - podcast_visibility_changed: bool
        - episode: Episode object (if successful)
    """
    # 1. Fetch episode with podcast
    episode = await self._get_episode_with_podcast(db, episode_id)

    # 2. Validate ownership and tier
    await self._validate_publish_permissions(episode, user_id)

    # 3. Check podcast visibility
    if not episode.podcast.is_public:
        if not make_podcast_public:
            return EpisodePublishResult(
                success=False,
                requires_podcast_public=True,
                podcast_is_public=False
            )
        # Make podcast public
        episode.podcast.is_public = True
        podcast_changed = True
    else:
        podcast_changed = False

    # 4. Publish episode
    episode.is_public = True
    episode.published_at = datetime.now(UTC)

    await db.commit()

    return EpisodePublishResult(
        success=True,
        requires_podcast_public=False,
        podcast_visibility_changed=podcast_changed,
        podcast_is_public=episode.podcast.is_public,
        episode=episode
    )
```

**New Method**: `unpublish_episode_with_podcast_check()`

```python
async def unpublish_episode_with_podcast_check(
    self,
    db: AsyncSession,
    episode_id: int,
    user_id: str
) -> EpisodeUnpublishResult:
    """
    Unpublish an episode with automatic podcast visibility management.

    If this is the last public episode, podcast becomes private.
    """
    # 1. Fetch episode with podcast
    episode = await self._get_episode_with_podcast(db, episode_id)

    # 2. Validate ownership
    await self._validate_unpublish_permissions(episode, user_id)

    # 3. Unpublish episode
    episode.is_public = False
    episode.published_at = None

    # 4. Check remaining public episodes
    remaining_public = await db.scalar(
        select(func.count(Episode.episode_id))
        .where(
            Episode.podcast_id == episode.podcast_id,
            Episode.is_public == True,
            Episode.episode_id != episode_id  # Exclude current
        )
    )

    # 5. If no remaining public episodes, make podcast private
    podcast_changed = False
    if remaining_public == 0 and episode.podcast.is_public:
        episode.podcast.is_public = False
        podcast_changed = True

    await db.commit()

    return EpisodeUnpublishResult(
        success=True,
        podcast_visibility_changed=podcast_changed,
        podcast_is_public=episode.podcast.is_public,
        episode=episode
    )
```

### 3.5 Frontend Component Changes

#### 3.5.1 PublishButton Component

**File**: `frontend/components/episodes/PublishButton.tsx`

**Changes Required**:

1. **Update API call** to handle new response fields
2. **Add toast with action buttons** when `requiresPodcastPublic=true`
3. **Show info toast** when `podcastVisibilityChanged=true`
4. **Retry mechanism** with `makePodcastPublic=true`

**Updated Flow**:

```typescript
const handlePublish = async () => {
  try {
    const response = await publishEpisode(episodeId);

    if (response.requiresPodcastPublic) {
      // Show toast with action buttons
      toast({
        title: "Podcast is Private",
        description: "Make podcast public to publish this episode?",
        action: (
          <ToastAction
            altText="Make Public"
            onClick={() => handleConfirmMakePodcastPublic()}
          >
            Make Public
          </ToastAction>
        ),
        // Cancel is implicit (dismiss toast)
      });
      return;
    }

    // Success
    if (response.podcastVisibilityChanged) {
      toast({
        title: "Episode Published",
        description: "Podcast is now public with this episode.",
      });
    } else {
      toast({
        title: "Episode Published",
        description: response.message,
      });
    }

    onPublishSuccess?.();
    queryClient.invalidateQueries({ queryKey: ['episodes'] });
    queryClient.invalidateQueries({ queryKey: ['podcasts'] });

  } catch (error) {
    // Handle error
  }
};

const handleConfirmMakePodcastPublic = async () => {
  try {
    const response = await publishEpisode(episodeId, { makePodcastPublic: true });

    toast({
      title: "Episode Published",
      description: "Both podcast and episode are now public.",
    });

    onPublishSuccess?.();
    queryClient.invalidateQueries({ queryKey: ['episodes'] });
    queryClient.invalidateQueries({ queryKey: ['podcasts'] });

  } catch (error) {
    // Handle error
  }
};
```

**Unpublish Flow**:

```typescript
const handleUnpublish = async () => {
  try {
    const response = await unpublishEpisode(episodeId);

    if (response.podcastVisibilityChanged) {
      toast({
        title: "Episode Unpublished",
        description: "Podcast is now private (no public episodes remaining).",
      });
    } else {
      toast({
        title: "Episode Unpublished",
        description: response.message,
      });
    }

    onUnpublishSuccess?.();
    queryClient.invalidateQueries({ queryKey: ['episodes'] });
    queryClient.invalidateQueries({ queryKey: ['podcasts'] });

  } catch (error) {
    // Handle error
  }
};
```

#### 3.5.2 API Client Updates

**File**: `frontend/lib/api/episodes.ts`

```typescript
export interface PublishEpisodeOptions {
  makePodcastPublic?: boolean;
}

export async function publishEpisode(
  episodeId: number,
  options?: PublishEpisodeOptions
): Promise<EpisodePublishResponse> {
  const response = await apiClient.post<EpisodePublishResponse>(
    `/episodes/${episodeId}/publish`,
    options ? { makePodcastPublic: options.makePodcastPublic } : undefined
  );
  return response.data;
}

export async function unpublishEpisode(
  episodeId: number
): Promise<EpisodePublishResponse> {
  const response = await apiClient.post<EpisodePublishResponse>(
    `/episodes/${episodeId}/unpublish`
  );
  return response.data;
}
```

---

## 4. Database Changes

### 4.1 Schema Changes

**None required** - Using existing `is_public` fields on both `podcasts` and `episodes` tables.

### 4.2 Migration

**None required** - No schema changes.

### 4.3 Seed Data

**None required** - No new reference data.

---

## 5. API Documentation Updates

### 5.1 docs/api-design.md Updates

Add the following to the Episodes section:

```markdown
### Episode Publishing (F101 - Episode-Driven Visibility)

#### POST /episodes/{episode_id}/publish

Publishes an episode to make it publicly visible. If the podcast is private,
requires confirmation to also make the podcast public.

**Request Body** (optional):
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| makePodcastPublic | boolean | No | If true, also makes podcast public |

**Response**:
| Field | Type | Description |
|-------|------|-------------|
| episodeId | number | Episode ID |
| isPublic | boolean | Episode visibility status |
| publishedAt | string | ISO timestamp of publication |
| message | string | Status message |
| requiresPodcastPublic | boolean | True if podcast is private and needs confirmation |
| podcastVisibilityChanged | boolean | True if podcast visibility changed |
| podcastIsPublic | boolean | Current podcast visibility |

**Behavior**:
1. If podcast is public → publish episode normally
2. If podcast is private AND makePodcastPublic=true → both become public
3. If podcast is private AND makePodcastPublic not set → returns requiresPodcastPublic=true

#### POST /episodes/{episode_id}/unpublish

Unpublishes an episode. If this is the last public episode, the podcast
automatically becomes private.

**Response**: Same as publish endpoint

**Behavior**:
1. Episode becomes private
2. If no remaining public episodes → podcast becomes private
3. podcastVisibilityChanged=true indicates podcast changed
```

---

## 6. Security Considerations

### 6.1 Authorization

- Only podcast owner can publish/unpublish episodes (existing check)
- Only Pro tier users can publish (existing tier check)
- Admin users can unpublish any episode (existing check)

### 6.2 Data Integrity

- Atomic transactions ensure podcast and episode visibility change together
- No orphaned state (public episode on private podcast after F101)

### 6.3 Rate Limiting

- Existing episode publishing rate limiter applies
- No additional rate limiting needed

---

## 7. Testing Requirements

### 7.1 Unit Tests

**File**: `backend/tests/unit/api/test_episode_publish_f101.py`

```python
class TestEpisodePublishF101:
    """Unit tests for F101 episode-driven visibility."""

    async def test_publish_episode_podcast_already_public(self):
        """Publishing on public podcast succeeds without prompt."""

    async def test_publish_episode_podcast_private_no_confirm(self):
        """Publishing on private podcast returns requires_podcast_public."""

    async def test_publish_episode_podcast_private_with_confirm(self):
        """Publishing with makePodcastPublic=true makes both public."""

    async def test_unpublish_last_episode_makes_podcast_private(self):
        """Unpublishing last public episode makes podcast private."""

    async def test_unpublish_episode_others_remain_public(self):
        """Unpublishing with other public episodes keeps podcast public."""

    async def test_podcast_privacy_endpoint_deprecated(self):
        """PATCH /users/me/podcasts/{id}/privacy returns 410 Gone."""
```

**File**: `backend/tests/unit/services/test_episode_service_f101.py`

```python
class TestEpisodeServiceF101:
    """Unit tests for episode service F101 methods."""

    async def test_publish_episode_with_podcast_check_public_podcast(self):
        """Service publishes episode when podcast is public."""

    async def test_publish_episode_with_podcast_check_private_no_flag(self):
        """Service returns requires_podcast_public when private."""

    async def test_publish_episode_with_podcast_check_private_with_flag(self):
        """Service makes both public when flag is true."""

    async def test_unpublish_episode_with_podcast_check_last_episode(self):
        """Service makes podcast private on last episode unpublish."""

    async def test_unpublish_episode_with_podcast_check_others_remain(self):
        """Service keeps podcast public when other episodes remain."""
```

### 7.2 Integration Tests

**File**: `backend/tests/integration/api/test_episode_publish_f101.py`

```python
class TestEpisodePublishF101Integration:
    """Integration tests for F101 with real database."""

    async def test_full_publish_flow_private_podcast(self):
        """Full flow: publish on private → confirm → both public."""

    async def test_full_unpublish_flow_last_episode(self):
        """Full flow: unpublish last → podcast becomes private."""

    async def test_concurrent_publish_unpublish(self):
        """Concurrent operations don't cause race conditions."""

    async def test_publish_respects_tier_restrictions(self):
        """Non-Pro users cannot publish even with makePodcastPublic."""
```

### 7.3 Frontend Unit Tests

**File**: `frontend/tests/unit/components/episodes/PublishButton.test.tsx`

```typescript
describe('PublishButton F101', () => {
  it('shows toast with action when requiresPodcastPublic is true', async () => {
    // Mock API to return requiresPodcastPublic: true
    // Click publish
    // Assert toast with "Make Public" button appears
  });

  it('calls API with makePodcastPublic when user confirms', async () => {
    // Mock API, click publish, click "Make Public" in toast
    // Assert API called with makePodcastPublic: true
  });

  it('shows podcast private message on unpublish last episode', async () => {
    // Mock API to return podcastVisibilityChanged: true
    // Assert toast shows "Podcast is now private" message
  });

  it('invalidates podcast queries when visibility changes', async () => {
    // Assert queryClient.invalidateQueries called for podcasts
  });
});
```

### 7.4 E2E Tests

**File**: `frontend/tests/e2e/specs/episode-driven-visibility.spec.ts`

```typescript
describe('F101: Episode-Driven Visibility', () => {
  test('publish episode on private podcast shows confirmation toast', async () => {
    // Login as Pro user
    // Navigate to episode on private podcast
    // Click Publish
    // Assert toast with "Make Public" button
  });

  test('confirming makes both podcast and episode public', async () => {
    // Continue from above
    // Click "Make Public" in toast
    // Assert episode shows as public
    // Assert podcast shows as public in library
  });

  test('unpublishing last episode shows podcast private message', async () => {
    // Have podcast with single public episode
    // Unpublish it
    // Assert toast shows "Podcast is now private"
  });
});
```

---

## 8. Rollback Plan

### 8.1 Backend Rollback

1. Revert API endpoint changes (restore original publish/unpublish logic)
2. Re-enable PATCH privacy endpoint (remove 410 response)
3. No database rollback needed (no schema changes)

### 8.2 Frontend Rollback

1. Revert PublishButton component to previous version
2. Revert API client to previous version
3. Remove F101-specific types

### 8.3 Rollback Verification

```bash
# Run existing tests to verify rollback
cd backend && pytest tests/unit/api/test_episodes.py -v
cd frontend && npm test -- PublishButton
```

---

## 9. Implementation Phases

### Phase 1: Backend API Changes (2-3 hours)
1. Update `EpisodePublishResponse` schema with new fields
2. Create `EpisodePublishRequest` schema
3. Modify publish endpoint logic
4. Modify unpublish endpoint logic
5. Add service layer methods
6. Deprecate podcast privacy endpoint
7. Write unit tests
8. Write integration tests

### Phase 2: Frontend Changes (2-3 hours)
1. Update TypeScript types
2. Update API client functions
3. Modify PublishButton component
4. Add toast notification handling
5. Write unit tests
6. Write E2E tests

### Phase 3: Documentation & Review (1 hour)
1. Update api-design.md
2. Code review
3. Final testing

---

## 10. Open Questions

None - all questions resolved during design discussion.

---

## 11. References

- **Current Implementation**: `backend/app/api/v1/episodes.py` lines 1345-1560
- **PublishButton Component**: `frontend/components/episodes/PublishButton.tsx`
- **Episode Schema**: `backend/app/schemas/episode.py`
- **Related Features**: F025 (Episode Publishing), F026 (Public Library)

---

## 12. Approval

| Role | Name | Date | Signature |
|------|------|------|-----------|
| Product Owner | | | |
| Tech Lead | | | |
| Designer | Claude | 2025-12-29 | Auto-generated |

---

**Document End**
