# Episode Detail Page Redesign - Implementation Plan

**Document**: Technical Implementation Plan
**Date**: 2025-11-26
**Status**: ✅ COMPLETED
**Completed**: 2025-11-26
**Scope**: Frontend redesign + Backend API additions

---

## 1. Executive Summary

This plan outlines the redesign of the Episode Detail Page (`/podcasts/[id]/episodes/[episode_id]`) to create a cleaner, more connected audio experience. The main goals are:

1. **Cleaner Layout** - Reduce visual clutter, focus on the audio experience
2. **Episode Navigation** - Add prev/next buttons for completed episodes with hover tooltips
3. **Unified Audio-Segment Experience** - Clicking a segment seeks in the main audio (not individual MP3s)
4. **Visual Segment Progress** - Timeline blocks show which segments are "behind" during playback
5. **Single Active Segment Detail** - Show only the current/selected segment, not all cards
6. **Script Preview with Modal** - First line visible, full script in popup on click
7. **Caster Avatars with Popup** - Show caster avatars and names, with detailed popup including bio, traits, expertise

---

## 2. Current State Analysis

### Current Page Structure
```
┌─────────────────────────────────────────────────────────┐
│ Header: Episode 10 | Completed | Private                │
│ Title: Title Episode 10                                 │
│ Duration: 18:34 | Publish | Share buttons               │
├─────────────────────────────────────────────────────────┤
│ Waveform Audio Player                                   │
│ [Skip Back] [Play] [Skip Forward] | Time | Volume | DL  │
├─────────────────────────────────────────────────────────┤
│ Episode Segments                                        │
│ [Timeline: Intro|News|Trans|Topic|QT|Topic|QT|Topic|Out]│
│                                                         │
│ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐        │
│ │ Intro       │ │ News        │ │ Transition  │  ...   │
│ │ Full script │ │ Full script │ │ Full script │        │
│ └─────────────┘ └─────────────┘ └─────────────┘        │
│ (9 cards showing full scripts - very cluttered)         │
├─────────────────────────────────────────────────────────┤
│ Source Articles (broken data)                           │
├─────────────────────────────────────────────────────────┤
│ From podcast: Innovation Ways Podcast                   │
└─────────────────────────────────────────────────────────┘
```

### Issues Identified
1. **Cluttered Segment Cards** - All 9 segments show full scripts, overwhelming the page
2. **No Episode Navigation** - Cannot navigate to prev/next completed episodes
3. **Disconnected Audio/Segments** - Segments play individual MP3s, not main audio at timestamp
4. **No Visual Playback Progress** - Segment timeline doesn't reflect current playback position
5. **No Caster Information** - Segments don't show who is speaking
6. **Broken Source Articles** - Data issue showing "Unknown Source"

---

## 3. Proposed Design

### 3.1 New Page Layout
```
┌─────────────────────────────────────────────────────────┐
│ ← Back to Podcast                                       │
│                                                         │
│ ┌─────────────────────────────────────────────────────┐│
││ [◀ Prev]                                     [Next ▶] ││
││  ↳ Hover: "Episode 9: Title..."    Hover: "Disabled" ││
│└─────────────────────────────────────────────────────┘│
│                                                         │
│ Episode 10 · Completed · Private                        │
│ ┌─────────────────────────────────────────────────────┐│
││                  TITLE EPISODE 10                     ││
││           Published: Nov 26, 2025 · 18:34            ││
│└─────────────────────────────────────────────────────┘│
│                                                         │
│ ┌─────────────────────────────────────────────────────┐│
││ ▓▓▓▓▓▓▓░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░ ││
││ [Waveform with segment overlay colors]                ││
││                                                        ││
││ ┌─────┬──────┬───┬────────┬──┬────────┬──┬────────┬──┐││
│││Intro│ News │ T │Topic 1 │QT│Topic 2 │QT│Topic 3 │Out│││
││└─────┴──────┴───┴────────┴──┴────────┴──┴────────┴──┘││
││ 0:00 ─────────────── ● ─────────────────────── 18:34 ││
││                                                        ││
││      [◀◀] [◀] [▶/❚❚] [▶] [▶▶]   3:45 / 18:34         ││
││                                 🔊 ─────○───── 💾     ││
│└─────────────────────────────────────────────────────┘│
│                                                         │
│ ┌─────────────────────────────────────────────────────┐│
││ SEGMENT DETAIL (shows current/selected segment)       ││
││ ┌───────────────────────────────────────────────────┐││
│││ 🎙 Intro · Segment 1 · 0:58                        │││
│││                                                     │││
│││ Casters:                                            │││
│││ ┌──────┐ ┌──────┐ ┌──────┐                         │││
│││ │ [AV] │ │ [AV] │ │ [AV] │   ← Click for popup    │││
│││ │Alex  │ │Sarah │ │John  │                         │││
│││ └──────┘ └──────┘ └──────┘                         │││
│││                                                     │││
│││ Script Preview:                                     │││
│││ "Welcome back to the show, everyone! So glad..."   │││
│││ [Click to view full script →]                      │││
││└───────────────────────────────────────────────────┘││
│└─────────────────────────────────────────────────────┘│
│                                                         │
│ Topics Covered                                          │
│ [Topic Cards - existing component, keep as-is]         │
│                                                         │
│ Source Articles                                         │
│ [Source Articles - existing component, keep as-is]     │
└─────────────────────────────────────────────────────────┘
```

### 3.2 Design Aesthetic

**Theme**: Sonic Noir (maintaining existing dark theme with green accents)

**Key Visual Elements**:
- **Segment Colors** (different opacity/hue for each type):
  - `intro`: Primary green at 60% opacity
  - `news`: Primary green at 80% opacity
  - `main_transition`: Muted gray at 40% opacity
  - `topic`: Primary green at 70% opacity (slightly different hue per topic)
  - `quick_transition`: Muted gray at 30% opacity
  - `outro`: Primary green at 60% opacity

- **"Behind" Segment State**: When audio is playing, segments that have passed get:
  - Reduced opacity (40%)
  - Slight desaturation
  - Checkmark indicator overlay

- **"Current" Segment State**:
  - Full color with glow effect
  - Pulsing border animation
  - Elevated with subtle shadow

- **Caster Avatars**:
  - Circular with subtle border
  - Hover: Scale up slightly, show name tooltip
  - Click: Open elegant modal with full details

---

## 4. Technical Implementation

### 4.1 Backend Changes

#### 4.1.1 Adjacent Episodes API Endpoint

**New Endpoint**: `GET /api/v1/episodes/{episode_id}/adjacent`

```python
# backend/app/api/v1/episodes.py

@router.get(
    "/{episode_id}/adjacent",
    response_model=AdjacentEpisodesResponse,
    summary="Get adjacent completed episodes",
    description="Returns previous and next completed episodes for navigation",
)
async def get_adjacent_episodes(
    episode_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AdjacentEpisodesResponse:
    """
    Get previous and next completed episodes for the same podcast.

    Logic:
    - Previous: Most recent completed episode with episode_number < current
    - Next: Earliest completed episode with episode_number > current
    """
```

**Response Schema**:
```python
# backend/app/schemas/episode.py

class AdjacentEpisodeInfo(BaseModel):
    episode_id: int
    episode_number: int
    title: str | None

class AdjacentEpisodesResponse(BaseModel):
    previous: AdjacentEpisodeInfo | None
    next: AdjacentEpisodeInfo | None
```

#### 4.1.2 Caster Details with Avatar Fallback

**Update Segment Response** to include caster details:

```python
# Update EpisodeSegmentResponse to include full caster info

class SegmentCasterInfo(BaseModel):
    caster_id: int
    caster_name: str
    caster_bio: str | None
    role: str  # 'host' or 'guest'
    personality_traits: str | None
    expertise_areas: list[str] | None
    avatar_url: str | None  # API endpoint for avatar image

class EpisodeSegmentResponse(BaseModel):
    # ... existing fields ...
    casters: list[SegmentCasterInfo] = []  # Add this field
```

**New Endpoint for Caster Avatar**:

```python
# backend/app/api/v1/casters.py

@router.get(
    "/{caster_id}/avatar",
    summary="Get caster avatar image",
    description="Returns caster avatar with fallback to casters_reference",
)
async def get_caster_avatar(caster_id: int, ...) -> Response:
    """
    Returns avatar image for caster.

    Fallback logic:
    1. Check casters.avatar (binary data)
    2. If null, check casters_reference.avatar via caster_ref_id FK
    3. If null, return default avatar placeholder
    """
```

#### 4.1.3 Segment Start Times

Add calculated `start_time_seconds` to segment response:

```python
class EpisodeSegmentResponse(BaseModel):
    # ... existing fields ...
    start_time_seconds: int  # Cumulative start time in the episode
```

This is calculated as the sum of all previous segments' durations.

---

### 4.2 Frontend Changes

#### 4.2.1 New Components

| Component | Purpose | Location |
|-----------|---------|----------|
| `EpisodeNavigation` | Prev/Next buttons with tooltips | `components/episodes/EpisodeNavigation.tsx` |
| `UnifiedAudioPlayer` | Combined waveform + segment timeline | `components/episodes/UnifiedAudioPlayer.tsx` |
| `SegmentTimelineBar` | Clickable segment blocks with colors | `components/episodes/SegmentTimelineBar.tsx` |
| `ActiveSegmentPanel` | Single segment detail view | `components/episodes/ActiveSegmentPanel.tsx` |
| `CasterAvatar` | Avatar with hover/click behavior | `components/episodes/CasterAvatar.tsx` |
| `CasterDetailModal` | Full caster info popup | `components/episodes/CasterDetailModal.tsx` |
| `ScriptPreviewModal` | Full script popup | `components/episodes/ScriptPreviewModal.tsx` |

#### 4.2.2 State Management

The unified audio player needs to manage:
- Current playback time (from audio element)
- Current segment (calculated from time vs segment start times)
- Selected segment (user clicked on timeline, may differ from current when paused)

```typescript
// useUnifiedAudioPlayer.ts hook

interface AudioPlayerState {
  isPlaying: boolean;
  currentTime: number;
  duration: number;
  volume: number;
  isMuted: boolean;

  // Segment tracking
  currentSegmentIndex: number;  // Based on playback position
  selectedSegmentIndex: number | null;  // User selection (when paused)

  // Segment data with start times
  segments: SegmentWithTiming[];
}

interface SegmentWithTiming extends EpisodeSegmentResponse {
  startTimeSeconds: number;
  endTimeSeconds: number;
}
```

#### 4.2.3 New API Client Functions

```typescript
// frontend/lib/api/episodes.ts

/**
 * Get adjacent episodes for navigation
 */
export async function getAdjacentEpisodes(episodeId: number): Promise<{
  previous: { episodeId: number; episodeNumber: number; title: string | null } | null;
  next: { episodeId: number; episodeNumber: number; title: string | null } | null;
}> {
  return apiClient(`/episodes/${episodeId}/adjacent`);
}

/**
 * Get caster avatar URL
 */
export function getCasterAvatarUrl(casterId: number): string {
  const baseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
  return `${baseUrl}/casters/${casterId}/avatar`;
}
```

#### 4.2.4 React Query Hooks

```typescript
// frontend/lib/hooks/useAdjacentEpisodes.ts

export function useAdjacentEpisodes(episodeId: number) {
  return useQuery({
    queryKey: ['episode', episodeId, 'adjacent'],
    queryFn: () => getAdjacentEpisodes(episodeId),
    enabled: Boolean(episodeId),
    staleTime: 60000, // Cache for 1 minute
  });
}
```

---

### 4.3 Component Specifications

#### 4.3.1 EpisodeNavigation Component

```tsx
interface EpisodeNavigationProps {
  podcastId: number;
  episodeId: number;
}

// Behavior:
// - Fetches adjacent episodes on mount
// - Prev button: Disabled if no previous, shows tooltip with episode title on hover
// - Next button: Disabled if no next, shows tooltip with episode title on hover
// - Click navigates to the episode page
```

**UI Specs**:
- Buttons positioned at left and right of header area
- Ghost/outline style, subtle on dark background
- Disabled state: 50% opacity, cursor-not-allowed
- Hover tooltip: Episode title, max 50 chars with ellipsis

#### 4.3.2 SegmentTimelineBar Component

```tsx
interface SegmentTimelineBarProps {
  segments: SegmentWithTiming[];
  currentTime: number;
  isPlaying: boolean;
  onSegmentClick: (segmentIndex: number) => void;
  selectedSegmentIndex: number | null;
}

// Behavior:
// - Renders proportional-width blocks for each segment
// - Colors based on segment type
// - "Behind" segments (endTime < currentTime): Reduced opacity + checkmark
// - "Current" segment (startTime <= currentTime < endTime): Glow effect
// - "Ahead" segments: Normal color
// - Click on segment: Triggers seek to segment start time
```

**Segment Colors**:
```css
--segment-intro: hsl(142, 70%, 45%, 0.6);
--segment-news: hsl(142, 70%, 45%, 0.8);
--segment-transition: hsl(0, 0%, 50%, 0.4);
--segment-topic: hsl(142, 70%, 45%, 0.7);
--segment-quick-transition: hsl(0, 0%, 50%, 0.3);
--segment-outro: hsl(142, 70%, 45%, 0.6);
```

#### 4.3.3 ActiveSegmentPanel Component

```tsx
interface ActiveSegmentPanelProps {
  segment: SegmentWithTiming;
  isCurrentlyPlaying: boolean;
}

// Display:
// - Segment type badge with color
// - Segment number and duration
// - Caster avatars in a row (CasterAvatar components)
// - Script preview (first 100 chars + "...")
// - Click indicator for full script modal
```

#### 4.3.4 CasterDetailModal Component

```tsx
interface CasterDetailModalProps {
  casterId: number;
  isOpen: boolean;
  onClose: () => void;
}

// Display:
// - Large avatar at top
// - Caster name (heading)
// - Role badge (Host/Guest)
// - Bio section
// - Personality Traits (bullet list or tags)
// - Expertise Areas (tags)
```

---

## 5. Implementation Phases

### Phase 1: Backend API (Estimated: 2-3 hours)
1. Add `AdjacentEpisodesResponse` schema
2. Implement `GET /episodes/{id}/adjacent` endpoint
3. Update segment response to include `start_time_seconds`
4. Update segment response to include caster details
5. Add caster avatar endpoint with fallback logic
6. Write unit tests for new endpoints
7. Update OpenAPI documentation

### Phase 2: Frontend Foundation (Estimated: 3-4 hours)
1. Create `useAdjacentEpisodes` hook
2. Create `useUnifiedAudioPlayer` hook with segment tracking
3. Add API client functions
4. Generate TypeScript types from updated OpenAPI

### Phase 3: UI Components (Estimated: 6-8 hours)
1. `EpisodeNavigation` - Prev/Next buttons
2. `SegmentTimelineBar` - Colored segment blocks with progress
3. `UnifiedAudioPlayer` - Integrated waveform + timeline
4. `ActiveSegmentPanel` - Single segment detail
5. `CasterAvatar` - Avatar with hover/click
6. `CasterDetailModal` - Full caster info popup
7. `ScriptPreviewModal` - Full script popup

### Phase 4: Page Integration (Estimated: 2-3 hours)
1. Refactor episode detail page to use new components
2. Remove old segment cards grid
3. Wire up all state and event handlers
4. Test audio-segment synchronization

### Phase 5: Testing & Polish (Estimated: 2-3 hours)
1. E2E tests for episode navigation
2. E2E tests for segment clicking and audio sync
3. Accessibility review (keyboard navigation, screen readers)
4. Performance optimization (lazy loading, memoization)

---

## 6. Data Flow Diagram

```
┌──────────────────────────────────────────────────────────────┐
│                    Episode Detail Page                        │
├──────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌─────────────────┐     ┌──────────────────────┐            │
│  │ useEpisodeDetail │────▶│ Episode data + segments│           │
│  └─────────────────┘     └──────────────────────┘            │
│                                 │                             │
│  ┌──────────────────┐          │                             │
│  │useAdjacentEpisodes│          │                             │
│  └──────────────────┘          │                             │
│          │                     │                             │
│          ▼                     ▼                             │
│  ┌────────────────┐   ┌────────────────────────┐            │
│  │EpisodeNavigation│   │   UnifiedAudioPlayer    │            │
│  │ Prev | Next     │   │ ┌────────────────────┐ │            │
│  └────────────────┘   │ │   Waveform Audio    │ │            │
│                        │ ├────────────────────┤ │            │
│                        │ │ SegmentTimelineBar │◀──── Audio   │
│                        │ │ [Colored blocks]   │     currentTime│
│                        │ └────────────────────┘ │            │
│                        └───────────┬────────────┘            │
│                                    │                         │
│                    User clicks     │ Segment click           │
│                    segment block   │                         │
│                                    ▼                         │
│                        ┌────────────────────┐                │
│                        │ Seek audio to      │                │
│                        │ segment.startTime  │                │
│                        └────────────────────┘                │
│                                    │                         │
│                                    ▼                         │
│                        ┌────────────────────┐                │
│                        │ ActiveSegmentPanel │                │
│                        │ - Casters          │                │
│                        │ - Script preview   │                │
│                        └────────────────────┘                │
│                           │           │                      │
│                    Click  │           │ Click                │
│                    avatar │           │ script               │
│                           ▼           ▼                      │
│              ┌─────────────────┐ ┌─────────────────┐        │
│              │CasterDetailModal│ │ScriptPreviewModal│        │
│              └─────────────────┘ └─────────────────┘        │
│                                                               │
└──────────────────────────────────────────────────────────────┘
```

---

## 7. API Contract Changes

### 7.1 New Endpoint: Adjacent Episodes

```yaml
/api/v1/episodes/{episodeId}/adjacent:
  get:
    summary: Get adjacent completed episodes
    description: Returns previous and next completed episodes for navigation
    parameters:
      - name: episodeId
        in: path
        required: true
        schema:
          type: integer
    responses:
      200:
        description: Adjacent episodes
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/AdjacentEpisodesResponse'

components:
  schemas:
    AdjacentEpisodeInfo:
      type: object
      properties:
        episodeId:
          type: integer
        episodeNumber:
          type: integer
        title:
          type: string
          nullable: true
    AdjacentEpisodesResponse:
      type: object
      properties:
        previous:
          $ref: '#/components/schemas/AdjacentEpisodeInfo'
          nullable: true
        next:
          $ref: '#/components/schemas/AdjacentEpisodeInfo'
          nullable: true
```

### 7.2 Updated Segment Response

```yaml
EpisodeSegmentResponse:
  type: object
  properties:
    # ... existing fields ...
    startTimeSeconds:
      type: integer
      description: Cumulative start time in the episode (seconds)
    casters:
      type: array
      items:
        $ref: '#/components/schemas/SegmentCasterInfo'

SegmentCasterInfo:
  type: object
  properties:
    casterId:
      type: integer
    casterName:
      type: string
    casterBio:
      type: string
      nullable: true
    role:
      type: string
      enum: [host, guest]
    personalityTraits:
      type: string
      nullable: true
    expertiseAreas:
      type: array
      items:
        type: string
      nullable: true
    avatarUrl:
      type: string
      nullable: true
      description: API endpoint for avatar image
```

---

## 8. Testing Strategy

### 8.1 Backend Tests

```python
# tests/unit/api/test_episodes_adjacent.py

class TestAdjacentEpisodes:
    async def test_returns_previous_and_next(self, ...):
        """Test with episodes before and after current"""

    async def test_no_previous_for_first_episode(self, ...):
        """Test first episode has no previous"""

    async def test_no_next_for_last_episode(self, ...):
        """Test last episode has no next"""

    async def test_only_completed_episodes(self, ...):
        """Test skips non-completed episodes"""
```

### 8.2 Frontend Tests

```typescript
// tests/e2e/specs/episode-navigation.spec.ts

describe('Episode Navigation', () => {
  test('shows prev/next buttons', ...);
  test('prev button shows tooltip with episode title', ...);
  test('prev button is disabled for first episode', ...);
  test('clicking prev navigates to previous episode', ...);
});

// tests/e2e/specs/segment-timeline.spec.ts

describe('Segment Timeline', () => {
  test('segments show different colors by type', ...);
  test('clicking segment seeks audio to start time', ...);
  test('passed segments show reduced opacity', ...);
  test('current segment has glow effect', ...);
});
```

---

## 9. Documentation Updates

| Document | Changes |
|----------|---------|
| `docs/api-design.md` | Add adjacent episodes endpoint |
| `docs/db_datamodel.md` | No changes (using existing tables) |
| `api-contracts/v1/episodes-api.yaml` | Add new endpoint + updated schemas |
| `frontend/src/types/api/episodes.generated.ts` | Regenerate from OpenAPI |

---

## 10. Design Decisions (Confirmed)

1. **Segment Colors**: ✅ Topics will have slightly different hues within the same color family
   - Topic 1: `hsl(142, 70%, 45%, 0.7)`
   - Topic 2: `hsl(142, 60%, 50%, 0.7)`
   - Topic 3: `hsl(142, 80%, 40%, 0.7)`
   - All stay within the green primary color family

2. **Caster Avatar Fallback**: ✅ Use `/frontend/assets/default_caster_logo.png`
   - Check casters.avatar first
   - Then check casters_reference via caster_ref_id FK
   - Finally fall back to default_caster_logo.png

3. **Script Preview Length**: ✅ First 200 characters with "..." and click to expand

4. **Mobile Layout**: Use best judgment (horizontal scroll with touch gestures)

5. **Keyboard Navigation**: Yes, arrow keys navigate between segments when focused

6. **Auto-scroll Segment Panel**: ✅ Auto-updates as audio plays UNLESS user clicks a segment
   - When user clicks a segment, panel "pins" to that segment
   - Unpins when: user clicks different segment, or audio naturally reaches that segment

7. **Segment Download**: ✅ Add dedicated download button in ActiveSegmentPanel
   - Downloads the specific segment MP3 file

---

## 11. Risk Assessment

| Risk | Impact | Mitigation |
|------|--------|------------|
| Audio seeking precision | Segments might not align perfectly | Add 0.5s buffer, use segment start times from API |
| Large episodes with many segments | Timeline blocks too narrow | Set minimum width, use tooltip for narrow blocks |
| Missing caster data | Avatar fallback complexity | Implement robust fallback chain with default |
| Performance with segment tracking | Frequent re-renders | Use React.memo, throttle time updates |

---

## 12. Summary

This redesign transforms the Episode Detail page from a cluttered information dump into a focused, audio-centric experience. Key improvements:

1. **Navigation**: Easy prev/next episode access with tooltips
2. **Unified Player**: Waveform and segments work together
3. **Visual Progress**: Clear indication of playback position in timeline
4. **Clean Details**: Single segment panel instead of all cards
5. **Rich Caster Info**: Avatars and detailed popups

The implementation follows PodForger's established patterns and maintains the Sonic Noir aesthetic while creating a more polished, professional interface.

---

## 13. Implementation Summary (Completed 2025-11-26)

### Backend Implementations

| File | Changes |
|------|---------|
| `backend/app/api/v1/episodes.py` | Added `GET /{episode_id}/adjacent` and `GET /{episode_id}/casters` endpoints |
| `backend/app/api/v1/casters.py` | Added `GET /{caster_id}/avatar` endpoint with fallback chain |
| `backend/app/schemas/episode.py` | Added `AdjacentEpisodeInfo`, `AdjacentEpisodesResponse`, `CasterInfo`, `EpisodeCastersResponse` schemas |

### Frontend Implementations

| Component | File | Purpose |
|-----------|------|---------|
| `UnifiedAudioPlayer` | `components/episodes/UnifiedAudioPlayer.tsx` | Main player with waveform + segment timeline |
| `EpisodeNavigation` | `components/episodes/EpisodeNavigation.tsx` | Prev/next episode buttons with tooltips |
| `SegmentDetailPanel` | `components/episodes/SegmentDetailPanel.tsx` | Active segment detail with script preview |
| `CasterPopover` | `components/episodes/CasterPopover.tsx` | Caster avatar with popup details |

### API Client & Hooks

| File | Functions/Hooks |
|------|-----------------|
| `lib/api/episodes.ts` | `getAdjacentEpisodes()`, `getEpisodeCasters()`, `getCasterAvatarUrl()` |
| `lib/hooks/useAdjacentEpisodes.ts` | `useAdjacentEpisodes()` hook |
| `lib/hooks/useEpisodeCasters.ts` | `useEpisodeCasters()` hook |
| `lib/types/episode.ts` | Added types, `SEGMENT_TYPE_COLORS`, `getTopicVariantColor()` |

### Tests Created

| Category | File |
|----------|------|
| Backend API | `tests/api/test_episode_detail_redesign.py` |
| Frontend Unit | `tests/unit/components/episodes/EpisodeNavigation.test.tsx` |
| Frontend Unit | `tests/unit/components/episodes/SegmentDetailPanel.test.tsx` |
| Frontend Unit | `tests/unit/components/episodes/CasterPopover.test.tsx` |
| Frontend Unit | `tests/unit/components/episodes/UnifiedAudioPlayer.test.tsx` |

### Features Delivered

1. ✅ **Episode Navigation**: Prev/next buttons with tooltips showing episode title
2. ✅ **Unified Audio Player**: Waveform with integrated segment timeline
3. ✅ **Segment Timeline**: Color-coded blocks, click-to-seek, visual "behind" state
4. ✅ **Active Segment Panel**: Script preview (200 chars), full script dialog
5. ✅ **Caster Popover**: Avatar with bio, personality, expertise popup
6. ✅ **Avatar Fallback**: caster → caster_ref → default_caster_logo.png
7. ✅ **Segment Download**: Download button for individual segment MP3
8. ✅ **Auto-follow/Pin**: Auto-updates during playback, pins on user click
