# F107: Manual Episode Generation Progress Feedback

**Feature ID**: F107
**Type**: Frontend Enhancement
**Workflow**: B (Fast Track)
**Risk Score**: 3 (Low)
**Status**: Design Complete
**Created**: 2026-01-11

---

## 1. Overview

### 1.1 Problem Statement

When users manually trigger episode generation in PodForger, they receive no feedback about the generation progress unless they:
1. Navigate to the episode detail page manually, or
2. Keep refreshing until a "completed" notification appears

This creates a poor user experience as users are left wondering if their action succeeded and when the episode will be ready.

### 1.2 Solution Summary

Implement a **Floating Progress Card** that:
- Appears immediately after manual episode generation trigger
- Persists across page navigation within the dashboard
- Shows real-time progress updates (polls existing `/episodes/{id}/status` API)
- Auto-dismisses after completion with a brief success state
- Survives page refresh via sessionStorage

### 1.3 Scope

**In Scope:**
- React Context for tracking active manual generation
- Floating progress card UI component
- SessionStorage persistence
- Integration with existing `EpisodeGenerateButton`

**Out of Scope:**
- Scheduled episode progress tracking (intentionally excluded per requirements)
- Multiple simultaneous episode tracking
- WebSocket implementation (polling is sufficient)
- Desktop/browser notifications
- Backend changes

---

## 2. Technical Design

### 2.1 Architecture Decision

**Frontend-only implementation** - No backend changes required because:
- `/api/v1/episodes/{id}/status` endpoint already exists with polling support
- Only manual triggers return `episode_id` to frontend (scheduled episodes don't interact with frontend)
- Single episode generation at a time simplifies state management
- Existing `useEpisodeStatus()` hook provides 5-second polling

### 2.2 Component Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        providers.tsx                             │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │              EpisodeGenerationProvider                   │    │
│  │  - activeGeneration: { episodeId, podcastName, ... }    │    │
│  │  - startTracking(episodeId, podcastName, episodeNumber) │    │
│  │  - stopTracking()                                        │    │
│  │  - SessionStorage sync                                   │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Dashboard Layout                               │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │          EpisodeGenerationFloatingCard                   │    │
│  │  - Uses useEpisodeGenerationContext()                    │    │
│  │  - Uses useEpisodeStatus(episodeId) for polling          │    │
│  │  - Fixed position: bottom-right                          │    │
│  │  - States: generating | completed | failed               │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                 EpisodeGenerateButton                            │
│  - On success: calls startTracking(episodeId, ...)              │
└─────────────────────────────────────────────────────────────────┘
```

### 2.3 Data Flow

```
1. User clicks "Generate Now" button
   │
2. EpisodeGenerateButton mutation succeeds (202 response with episode_id)
   │
3. Call startTracking(episodeId, podcastName, episodeNumber)
   │
4. Context updates state + persists to sessionStorage
   │
5. EpisodeGenerationFloatingCard renders (bottom-right)
   │
6. Card uses useEpisodeStatus(episodeId) - polls every 5 seconds
   │
7. Status updates: pending → generating_content → ... → completed
   │
8. On terminal state (completed/failed):
   │  - Show final state UI
   │  - Start 10-second auto-dismiss timer
   │
9. After timer (or user dismiss): call stopTracking()
   │
10. Context clears state + removes from sessionStorage
```

---

## 3. Implementation Details

### 3.1 New Files to Create

#### 3.1.1 EpisodeGenerationContext.tsx

**Location**: `frontend/lib/contexts/EpisodeGenerationContext.tsx`

**Purpose**: React Context to manage active manual episode generation state

**Interface**:
```typescript
interface ActiveGeneration {
  episodeId: number;
  podcastId: number;
  podcastName: string;
  episodeNumber: number;
  startedAt: number; // timestamp for duration tracking
}

interface EpisodeGenerationContextType {
  activeGeneration: ActiveGeneration | null;
  startTracking: (
    episodeId: number,
    podcastId: number,
    podcastName: string,
    episodeNumber: number
  ) => void;
  stopTracking: () => void;
  isTracking: boolean;
}
```

**SessionStorage Key**: `podforger_active_generation`

**Behavior**:
- On mount: Check sessionStorage for existing generation, restore if found
- On startTracking: Save to state + sessionStorage
- On stopTracking: Clear state + sessionStorage
- Handle storage events for cross-tab sync (optional enhancement)

#### 3.1.2 EpisodeGenerationFloatingCard.tsx

**Location**: `frontend/components/episodes/EpisodeGenerationFloatingCard.tsx`

**Purpose**: Floating UI component showing generation progress

**Props**: None (uses context)

**States**:
1. **Hidden**: No active generation (`activeGeneration === null`)
2. **Generating**: Episode in progress (status not terminal)
3. **Completed**: Status === "completed"
4. **Failed**: Status === "failed"

**UI Specifications**:

```
Position: fixed, bottom-right (bottom: 24px, right: 24px)
z-index: 50 (above content, below modals)
Width: 320px (desktop), 280px (mobile)
Shadow: lg
Border-radius: lg
Background: card background with border

┌─────────────────────────────────────────┐
│ Header                              ─ ✕ │
│ 📻 {podcastName}                        │
│ Episode #{episodeNumber}                │
├─────────────────────────────────────────┤
│ Body                                    │
│ {StatusIcon} {statusLabel}              │
│ [████████████░░░░░░░░░░░░] {percent}%   │
│                                         │
│ {timeEstimate}                          │
└─────────────────────────────────────────┘

Collapsed (minimized):
┌──────────────────────────┐
│ 📻 Generating... {percent}% │
└──────────────────────────┘
```

**Completed State**:
```
┌─────────────────────────────────────────┐
│ ✓ Episode Ready!                    ✕   │
│ 📻 {podcastName} #{episodeNumber}       │
├─────────────────────────────────────────┤
│ [View Episode]  [Dismiss]               │
└─────────────────────────────────────────┘
```

**Failed State**:
```
┌─────────────────────────────────────────┐
│ ✗ Generation Failed                 ✕   │
│ 📻 {podcastName} #{episodeNumber}       │
├─────────────────────────────────────────┤
│ [Retry]  [Dismiss]                      │
└─────────────────────────────────────────┘
```

**Animations**:
- Entry: slide-in from right + fade
- Exit: slide-out to right + fade
- Progress bar: smooth transition on percentage changes

**Accessibility**:
- role="status" for screen reader announcements
- aria-live="polite" for status updates
- Keyboard accessible dismiss (Escape key)
- Focus trap when expanded (optional)

### 3.2 Files to Modify

#### 3.2.1 providers.tsx

**Location**: `frontend/app/providers.tsx`

**Change**: Add `EpisodeGenerationProvider` to the provider tree

```typescript
// Add import
import { EpisodeGenerationProvider } from '@/lib/contexts/EpisodeGenerationContext';

// Wrap in provider tree (inside existing providers)
<EpisodeGenerationProvider>
  {children}
</EpisodeGenerationProvider>
```

#### 3.2.2 Dashboard Layout

**Location**: `frontend/app/(dashboard)/layout.tsx`

**Change**: Render `EpisodeGenerationFloatingCard` in dashboard layout

```typescript
// Add import
import { EpisodeGenerationFloatingCard } from '@/components/episodes/EpisodeGenerationFloatingCard';

// Add to layout JSX (at root level, after main content)
<EpisodeGenerationFloatingCard />
```

#### 3.2.3 EpisodeGenerateButton.tsx

**Location**: `frontend/components/episodes/EpisodeGenerateButton.tsx`

**Change**: Call `startTracking` on successful generation

```typescript
// Add import
import { useEpisodeGeneration } from '@/lib/contexts/EpisodeGenerationContext';

// In component
const { startTracking } = useEpisodeGeneration();

// In mutation onSuccess callback
onSuccess: (data) => {
  startTracking(
    data.episode_id,
    podcastId,
    podcastName,
    data.episode_number
  );
  // ... existing success handling
}
```

### 3.3 Reusable Code

The following existing code will be reused:

| Code | Location | Usage |
|------|----------|-------|
| `useEpisodeStatus()` | `frontend/lib/hooks/useEpisodes.ts` | Poll episode status |
| `formatEpisodeStatus()` | `frontend/lib/types/episode.ts` | Human-readable status labels |
| `getEpisodeStatusColor()` | `frontend/lib/types/episode.ts` | Status color mapping |
| `isEpisodeInProgress()` | `frontend/lib/types/episode.ts` | Check if polling needed |
| Status progress mapping | `EpisodeGenerationProgress.tsx` | Percentage calculation |

### 3.4 Status to Progress Mapping

Reuse existing mapping from `EpisodeGenerationProgress.tsx`:

```typescript
const STATUS_PROGRESS: Record<string, number> = {
  pending: 0,
  generating_content: 15,
  generating_topics: 30,
  writing_script: 50,
  generating_audio: 70,
  processing_audio: 85,
  concatenating_audio: 95,
  completed: 100,
  failed: 0,
};
```

---

## 4. Edge Cases & Error Handling

### 4.1 Edge Cases

| Scenario | Handling |
|----------|----------|
| Page refresh during generation | Restore from sessionStorage, resume tracking |
| Browser/tab close | Generation state lost (expected behavior) |
| Episode fails | Show error state with "Retry" button |
| User navigates to episode detail | Card stays visible, can be dismissed |
| User triggers new generation | Replace current tracking (single episode only) |
| Network error during poll | useEpisodeStatus handles retry with backoff |
| Episode already completed on restore | Show completed state briefly, then auto-dismiss |
| Tab visibility change | Polling pauses when tab hidden (existing behavior) |

### 4.2 Error Handling

1. **API Polling Errors**:
   - Handled by existing `useEpisodeStatus` hook
   - 3 retries with exponential backoff
   - On persistent failure: Show error state in card

2. **SessionStorage Errors**:
   - Wrap in try-catch
   - Graceful degradation: Feature works without persistence
   - Log error to console for debugging

3. **Invalid Episode ID on Restore**:
   - If API returns 404, clear tracking
   - Show toast notification: "Episode no longer available"

---

## 5. Testing Requirements

### 5.1 Unit Tests

**File**: `frontend/tests/unit/components/episodes/EpisodeGenerationFloatingCard.test.tsx`

**Test Cases**:

1. **Rendering States**:
   - Does not render when no active generation
   - Renders with podcast name and episode number when tracking
   - Shows correct status label for each status
   - Shows correct progress percentage for each status
   - Shows completed state when status is "completed"
   - Shows failed state when status is "failed"

2. **User Interactions**:
   - Dismiss button calls stopTracking
   - Minimize button toggles collapsed state
   - View Episode button navigates to episode detail
   - Retry button triggers retry mutation (failed state)
   - Escape key dismisses card

3. **Auto-dismiss Behavior**:
   - Auto-dismisses 10 seconds after completion
   - Timer resets if user interacts
   - Timer cancelled if user manually dismisses

**File**: `frontend/tests/unit/lib/contexts/EpisodeGenerationContext.test.tsx`

**Test Cases**:

1. **State Management**:
   - Initial state is null
   - startTracking sets activeGeneration
   - stopTracking clears activeGeneration
   - isTracking reflects state correctly

2. **SessionStorage Persistence**:
   - startTracking saves to sessionStorage
   - stopTracking removes from sessionStorage
   - Context restores from sessionStorage on mount
   - Handles sessionStorage errors gracefully

3. **Provider Behavior**:
   - Children can access context
   - Multiple consumers get same state
   - Updates propagate to all consumers

### 5.2 Integration Tests (E2E)

**File**: `frontend/tests/e2e/specs/episode-generation-progress.spec.ts`

**Test Cases**:

1. **Happy Path - Full Generation Flow**:
   ```
   Given: User is logged in with valid quota
   When: User triggers manual episode generation
   Then: Floating card appears with podcast name
   And: Progress updates as status changes
   And: Card shows "Episode Ready!" when completed
   And: Card auto-dismisses after 10 seconds
   ```

2. **Navigation Persistence**:
   ```
   Given: Episode generation is in progress (card visible)
   When: User navigates to different pages (dashboard, library, settings)
   Then: Floating card remains visible on each page
   And: Progress continues to update
   ```

3. **Page Refresh Persistence**:
   ```
   Given: Episode generation is in progress (card visible)
   When: User refreshes the page
   Then: Floating card reappears with correct state
   And: Polling resumes from current status
   ```

4. **Manual Dismiss**:
   ```
   Given: Floating card is visible
   When: User clicks dismiss button (X)
   Then: Card disappears
   And: sessionStorage is cleared
   ```

5. **Failed Generation**:
   ```
   Given: Episode generation fails
   When: Card updates with failed status
   Then: Card shows error state
   And: Retry button is visible
   When: User clicks Retry
   Then: New generation is triggered
   ```

6. **Completed Navigation**:
   ```
   Given: Episode generation completes
   When: User clicks "View Episode"
   Then: User is navigated to episode detail page
   And: Card is dismissed
   ```

### 5.3 Test Utilities

Create test utilities in `frontend/tests/utils/episode-generation.ts`:

```typescript
// Mock generation context for unit tests
export const mockEpisodeGenerationContext = (overrides?: Partial<EpisodeGenerationContextType>) => ({
  activeGeneration: null,
  startTracking: jest.fn(),
  stopTracking: jest.fn(),
  isTracking: false,
  ...overrides,
});

// Mock active generation data
export const mockActiveGeneration: ActiveGeneration = {
  episodeId: 123,
  podcastId: 456,
  podcastName: 'Test Podcast',
  episodeNumber: 5,
  startedAt: Date.now(),
};
```

---

## 6. UI/UX Specifications

### 6.1 Visual Design

**Colors** (using existing design tokens):
- Background: `bg-card` with `border`
- Progress bar track: `bg-muted`
- Progress bar fill: `bg-primary`
- Success state: `bg-green-500/10` with `text-green-600`
- Error state: `bg-red-500/10` with `text-red-600`

**Typography**:
- Podcast name: `text-sm font-medium`
- Episode number: `text-xs text-muted-foreground`
- Status label: `text-sm`
- Percentage: `text-xs text-muted-foreground`

**Icons** (from Lucide):
- Generating: `Loader2` (animated spin)
- Completed: `CheckCircle`
- Failed: `XCircle`
- Minimize: `Minus`
- Close: `X`
- Podcast: `Radio`

### 6.2 Animations

```css
/* Entry animation */
@keyframes slideInRight {
  from {
    transform: translateX(100%);
    opacity: 0;
  }
  to {
    transform: translateX(0);
    opacity: 1;
  }
}

/* Exit animation */
@keyframes slideOutRight {
  from {
    transform: translateX(0);
    opacity: 1;
  }
  to {
    transform: translateX(100%);
    opacity: 0;
  }
}

/* Progress bar transition */
.progress-bar {
  transition: width 300ms ease-out;
}
```

### 6.3 Responsive Design

**Desktop (≥768px)**:
- Width: 320px
- Position: bottom-right with 24px margin

**Mobile (<768px)**:
- Width: calc(100% - 32px)
- Position: bottom-center with 16px margin
- Collapsed by default, tap to expand

---

## 7. Dependencies

### 7.1 Existing Dependencies (No Changes)

- React 19
- TanStack Query (for useEpisodeStatus)
- Tailwind CSS
- Lucide React (icons)
- shadcn/ui components (Card, Button, Progress)

### 7.2 No New Dependencies Required

This feature uses only existing project dependencies.

---

## 8. Performance Considerations

### 8.1 Polling Efficiency

- Uses existing 5-second polling interval (acceptable for progress updates)
- Polling automatically stops when episode completes/fails
- Polling pauses when tab is hidden (Visibility API)

### 8.2 Re-render Optimization

- Context updates only when generation state changes
- Card component memoized with React.memo
- Progress bar uses CSS transitions (GPU accelerated)

### 8.3 SessionStorage

- Minimal data stored (~100 bytes)
- Sync operations are fast (< 1ms)
- No impact on app performance

---

## 9. Security Considerations

### 9.1 No Security Impact

This feature:
- Uses only existing authenticated API endpoints
- Does not introduce new attack vectors
- Does not handle sensitive data
- SessionStorage scoped to same-origin

---

## 10. Rollback Procedure

### 10.1 Rollback Steps

1. Revert the following files to previous version:
   - `frontend/app/providers.tsx`
   - `frontend/app/(dashboard)/layout.tsx`
   - `frontend/components/episodes/EpisodeGenerateButton.tsx`

2. Delete new files:
   - `frontend/lib/contexts/EpisodeGenerationContext.tsx`
   - `frontend/components/episodes/EpisodeGenerationFloatingCard.tsx`
   - `frontend/tests/unit/components/episodes/EpisodeGenerationFloatingCard.test.tsx`
   - `frontend/tests/unit/lib/contexts/EpisodeGenerationContext.test.tsx`
   - `frontend/tests/e2e/specs/episode-generation-progress.spec.ts`

3. Clear sessionStorage key in browser:
   ```javascript
   sessionStorage.removeItem('podforger_active_generation');
   ```

---

## 11. Definition of Done

### Code Quality
- [ ] All new code follows TypeScript strict mode
- [ ] All new code follows existing project patterns
- [ ] No linting errors (eslint)
- [ ] No type errors (tsc)
- [ ] Components use existing design system tokens

### Testing
- [ ] Unit tests written BEFORE implementation (TDD)
- [ ] Unit test coverage ≥ 85% for new code
- [ ] All unit tests pass
- [ ] E2E tests written and passing
- [ ] Manual testing completed

### Documentation
- [ ] Code comments for complex logic
- [ ] Component props documented with JSDoc
- [ ] Context interface documented

### Functionality
- [ ] Floating card appears on manual generation trigger
- [ ] Progress updates every 5 seconds
- [ ] Card persists across navigation
- [ ] Card restores after page refresh
- [ ] Card auto-dismisses after completion
- [ ] Manual dismiss works
- [ ] Failed state shows retry option
- [ ] Completed state shows view episode link

---

## 12. Appendix

### A. File Locations Summary

| File | Action | Purpose |
|------|--------|---------|
| `frontend/lib/contexts/EpisodeGenerationContext.tsx` | CREATE | Context provider |
| `frontend/components/episodes/EpisodeGenerationFloatingCard.tsx` | CREATE | Floating card UI |
| `frontend/components/episodes/index.ts` | MODIFY | Export new component |
| `frontend/app/providers.tsx` | MODIFY | Add provider |
| `frontend/app/(dashboard)/layout.tsx` | MODIFY | Render card |
| `frontend/components/episodes/EpisodeGenerateButton.tsx` | MODIFY | Trigger tracking |
| `frontend/tests/unit/components/episodes/EpisodeGenerationFloatingCard.test.tsx` | CREATE | Unit tests |
| `frontend/tests/unit/lib/contexts/EpisodeGenerationContext.test.tsx` | CREATE | Context tests |
| `frontend/tests/e2e/specs/episode-generation-progress.spec.ts` | CREATE | E2E tests |

### B. API Endpoint Used

**Existing endpoint - No changes needed**:
```
GET /api/v1/episodes/{episode_id}/status

Response:
{
  "episode_id": number,
  "status": string,
  "total_segments": number,
  "completed_segments": number,
  "progress_percent": number
}
```

---

**Document End**
