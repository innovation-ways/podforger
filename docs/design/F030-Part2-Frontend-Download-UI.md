# Design Document: F030-Part2 - Frontend Download UI

**Feature ID**: F030-Part2
**Feature Name**: Frontend Download UI - Episode Offline Download
**Priority**: HIGH
**Effort Estimate**: Small (1-2 days)
**Dependencies**: F030-Part1 (Backend Download API)
**Phase**: 2 Completion
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

### 1.1 Purpose

Implement user-facing download buttons and UI components to enable users to download podcast episodes for offline listening during commutes, flights, or areas with poor connectivity.

### 1.2 Problem Statement

**Current State**:
- Backend download API implemented (F030-Part1)
- Episode player page exists (`frontend/app/episodes/[id]/page.tsx`)
- Episode list pages exist (user dashboard, podcast episodes)
- No download button or download UI
- Users can only stream episodes online
- No indication of download capability

**Consequences Without Download UI**:
1. **Feature Invisible**: Backend API exists but users can't access it
2. **Poor UX**: Users don't know offline listening is possible
3. **Wasted Implementation**: Backend work not utilized
4. **Competitive Gap**: Other podcast apps have prominent download buttons
5. **Missed Use Cases**: Commuters, travelers can't benefit from feature

### 1.3 Goals

**Primary Goals**:
- Add download button to episode player page
- Add download link/button to episode list pages
- Download triggers browser file download (Content-Disposition: attachment)
- Clear visual feedback (download icon, loading state)
- Handle errors gracefully (404, 403, 429 rate limit)
- Mobile-friendly download experience
- Accessibility compliant (keyboard navigation, screen reader)

**Secondary Goals**:
- Download progress indicator (for large files)
- Downloaded episodes tracking (localStorage)
- "Play from download" option (browser only)
- Download queue (multiple downloads)
- Download history log

### 1.4 Non-Goals

- **Native app downloads** (browser-only for MVP)
- **Background downloads** (standard browser download)
- **Download manager** (advanced feature, future)
- **Automatic downloads** (user-initiated only)
- **P2P sharing** (not in scope)

### 1.5 Success Criteria

✅ Download button visible on episode player page
✅ Download button visible on episode list pages
✅ Clicking download triggers file download
✅ Loading state shown during download initialization
✅ Error messages displayed for failures (403, 404, 429)
✅ Download button disabled for episodes without audio
✅ Mobile-responsive (44x44px touch targets, tested on iPhone/Android)
✅ Keyboard accessible (focus, Enter/Space key)
✅ Screen reader friendly (aria-labels, accessible names)
✅ Works on Safari, Chrome, Firefox (desktop + mobile)
✅ Download count displayed (from backend)
✅ Rate limit error shown gracefully ("Try again in X minutes")

---

## 2. Database Changes

### 2.1 Database Changes

**No database changes required.** Frontend-only implementation.

---

## 3. UI/UX Design

### 3.1 Download Button Component

**Component**: `DownloadButton.tsx`

**Location**: `frontend/components/episodes/DownloadButton.tsx`

**Props**:
```typescript
interface DownloadButtonProps {
  episodeId: number;
  episodeName: string;
  audioUrl?: string | null;
  downloadCount?: number;
  variant?: 'primary' | 'secondary' | 'icon-only';
  size?: 'sm' | 'md' | 'lg';
  showDownloadCount?: boolean;
  className?: string;
}
```

**Visual States**:
1. **Default**: Download icon with text "Download" (desktop) or icon only (mobile)
2. **Hover**: Tooltip "Download episode for offline listening"
3. **Loading**: Spinner icon, text "Preparing download..."
4. **Success**: Brief checkmark icon, then revert to default
5. **Error**: Error icon, error message displayed nearby
6. **Disabled**: Grayed out, cursor not-allowed (no audio file)

**Accessibility**:
```tsx
<button
  aria-label={`Download episode ${episodeName} for offline listening`}
  aria-disabled={!audioUrl}
  role="button"
  tabIndex={0}
>
  <DownloadIcon aria-hidden="true" />
  <span className="sr-only">Download episode</span>
</button>
```

### 3.2 Episode Player Page Integration

**File**: `frontend/app/episodes/[id]/page.tsx`

**Layout**:
```
┌─────────────────────────────────────────────────────┐
│ Episode Title                                       │
│ Podcast Name • Date • Duration                     │
├─────────────────────────────────────────────────────┤
│                                                     │
│ [▶️ Play]  [⬇️ Download]  [🔗 Share]             │
│                                                     │
│ 🎧 Downloaded 42 times                             │
├─────────────────────────────────────────────────────┤
│ Description...                                      │
└─────────────────────────────────────────────────────┘
```

**Button Placement**:
- Primary action bar below episode metadata
- Download button next to Play button
- Download count shown below buttons (if > 0)

**Mobile Layout** (< 768px):
```
┌─────────────────────────┐
│ Episode Title          │
│ Podcast • Date         │
├─────────────────────────┤
│ [▶️ Play]             │
│ [⬇️ Download]         │
│ [🔗 Share]            │
│                        │
│ Downloaded 42 times    │
└─────────────────────────┘
```

### 3.3 Episode List Page Integration

**File**: `frontend/app/podcasts/[id]/episodes/page.tsx`

**List Item Layout**:
```
┌───────────────────────────────────────────────────┐
│ Episode Title              [⬇️]  [▶️]  [⋯]      │
│ Date • Duration • Status                        │
└───────────────────────────────────────────────────┘
```

**Download Button**:
- Icon-only button (space constrained)
- Tooltip on hover: "Download"
- 44x44px touch target (mobile)
- Positioned right side of list item

**Mobile Layout**:
```
┌─────────────────────────────┐
│ Episode Title       [⬇️][▶️] │
│ Date • Duration            │
└─────────────────────────────┘
```

### 3.4 Error Handling UI

**Rate Limit Error** (429):
```
┌─────────────────────────────────────────────┐
│ ⚠️ Download limit reached                  │
│                                             │
│ You've reached your daily download limit   │
│ (50 episodes/day for free tier).           │
│                                             │
│ Try again in 3 hours                        │
│                                             │
│ [Upgrade to Pro] (200 downloads/day)        │
└─────────────────────────────────────────────┘
```

**Unauthorized Error** (403):
```
┌─────────────────────────────────────────────┐
│ ⚠️ Unable to download                      │
│                                             │
│ This episode is from a private podcast.    │
│ Only the podcast owner can download.       │
└─────────────────────────────────────────────┘
```

**File Not Found Error** (404):
```
┌─────────────────────────────────────────────┐
│ ⚠️ Audio file not available                │
│                                             │
│ This episode hasn't finished generating    │
│ yet. Please try again later.               │
└─────────────────────────────────────────────┘
```

### 3.5 Download Progress Indicator (Optional)

**For Large Files** (> 10MB):

```tsx
<div className="download-progress">
  <div className="progress-bar" style={{ width: `${progress}%` }} />
  <span>{progress}% • {downloadedMB}MB / {totalMB}MB</span>
</div>
```

**Note**: Browser native downloads don't expose progress. This requires Fetch API + Blob approach (advanced).

---

## 4. API Integration

### 4.1 Download API Call

**Endpoint**: `GET /api/v1/episodes/{episode_id}/download`

**Implementation**:
```typescript
async function downloadEpisode(episodeId: number, episodeName: string) {
  try {
    // Fetch audio file
    const response = await fetch(
      `/api/v1/episodes/${episodeId}/download`,
      {
        headers: {
          'Authorization': `Bearer ${accessToken}`,
        },
      }
    );

    if (!response.ok) {
      if (response.status === 429) {
        throw new Error('Rate limit exceeded');
      } else if (response.status === 403) {
        throw new Error('Unauthorized');
      } else if (response.status === 404) {
        throw new Error('Audio file not found');
      } else {
        throw new Error('Download failed');
      }
    }

    // Get blob and trigger download
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${episodeName}.mp3`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);

    return { success: true };
  } catch (error) {
    return { success: false, error: error.message };
  }
}
```

**Alternative (Direct Link Approach)**:
```typescript
// Simpler, but no error handling
function downloadEpisode(episodeId: number, episodeName: string) {
  const url = `/api/v1/episodes/${episodeId}/download?inline=false`;
  const a = document.createElement('a');
  a.href = url;
  a.download = `${episodeName}.mp3`;
  a.click();
}
```

**Recommendation**: Use Fetch API approach for error handling.

### 4.2 Rate Limit Handling

**Response Headers** (from backend):
```
X-RateLimit-Limit: 50
X-RateLimit-Remaining: 35
X-RateLimit-Reset: 1699564800
```

**UI Display**:
```tsx
<div className="download-quota">
  <span>Downloads remaining today: {remaining}/{limit}</span>
  <Link href="/pricing">Upgrade to Pro for 200/day</Link>
</div>
```

**Rate Limit Error** (429):
```tsx
<Alert variant="warning">
  <AlertIcon />
  <AlertTitle>Download limit reached</AlertTitle>
  <AlertDescription>
    You've used {limit} downloads today. Try again {formatRetryTime(resetTime)}.
    <Link href="/pricing">Upgrade to Pro for more downloads</Link>
  </AlertDescription>
</Alert>
```

---

## 5. State Management

### 5.1 Download State Hook

**Hook**: `useEpisodeDownload.ts`

```typescript
interface DownloadState {
  isDownloading: boolean;
  error: string | null;
  progress?: number; // Optional: for progress tracking
}

function useEpisodeDownload(episodeId: number, episodeName: string) {
  const [state, setState] = useState<DownloadState>({
    isDownloading: false,
    error: null,
  });

  const downloadEpisode = async () => {
    setState({ isDownloading: true, error: null });

    try {
      const result = await downloadEpisodeAPI(episodeId, episodeName);
      if (!result.success) {
        setState({ isDownloading: false, error: result.error });
      } else {
        setState({ isDownloading: false, error: null });
      }
    } catch (error) {
      setState({ isDownloading: false, error: error.message });
    }
  };

  return { ...state, downloadEpisode };
}
```

### 5.2 Downloaded Episodes Tracking (Optional)

**localStorage**:
```typescript
interface DownloadedEpisode {
  episodeId: number;
  downloadedAt: string;
  fileName: string;
}

function markEpisodeAsDownloaded(episodeId: number, fileName: string) {
  const downloaded = JSON.parse(
    localStorage.getItem('downloaded_episodes') || '[]'
  );
  downloaded.push({
    episodeId,
    downloadedAt: new Date().toISOString(),
    fileName,
  });
  localStorage.setItem('downloaded_episodes', JSON.stringify(downloaded));
}

function isEpisodeDownloaded(episodeId: number): boolean {
  const downloaded = JSON.parse(
    localStorage.getItem('downloaded_episodes') || '[]'
  );
  return downloaded.some((ep: DownloadedEpisode) => ep.episodeId === episodeId);
}
```

**UI Indicator**:
```tsx
{isEpisodeDownloaded(episode.id) && (
  <Badge variant="success">
    <CheckIcon /> Downloaded
  </Badge>
)}
```

---

## 6. Mobile Responsiveness

### 6.1 Touch Target Requirements (WCAG 2.1 AA)

**Minimum Size**: 44x44px

**Implementation**:
```tsx
<button
  className="min-w-[44px] min-h-[44px] flex items-center justify-center"
  aria-label="Download episode"
>
  <DownloadIcon className="w-5 h-5" />
</button>
```

### 6.2 Mobile Layout Tests

**Test Devices** (from F024):
- iPhone SE (320px viewport)
- iPhone 13 (390px)
- Pixel 5 (393px)
- iPad (768px)

**Responsive Breakpoints**:
```css
/* Mobile first */
.download-button {
  /* Icon only on mobile */
  @apply p-2;
}

/* Tablet and up */
@media (min-width: 768px) {
  .download-button {
    /* Icon + text on desktop */
    @apply px-4 py-2;
  }
}
```

### 6.3 iOS Safari Considerations

**File Download Behavior**:
- iOS Safari opens downloaded file in new tab
- Cannot customize download location (goes to Downloads folder)
- File name from `Content-Disposition` header respected

**Testing Required**:
- Test on iPhone with Safari
- Verify download triggers correctly
- Verify file name correct

---

## 7. Accessibility Requirements

### 7.1 Keyboard Navigation

**Requirements**:
- ✅ Download button focusable (tabIndex=0)
- ✅ Focus visible (outline ring)
- ✅ Enter key triggers download
- ✅ Space key triggers download
- ✅ Escape key cancels (if modal shown)

**Implementation**:
```tsx
<button
  onKeyDown={(e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      downloadEpisode();
    }
  }}
  className="focus:ring-2 focus:ring-primary focus:outline-none"
>
  Download
</button>
```

### 7.2 Screen Reader Support

**Requirements**:
- ✅ Button has accessible name
- ✅ Loading state announced
- ✅ Error messages announced
- ✅ Success feedback announced

**Implementation**:
```tsx
<button aria-label={`Download episode ${episodeName}`}>
  <DownloadIcon aria-hidden="true" />
  <span className="sr-only">Download episode</span>
</button>

{isDownloading && (
  <div role="status" aria-live="polite">
    Preparing download...
  </div>
)}

{error && (
  <div role="alert" aria-live="assertive">
    Download failed: {error}
  </div>
)}
```

### 7.3 Color Contrast (WCAG AA)

**Requirements**:
- ✅ Button text contrast ≥ 4.5:1
- ✅ Icon contrast ≥ 3:1
- ✅ Error text contrast ≥ 4.5:1

**Testing**:
- Use browser DevTools contrast checker
- Use axe DevTools accessibility plugin

---

## 8. Test Requirements

### 8.1 Test Coverage Target

**Target**: 85%+ test coverage for download UI components.

### 8.2 Unit Tests (Vitest + React Testing Library)

**File**: `frontend/components/episodes/__tests__/DownloadButton.test.tsx`

**Test Cases** (15+ tests):

1. **Rendering Tests**:
   - `test_download_button_renders_with_icon`
   - `test_download_button_renders_with_text_on_desktop`
   - `test_download_button_icon_only_on_mobile`
   - `test_download_button_disabled_when_no_audio_url`

2. **Interaction Tests**:
   - `test_clicking_download_button_triggers_download`
   - `test_download_button_shows_loading_state`
   - `test_download_button_shows_success_state`
   - `test_download_button_shows_error_state`

3. **Error Handling Tests**:
   - `test_rate_limit_error_displays_message`
   - `test_unauthorized_error_displays_message`
   - `test_file_not_found_error_displays_message`

4. **Accessibility Tests**:
   - `test_download_button_has_accessible_label`
   - `test_download_button_focusable_by_keyboard`
   - `test_enter_key_triggers_download`
   - `test_loading_state_announced_to_screen_reader`
   - `test_error_message_announced_to_screen_reader`

**File**: `frontend/hooks/__tests__/useEpisodeDownload.test.ts`

**Test Cases** (8+ tests):

1. **Hook State Tests**:
   - `test_initial_state_is_not_downloading`
   - `test_download_sets_is_downloading_to_true`
   - `test_successful_download_sets_is_downloading_to_false`
   - `test_failed_download_sets_error_message`

2. **API Integration Tests**:
   - `test_download_calls_api_with_correct_episode_id`
   - `test_download_handles_429_rate_limit_error`
   - `test_download_handles_403_unauthorized_error`
   - `test_download_handles_404_not_found_error`

### 8.3 Integration Tests (Playwright)

**File**: `frontend/tests/e2e/episode-download.spec.ts`

**Test Cases** (10+ tests):

1. **Download Flow Tests**:
   - `test_download_button_visible_on_episode_page`
   - `test_clicking_download_button_downloads_file`
   - `test_download_count_increments_after_download` (requires API mock)
   - `test_download_button_disabled_for_pending_episode`

2. **Error Flow Tests**:
   - `test_rate_limit_error_displays_retry_message`
   - `test_unauthorized_download_shows_error_for_private_podcast`
   - `test_missing_audio_file_shows_error_message`

3. **Mobile Tests**:
   - `test_download_button_accessible_on_mobile_viewport`
   - `test_download_works_on_ios_safari_simulator`
   - `test_touch_target_size_meets_44px_requirement`

### 8.4 Visual Regression Tests (Optional)

**Tool**: Playwright screenshots

**Test Cases**:
- `test_download_button_default_state_screenshot`
- `test_download_button_hover_state_screenshot`
- `test_download_button_loading_state_screenshot`
- `test_download_button_error_state_screenshot`
- `test_download_button_mobile_layout_screenshot`

---

## 9. Security Considerations

### 9.1 XSS Prevention

**Risk**: Episode name used in filename could contain malicious characters.

**Mitigation**:
```typescript
function sanitizeFilename(filename: string): string {
  // Remove path traversal attempts
  return filename
    .replace(/\.\./g, '')
    .replace(/[\/\\]/g, '-')
    .replace(/[^a-zA-Z0-9\-_\.]/g, '_')
    .substring(0, 200); // Limit length
}

const safeFilename = sanitizeFilename(episodeName) + '.mp3';
```

### 9.2 CSRF Prevention

**Approach**: Use authentication token in Authorization header (not cookies).

**Implementation**:
```typescript
const response = await fetch(url, {
  headers: {
    'Authorization': `Bearer ${accessToken}`,
  },
});
```

### 9.3 Rate Limit Display

**Don't expose internal limits** (could aid attackers):
```tsx
// ❌ BAD
<span>You have {remaining} downloads remaining (limit: {limit})</span>

// ✅ GOOD
<span>You have {remaining} downloads remaining today</span>
```

---

## 10. Performance Optimization

### 10.1 Lazy Loading

**Download component only loaded when needed**:
```tsx
const DownloadButton = lazy(() => import('./DownloadButton'));

<Suspense fallback={<Skeleton />}>
  <DownloadButton episodeId={episode.id} />
</Suspense>
```

### 10.2 Download Count Caching

**Cache download count** (doesn't need to be real-time):
```typescript
const { data: episode, isLoading } = useQuery({
  queryKey: ['episode', episodeId],
  queryFn: () => fetchEpisode(episodeId),
  staleTime: 5 * 60 * 1000, // 5 minutes
});
```

### 10.3 Download Button Debouncing

**Prevent rapid clicks**:
```typescript
const debouncedDownload = useMemo(
  () => debounce(downloadEpisode, 1000),
  [episodeId]
);
```

---

## 11. Observability

### 11.1 Frontend Analytics

**Track Events**:
```typescript
analytics.track('episode_download_initiated', {
  episode_id: episodeId,
  podcast_id: podcastId,
  source: 'player_page', // or 'episode_list'
});

analytics.track('episode_download_success', {
  episode_id: episodeId,
  file_size_mb: fileSizeMB,
});

analytics.track('episode_download_failed', {
  episode_id: episodeId,
  error_type: error.type,
  error_message: error.message,
});
```

### 11.2 Error Logging

**Log to Sentry**:
```typescript
Sentry.captureException(error, {
  tags: {
    feature: 'episode_download',
    episode_id: episodeId,
  },
  extra: {
    response_status: response.status,
    headers: response.headers,
  },
});
```

---

## 12. Rollout Plan

### 12.1 Phase 1: MVP Implementation (Part 2)

1. ✅ Create `DownloadButton` component
2. ✅ Integrate into episode player page
3. ✅ Integrate into episode list pages
4. ✅ Implement error handling (429, 403, 404)
5. ✅ Add accessibility features (keyboard, screen reader)
6. ✅ Write unit tests (85%+ coverage)
7. ✅ Write E2E tests (Playwright)
8. ✅ Test on mobile devices (iOS Safari, Chrome Android)
9. ✅ Test accessibility (keyboard, screen reader)

### 12.2 Phase 2: Enhancements (Future)

- Download progress indicator (Fetch API + Blob)
- Downloaded episodes tracking (localStorage)
- Download queue (multiple downloads)
- Download history page
- Bulk download (entire podcast)
- PWA offline support

---

## 13. Rollback Plan

### 13.1 Rollback Triggers

- Download button causing page crashes
- Download errors > 10% of attempts
- Mobile usability issues (touch targets too small)
- Accessibility violations (keyboard navigation broken)

### 13.2 Rollback Procedure

1. **Hide download button**: CSS display:none (quick rollback)
2. **Revert commits**: Git revert (permanent rollback)
3. **Feature flag**: Disable download feature via environment variable
4. **Communication**: Notify users via status page

---

## 14. Success Metrics

### 14.1 Technical Metrics

- ✅ Component test coverage: ≥ 85%
- ✅ E2E test pass rate: 100%
- ✅ Touch target size: ≥ 44x44px (WCAG AA)
- ✅ Color contrast: ≥ 4.5:1 (WCAG AA)
- ✅ Keyboard navigation: 100% functional
- ✅ Screen reader support: 100% compatible

### 14.2 User Metrics (Post-Launch)

- Download button click rate: Track adoption
- Download success rate: Track reliability (target > 95%)
- Download error rate: Track issues (target < 5%)
- Mobile vs desktop download ratio: Track platform usage
- Rate limit hit rate: Track free tier usage

---

## 15. Documentation Updates Required

### 15.1 User-Facing Documentation

**File**: `docs/user-guide.md` (create if doesn't exist)

**Section**: "Downloading Episodes for Offline Listening"
- How to download episodes
- Where downloaded files are saved
- Rate limits (50/day free, 200/day pro)
- Mobile download instructions

### 15.2 Developer Documentation

**File**: `frontend/README.md`

**Section**: Update component list:
- `DownloadButton` component documentation
- `useEpisodeDownload` hook documentation
- Error handling patterns

---

## 16. Alternatives Considered

### 16.1 Alternative: Download to IndexedDB

**Approach**: Store audio in IndexedDB, play from local storage.

**Pros**:
- Control over download process
- Play from local storage (PWA)
- Download progress tracking

**Cons**:
- ❌ Complex implementation
- ❌ Storage quota limits (browser-dependent)
- ❌ Not standard "download to file system"
- ❌ Users can't access files outside browser

**Decision**: Rejected for MVP. Standard browser download simpler and more familiar to users.

### 16.2 Alternative: Service Worker Caching

**Approach**: Use service worker to cache audio files on first play.

**Pros**:
- Automatic caching
- Transparent to user
- PWA offline support

**Cons**:
- ❌ Doesn't give user control
- ❌ Cache eviction unpredictable
- ❌ Not explicit "download" action
- ❌ Requires PWA setup

**Decision**: Rejected for MVP. Explicit download action better UX.

### 16.3 Alternative: Native App Download Manager

**Approach**: Build native iOS/Android apps with native download managers.

**Pros**:
- Better download UX
- Background downloads
- Download notifications

**Cons**:
- ❌ Requires native app development
- ❌ Not web-based
- ❌ Much larger scope
- ❌ Not MVP

**Decision**: Rejected. Web-based download sufficient for MVP.

---

## 17. Related Features

- **F030-Part1**: Backend Download API (dependency)
- **F020**: Complete Phase 2 API Integration (baseline)
- **F024**: Mobile-Responsive Design Validation (mobile testing)
- **F046**: Usage Quota Management (future: download limits tied to subscription)

---

**Document End**
