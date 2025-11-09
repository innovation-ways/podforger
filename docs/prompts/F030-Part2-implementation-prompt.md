# Implementation Prompt: F030-Part2 - Frontend Download UI

**Feature**: Frontend Download UI - Episode Offline Download
**Design Document**: `docs/design/F030-Part2-Frontend-Download-UI.md`
**Assigned To**: AI Developer Agent
**Estimated Effort**: 1-2 days
**Target Coverage**: 85%+

---

## Instructions for AI Developer Agent

You are implementing the frontend UI for episode downloads. Read the design document completely before starting implementation.

### Critical Requirements

1. **TDD MANDATORY**: Write tests BEFORE implementation (RED-GREEN-REFACTOR)
2. **Complete Implementation**: No TODOs, no placeholders, no stub functions
3. **Accessibility First**: Keyboard navigation, screen reader support, WCAG 2.1 AA compliance
4. **Mobile-First**: 44x44px touch targets, responsive design, tested on mobile devices
5. **85%+ Test Coverage**: Unit tests, integration tests, E2E tests
6. **Follow PodForger Guidelines**: See `CLAUDE.md`, `docs/AI_DEVELOPMENT_GUIDELINE.md`

---

## Implementation Checklist

### Phase 1: Download Button Component

- [ ] Create `frontend/components/episodes/DownloadButton.tsx`
  - [ ] Props: `episodeId`, `episodeName`, `audioUrl`, `downloadCount`, `variant`, `size`
  - [ ] Visual states: default, hover, loading, success, error, disabled
  - [ ] Accessibility: aria-label, role, tabIndex, keyboard navigation
  - [ ] Mobile-responsive: 44x44px touch target
  - [ ] Error handling: 429, 403, 404 errors

- [ ] Create `frontend/hooks/useEpisodeDownload.ts`
  - [ ] State: `isDownloading`, `error`, `progress` (optional)
  - [ ] Function: `downloadEpisode(episodeId, episodeName)`
  - [ ] API call: `GET /api/v1/episodes/{episode_id}/download`
  - [ ] Error handling: rate limit, unauthorized, not found
  - [ ] Blob download: `URL.createObjectURL()`, trigger download

### Phase 2: Episode Player Integration

- [ ] Update `frontend/app/episodes/[id]/page.tsx`
  - [ ] Import `DownloadButton` component
  - [ ] Place download button in action bar (below metadata)
  - [ ] Display download count (if > 0)
  - [ ] Mobile layout: stack buttons vertically
  - [ ] Desktop layout: buttons horizontal

### Phase 3: Episode List Integration

- [ ] Update `frontend/app/podcasts/[id]/episodes/page.tsx`
  - [ ] Add icon-only download button to episode list items
  - [ ] Tooltip: "Download"
  - [ ] Position: right side of list item
  - [ ] Mobile: maintain 44x44px touch target

### Phase 4: Error Handling UI

- [ ] Create error alert components
  - [ ] Rate limit error (429): "Try again in X minutes"
  - [ ] Unauthorized error (403): "Private podcast, owner only"
  - [ ] File not found error (404): "Episode not ready"
  - [ ] Generic error: "Download failed, try again"

- [ ] Display errors inline or modal (design choice)
- [ ] Error messages dismissible
- [ ] Error messages accessible (aria-live, role="alert")

### Phase 5: Unit Tests (RED-GREEN-REFACTOR)

Write tests in this order (test FIRST, then implement):

#### File: `frontend/components/episodes/__tests__/DownloadButton.test.tsx`

1. **Rendering Tests** (write these tests FIRST):
   - [ ] `test_download_button_renders_with_icon`
   - [ ] `test_download_button_renders_with_text_on_desktop`
   - [ ] `test_download_button_icon_only_on_mobile`
   - [ ] `test_download_button_disabled_when_no_audio_url`

2. **Interaction Tests**:
   - [ ] `test_clicking_download_button_triggers_download`
   - [ ] `test_download_button_shows_loading_state`
   - [ ] `test_download_button_shows_success_state`
   - [ ] `test_download_button_shows_error_state`

3. **Error Handling Tests**:
   - [ ] `test_rate_limit_error_displays_message`
   - [ ] `test_unauthorized_error_displays_message`
   - [ ] `test_file_not_found_error_displays_message`

4. **Accessibility Tests**:
   - [ ] `test_download_button_has_accessible_label`
   - [ ] `test_download_button_focusable_by_keyboard`
   - [ ] `test_enter_key_triggers_download`
   - [ ] `test_loading_state_announced_to_screen_reader`
   - [ ] `test_error_message_announced_to_screen_reader`

#### File: `frontend/hooks/__tests__/useEpisodeDownload.test.ts`

- [ ] `test_initial_state_is_not_downloading`
- [ ] `test_download_sets_is_downloading_to_true`
- [ ] `test_successful_download_sets_is_downloading_to_false`
- [ ] `test_failed_download_sets_error_message`
- [ ] `test_download_calls_api_with_correct_episode_id`
- [ ] `test_download_handles_429_rate_limit_error`
- [ ] `test_download_handles_403_unauthorized_error`
- [ ] `test_download_handles_404_not_found_error`

### Phase 6: E2E Tests (Playwright)

#### File: `frontend/tests/e2e/episode-download.spec.ts`

1. **Download Flow Tests**:
   - [ ] `test_download_button_visible_on_episode_page`
   - [ ] `test_clicking_download_button_downloads_file`
   - [ ] `test_download_button_disabled_for_pending_episode`

2. **Error Flow Tests**:
   - [ ] `test_rate_limit_error_displays_retry_message`
   - [ ] `test_unauthorized_download_shows_error_for_private_podcast`
   - [ ] `test_missing_audio_file_shows_error_message`

3. **Mobile Tests**:
   - [ ] `test_download_button_accessible_on_mobile_viewport`
   - [ ] `test_touch_target_size_meets_44px_requirement`

### Phase 7: Accessibility Testing

- [ ] Run axe DevTools accessibility scan
- [ ] Test keyboard navigation (Tab, Enter, Space)
- [ ] Test screen reader (VoiceOver on Mac, NVDA on Windows)
- [ ] Verify WCAG 2.1 AA compliance:
  - [ ] Color contrast ≥ 4.5:1
  - [ ] Touch targets ≥ 44x44px
  - [ ] Focus indicators visible
  - [ ] Accessible names present

### Phase 8: Mobile Testing

- [ ] Test on iPhone SE (320px viewport)
- [ ] Test on iPhone 13 (390px viewport)
- [ ] Test on iPad (768px viewport)
- [ ] Test on Android Chrome (393px viewport)
- [ ] Verify downloads work on iOS Safari
- [ ] Verify touch targets ≥ 44x44px

### Phase 9: Documentation Updates

- [ ] Create `docs/user-guide.md` (user-facing)
  - [ ] Section: "Downloading Episodes for Offline Listening"
  - [ ] How to download episodes
  - [ ] Rate limits documentation
  - [ ] Mobile download instructions
- [ ] Update `frontend/README.md` (developer-facing)
  - [ ] Document `DownloadButton` component
  - [ ] Document `useEpisodeDownload` hook
  - [ ] Example usage

### Phase 10: Final Validation

- [ ] Run all tests: `npm test`
- [ ] Verify coverage ≥ 85%: `npm run test:coverage`
- [ ] Run E2E tests: `npm run test:e2e`
- [ ] Run linting: `npm run lint`
- [ ] Run type checking: `npm run type-check`
- [ ] Test manually in browser (Chrome, Firefox, Safari)
- [ ] Test on real mobile devices
- [ ] Check accessibility with axe DevTools

---

## Pain Points to Avoid

### ❌ Pitfall 1: Tests Written After Implementation

**WRONG**:
```tsx
// Writing implementation first
export function DownloadButton({ episodeId }: Props) {
  // ... implementation ...
  return <button onClick={download}>Download</button>;
}

// Then writing tests
test('download button works', () => {
  // ... tests ...
});
```

**CORRECT**:
```tsx
// 🔴 RED: Write test first
test('clicking download button triggers download', async () => {
  render(<DownloadButton episodeId={1} episodeName="Test" />);
  const button = screen.getByRole('button', { name: /download/i });
  await userEvent.click(button);
  expect(mockDownloadAPI).toHaveBeenCalledWith(1);
  // Test fails - component doesn't exist yet
});

// 🟢 GREEN: Minimal implementation
export function DownloadButton({ episodeId }: Props) {
  return (
    <button onClick={() => downloadAPI(episodeId)}>
      Download
    </button>
  );
  // Test passes
}

// 🔵 REFACTOR: Full implementation
export function DownloadButton({ episodeId, episodeName }: Props) {
  const { downloadEpisode, isDownloading, error } = useEpisodeDownload(episodeId, episodeName);

  return (
    <button
      onClick={downloadEpisode}
      disabled={isDownloading}
      aria-label={`Download episode ${episodeName}`}
    >
      {isDownloading ? 'Downloading...' : 'Download'}
    </button>
  );
}
```

### ❌ Pitfall 2: Missing Accessibility

**WRONG**:
```tsx
// ❌ No accessible label, no keyboard support
<button onClick={download}>
  <DownloadIcon />
</button>
```

**CORRECT**:
```tsx
// ✅ Accessible label, keyboard support, screen reader friendly
<button
  onClick={download}
  aria-label={`Download episode ${episodeName} for offline listening`}
  tabIndex={0}
  className="focus:ring-2 focus:ring-primary"
>
  <DownloadIcon aria-hidden="true" />
  <span className="sr-only">Download episode</span>
</button>
```

### ❌ Pitfall 3: Touch Targets Too Small (Mobile)

**WRONG**:
```tsx
// ❌ Icon only, no padding, < 44px
<button className="p-1">
  <DownloadIcon className="w-4 h-4" />
</button>
```

**CORRECT**:
```tsx
// ✅ Minimum 44x44px touch target
<button className="min-w-[44px] min-h-[44px] flex items-center justify-center">
  <DownloadIcon className="w-5 h-5" />
</button>
```

### ❌ Pitfall 4: XSS in Filename

**WRONG**:
```tsx
// ❌ Unsafe filename, could contain path traversal
const filename = `${episodeName}.mp3`;
```

**CORRECT**:
```tsx
// ✅ Sanitize filename
function sanitizeFilename(name: string): string {
  return name
    .replace(/\.\./g, '')
    .replace(/[\/\\]/g, '-')
    .replace(/[^a-zA-Z0-9\-_\.]/g, '_')
    .substring(0, 200);
}

const filename = `${sanitizeFilename(episodeName)}.mp3`;
```

---

## Code Style Guidelines

### React Component Style

```tsx
import { useState } from 'react';
import { DownloadIcon } from '@heroicons/react/24/outline';
import { Button } from '@/components/ui/button';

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

export function DownloadButton({
  episodeId,
  episodeName,
  audioUrl,
  downloadCount = 0,
  variant = 'primary',
  size = 'md',
  showDownloadCount = false,
  className,
}: DownloadButtonProps) {
  const { downloadEpisode, isDownloading, error } = useEpisodeDownload(
    episodeId,
    episodeName
  );

  return (
    <div className={className}>
      <Button
        onClick={downloadEpisode}
        disabled={!audioUrl || isDownloading}
        variant={variant}
        size={size}
        aria-label={`Download episode ${episodeName} for offline listening`}
        className="min-w-[44px] min-h-[44px]"
      >
        {isDownloading ? (
          <SpinnerIcon className="animate-spin" aria-hidden="true" />
        ) : (
          <DownloadIcon aria-hidden="true" />
        )}
        <span className={variant === 'icon-only' ? 'sr-only' : 'ml-2'}>
          Download
        </span>
      </Button>

      {error && (
        <div role="alert" aria-live="assertive" className="mt-2 text-red-600">
          {error}
        </div>
      )}

      {showDownloadCount && downloadCount > 0 && (
        <p className="text-sm text-gray-600 mt-1">
          Downloaded {downloadCount} times
        </p>
      )}
    </div>
  );
}
```

### Custom Hook Style

```tsx
import { useState } from 'react';

interface DownloadState {
  isDownloading: boolean;
  error: string | null;
  progress?: number;
}

export function useEpisodeDownload(episodeId: number, episodeName: string) {
  const [state, setState] = useState<DownloadState>({
    isDownloading: false,
    error: null,
  });

  const downloadEpisode = async () => {
    setState({ isDownloading: true, error: null });

    try {
      const response = await fetch(
        `/api/v1/episodes/${episodeId}/download`,
        {
          headers: {
            Authorization: `Bearer ${getAccessToken()}`,
          },
        }
      );

      if (!response.ok) {
        if (response.status === 429) {
          throw new Error('Rate limit exceeded. Try again later.');
        } else if (response.status === 403) {
          throw new Error('You do not have permission to download this episode.');
        } else if (response.status === 404) {
          throw new Error('Audio file not found. Episode may not be ready.');
        } else {
          throw new Error('Download failed. Please try again.');
        }
      }

      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${sanitizeFilename(episodeName)}.mp3`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);

      setState({ isDownloading: false, error: null });
    } catch (error) {
      setState({
        isDownloading: false,
        error: error instanceof Error ? error.message : 'Download failed',
      });
    }
  };

  return { ...state, downloadEpisode };
}

function sanitizeFilename(name: string): string {
  return name
    .replace(/\.\./g, '')
    .replace(/[\/\\]/g, '-')
    .replace(/[^a-zA-Z0-9\-_\.]/g, '_')
    .substring(0, 200);
}
```

---

## Testing Best Practices

### Unit Test Example (React Testing Library)

```tsx
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { DownloadButton } from '../DownloadButton';

describe('DownloadButton', () => {
  it('renders download button with accessible label', () => {
    render(
      <DownloadButton
        episodeId={1}
        episodeName="Test Episode"
        audioUrl="/audio/episode-1.mp3"
      />
    );

    const button = screen.getByRole('button', {
      name: /download episode test episode/i,
    });

    expect(button).toBeInTheDocument();
    expect(button).not.toBeDisabled();
  });

  it('triggers download when clicked', async () => {
    const user = userEvent.setup();
    const mockFetch = vi.spyOn(global, 'fetch').mockResolvedValue({
      ok: true,
      blob: async () => new Blob(['audio data']),
    } as Response);

    render(
      <DownloadButton
        episodeId={1}
        episodeName="Test Episode"
        audioUrl="/audio/episode-1.mp3"
      />
    );

    const button = screen.getByRole('button', { name: /download/i });
    await user.click(button);

    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledWith(
        '/api/v1/episodes/1/download',
        expect.objectContaining({
          headers: expect.objectContaining({
            Authorization: expect.stringContaining('Bearer'),
          }),
        })
      );
    });

    mockFetch.mockRestore();
  });

  it('displays error message when download fails', async () => {
    const user = userEvent.setup();
    const mockFetch = vi.spyOn(global, 'fetch').mockResolvedValue({
      ok: false,
      status: 429,
    } as Response);

    render(
      <DownloadButton
        episodeId={1}
        episodeName="Test Episode"
        audioUrl="/audio/episode-1.mp3"
      />
    );

    const button = screen.getByRole('button', { name: /download/i });
    await user.click(button);

    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent(/rate limit exceeded/i);

    mockFetch.mockRestore();
  });
});
```

### E2E Test Example (Playwright)

```typescript
import { test, expect } from '@playwright/test';

test.describe('Episode Download', () => {
  test('download button is visible on episode page', async ({ page }) => {
    await page.goto('/episodes/1');

    const downloadButton = page.getByRole('button', { name: /download/i });
    await expect(downloadButton).toBeVisible();
  });

  test('clicking download button initiates file download', async ({ page }) => {
    await page.goto('/episodes/1');

    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: /download/i }).click();

    const download = await downloadPromise;
    expect(download.suggestedFilename()).toMatch(/\.mp3$/);
  });

  test('download button has correct touch target size on mobile', async ({
    page,
  }) => {
    await page.setViewportSize({ width: 375, height: 667 }); // iPhone SE
    await page.goto('/episodes/1');

    const downloadButton = page.getByRole('button', { name: /download/i });
    const box = await downloadButton.boundingBox();

    expect(box?.width).toBeGreaterThanOrEqual(44);
    expect(box?.height).toBeGreaterThanOrEqual(44);
  });
});
```

---

## Success Criteria for Completion

Before marking this task complete, verify:

✅ All tests pass (100% pass rate)
✅ Test coverage ≥ 85%
✅ No linting errors (`npm run lint`)
✅ No type errors (`npm run type-check`)
✅ Download works manually (test in browser)
✅ Mobile responsive (tested on iPhone/Android)
✅ Accessibility verified (keyboard, screen reader, axe DevTools)
✅ Touch targets ≥ 44x44px (measured)
✅ Color contrast ≥ 4.5:1 (verified)
✅ Documentation updated (`docs/user-guide.md`, `frontend/README.md`)
✅ No TODOs in code
✅ No placeholder functions

---

## Implementation Report Template

After completing implementation, generate report in `docs/reports/F030-Part2-implementation-report.md`:

```markdown
# Implementation Report: F030-Part2 - Frontend Download UI

**Implemented By**: AI Developer Agent
**Date**: YYYY-MM-DD
**Status**: Complete

## Summary

[Brief summary of implementation]

## Files Created

- `frontend/components/episodes/DownloadButton.tsx`
- `frontend/hooks/useEpisodeDownload.ts`
- `frontend/components/episodes/__tests__/DownloadButton.test.tsx` (15 tests)
- `frontend/hooks/__tests__/useEpisodeDownload.test.ts` (8 tests)
- `frontend/tests/e2e/episode-download.spec.ts` (8 tests)
- `docs/user-guide.md`

## Files Modified

- `frontend/app/episodes/[id]/page.tsx` (added download button)
- `frontend/app/podcasts/[id]/episodes/page.tsx` (added download links)
- `frontend/README.md` (documented components)

## Test Coverage

- Total tests: 31
- Unit tests: 23
- E2E tests: 8
- Coverage: XX%
- All tests passing: ✅

## Accessibility Verification

- Keyboard navigation: ✅
- Screen reader support: ✅
- WCAG 2.1 AA compliance: ✅
- Touch targets ≥ 44px: ✅
- Color contrast ≥ 4.5:1: ✅

## Mobile Testing

- iPhone SE (320px): ✅
- iPhone 13 (390px): ✅
- iPad (768px): ✅
- Android Chrome (393px): ✅
- iOS Safari downloads: ✅

## Decisions Made

[Document any implementation decisions made]

## Blockers Encountered

[None / List any blockers]

## Ready for Code Review

✅ Yes
```

---

**Good luck! Remember: TDD, Accessibility First, Mobile-Responsive.**
