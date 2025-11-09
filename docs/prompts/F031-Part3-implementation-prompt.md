# Implementation Prompt: F031-Part3 - Playback History Frontend Integration

**Feature ID**: F031-Part3
**Design Document**: `docs/design/F031-Part3-Frontend-Integration.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

You are implementing **F031-Part3: Playback History and Resume - Frontend Integration**. This is the final part of the playback tracking feature that delivers the user-facing experience.

**Your Goal**: Create React components that provide seamless playback resume and listening history, matching the UX quality of Spotify/YouTube.

---

## Prerequisites

**CRITICAL**: Before starting, verify Parts 1 & 2 are complete:

```bash
# Part 1: Check database tables exist
psql -d podforger -c "\dt playback_*"
# Should show: playback_history, playback_progress

# Part 2: Check API endpoints exist
rg "@router\.(post|get|patch|delete)" backend/app/api/v1/playback.py
# Should show: 8 endpoint decorators

# If either fails, STOP - complete Parts 1 & 2 first
```

---

## What You're Building

### Component 1: Enhanced Audio Player ⭐ CRITICAL
**File**: `frontend/components/episodes/EpisodeAudioPlayer.tsx`

**Current State**: Basic player with play/pause/seek
**New Features**:
1. **Auto-resume**: Fetch saved position, show "Resume from X:XX" prompt
2. **Progress tracking**: Save position every 30s while playing
3. **Auto-complete**: Mark as completed at 95% completion

### Component 2: Listening History Page 📜
**File**: `frontend/app/(dashboard)/history/page.tsx`

**Features**:
- Paginated list of episodes user has played
- Filters: Show/hide completed, filter by podcast
- Actions: Play, Mark complete, Toggle favorite, Restart
- Responsive design (mobile/tablet/desktop)

### Component 3: Continue Listening Widget 🎧
**File**: `frontend/components/dashboard/ContinueListeningSection.tsx`

**Features**:
- Show 3-5 recent incomplete episodes on dashboard
- Display progress bars with resume position
- Click to navigate and auto-resume
- "View all" link to history page

### Component 4: API Client Layer 🔌
**File**: `frontend/lib/api/playback.ts`

**Functions**:
- `recordProgress()` - POST /progress
- `getResumePosition()` - GET /progress/{id}
- `deleteProgress()` - DELETE /progress/{id}
- `getHistory()` - GET /history
- `markAsCompleted()` - PATCH /history/{id}/complete
- `toggleFavorite()` - PATCH /history/{id}/favorite
- `getContinueListening()` - GET /continue-listening
- `getStats()` - GET /stats

---

## Implementation Workflow

### Phase 1: API Client Layer (Foundation)

**Step 1**: Create API client file
```bash
touch frontend/lib/api/playback.ts
```

**Step 2**: Implement API functions (see design doc Section 8.2)
```typescript
// Copy code from design doc Section 8.2
// ALL API calls must include JWT token:
// Authorization: `Bearer ${getAccessToken()}`
```

**Step 3**: Write API client tests (optional but recommended)
```bash
touch frontend/lib/api/__tests__/playback.test.ts
```

### Phase 2: Audio Player Enhancement ⭐ CRITICAL

**Step 1**: Read existing audio player
```bash
# Understand current implementation
cat frontend/components/episodes/EpisodeAudioPlayer.tsx
cat frontend/lib/hooks/useAudioPlayer.ts
```

**Step 2**: 🔴 RED - Write tests FIRST
```bash
# Create test file
touch frontend/components/episodes/__tests__/EpisodeAudioPlayer.test.tsx

# Write tests (see design doc Section 5.1):
- test_fetches_resume_position_on_mount
- test_shows_resume_prompt_when_progress_exists
- test_resumes_from_saved_position_on_Resume_click
- test_saves_progress_every_30_seconds_while_playing
- test_marks_completed_at_95_percent
```

**Step 3**: 🟢 GREEN - Implement features

**Feature 1: Auto-Resume** (design doc Section 4.1, Change 1)
```typescript
// Add to component:
const [resumePosition, setResumePosition] = useState<number | null>(null);
const [showResumePrompt, setShowResumePrompt] = useState(false);

useEffect(() => {
  async function fetchResumePosition() {
    const progress = await getResumePosition(episodeId);
    if (progress) {
      setResumePosition(progress.currentPositionSeconds);
      setShowResumePrompt(true);
    }
  }
  fetchResumePosition();
}, [episodeId]);

// Add UI:
{showResumePrompt && (
  <div className="flex gap-2">
    <Button onClick={() => { seek(resumePosition); play(); }}>
      Resume from {formatTime(resumePosition)}
    </Button>
    <Button onClick={() => { seek(0); play(); }}>
      Restart
    </Button>
  </div>
)}
```

**Feature 2: Progress Tracking** (design doc Section 4.1, Change 2)
```typescript
// Add interval for progress tracking:
useEffect(() => {
  if (!isPlaying) return;

  const interval = setInterval(async () => {
    await recordProgress({
      episodeId,
      currentPositionSeconds: Math.floor(currentTime),
      episodeDurationSeconds: Math.floor(duration),
      completionPercentage: Math.floor((currentTime / duration) * 100),
      listenTimeSeconds: 30,
      device: 'web'
    });
  }, 30000); // 30 seconds

  return () => clearInterval(interval);
}, [isPlaying, currentTime, duration]);

// Save on pause:
const handlePause = async () => {
  await saveProgress();
  pause();
};

// Save on unmount:
useEffect(() => {
  return () => {
    if (currentTime > 0) {
      saveProgress();
    }
  };
}, []);
```

**Feature 3: Auto-Complete** (design doc Section 4.1, Change 3)
```typescript
const [hasMarkedComplete, setHasMarkedComplete] = useState(false);

useEffect(() => {
  const completionRatio = currentTime / duration;

  if (completionRatio >= 0.95 && !hasMarkedComplete) {
    markAsCompleted(episodeId);
    deleteProgress(episodeId);
    setHasMarkedComplete(true);
    toast.success('Episode completed!');
  }
}, [currentTime, duration, hasMarkedComplete]);
```

**Step 4**: 🔵 REFACTOR - Run tests, verify all pass

### Phase 3: History Page

**Step 1**: Create page structure
```bash
mkdir -p frontend/app/\(dashboard\)/history
touch frontend/app/\(dashboard\)/history/page.tsx
```

**Step 2**: Create components
```bash
mkdir -p frontend/components/history
touch frontend/components/history/HistoryEpisodeCard.tsx
touch frontend/components/history/HistoryFilters.tsx
touch frontend/components/history/__tests__/HistoryEpisodeCard.test.tsx
```

**Step 3**: 🔴 RED - Write component tests
```typescript
// Test HistoryEpisodeCard:
- renders episode metadata
- shows completion percentage
- calls markAsCompleted API on Complete button
- calls toggleFavorite API on Favorite button
- shows confirmation before restart
```

**Step 4**: 🟢 GREEN - Implement components (see design doc Section 4.2)
```typescript
// HistoryPage structure:
export default function HistoryPage() {
  const [history, setHistory] = useState([]);
  const [page, setPage] = useState(1);
  const [includeCompleted, setIncludeCompleted] = useState(true);

  useEffect(() => {
    fetchHistory();
  }, [page, includeCompleted]);

  async function fetchHistory() {
    const data = await getHistory({
      limit: 20,
      offset: (page - 1) * 20,
      includeCompleted
    });
    setHistory(data.history);
  }

  return (
    <div className="container py-8">
      <h1>Listening History</h1>
      <HistoryFilters ... />
      <div className="space-y-4">
        {history.map(item => (
          <HistoryEpisodeCard key={item.historyId} {...item} />
        ))}
      </div>
      <Pagination ... />
    </div>
  );
}
```

**Step 5**: 🔵 REFACTOR - Test, verify responsive design

### Phase 4: Continue Listening Widget

**Step 1**: Create component
```bash
touch frontend/components/dashboard/ContinueListeningSection.tsx
touch frontend/components/dashboard/ContinueListeningCard.tsx
touch frontend/components/dashboard/__tests__/ContinueListeningSection.test.tsx
```

**Step 2**: 🔴 RED - Write tests
```typescript
// Test ContinueListeningSection:
- fetches continue listening data on mount
- displays episode cards with resume position
- hides when no episodes
- limits to 5 episodes
```

**Step 3**: 🟢 GREEN - Implement (see design doc Section 4.3)
```typescript
export function ContinueListeningSection() {
  const { data } = useSWR('/api/v1/playback/continue-listening?limit=5', fetcher);

  if (!data || data.episodes.length === 0) return null;

  return (
    <section className="mb-8">
      <div className="flex justify-between items-center mb-4">
        <h2>Continue Listening</h2>
        <Link href="/dashboard/history">View All</Link>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-5 gap-4">
        {data.episodes.map(ep => (
          <ContinueListeningCard key={ep.episodeId} episode={ep} />
        ))}
      </div>
    </section>
  );
}
```

**Step 4**: Integrate into dashboard
```typescript
// frontend/app/(dashboard)/dashboard/page.tsx
import { ContinueListeningSection } from '@/components/dashboard/ContinueListeningSection';

export default function DashboardPage() {
  return (
    <div>
      {/* Existing dashboard content */}
      <ContinueListeningSection />
      {/* Rest of dashboard */}
    </div>
  );
}
```

### Phase 5: E2E Tests (Playwright)

**Step 1**: Create E2E test file
```bash
touch frontend/tests/e2e/playback-history.spec.ts
```

**Step 2**: Write E2E tests (see design doc Section 5.3)
```typescript
// Priority E2E flows:
1. Auto-resume flow
2. Progress tracking flow
3. History page flow
4. Continue listening widget flow
5. Mark as completed flow
```

**Step 3**: Run E2E tests
```bash
npm run test:e2e
```

---

## Critical Requirements Checklist

**Before committing, verify ALL items**:

### API Integration ✅
- [ ] All API calls include JWT token (Authorization header)
- [ ] API client handles 404 gracefully (getResumePosition returns null)
- [ ] API client handles network errors (try/catch)
- [ ] No hardcoded API keys or tokens

### Audio Player ✅
- [ ] Auto-resume fetches saved position on mount
- [ ] Resume prompt shows when progress exists
- [ ] Progress saves every 30s while playing
- [ ] Progress saves on pause
- [ ] Progress saves on unmount
- [ ] Episode marks as completed at 95%
- [ ] Toast notification on completion
- [ ] Saved progress deleted after completion

### History Page ✅
- [ ] Pagination works (limit 20 per page)
- [ ] Filters work (completed/incomplete, by podcast)
- [ ] Mark complete action works
- [ ] Toggle favorite action works
- [ ] Restart shows confirmation dialog
- [ ] Restart deletes saved progress
- [ ] Responsive design (mobile/tablet/desktop)

### Continue Listening Widget ✅
- [ ] Widget displays on dashboard
- [ ] Shows 3-5 recent incomplete episodes
- [ ] Click navigates to episode page
- [ ] Progress bars show accurate completion
- [ ] "View all" link goes to history page
- [ ] Hides when no episodes to continue

### Testing ✅
- [ ] Component tests pass (20+ tests)
- [ ] E2E tests pass (15+ tests)
- [ ] Accessibility tests pass (WCAG 2.1 AA)
- [ ] No console errors or warnings
- [ ] Test coverage ≥ 85%

### Code Quality ✅
- [ ] TypeScript types correct (no `any`)
- [ ] No linting errors (`npm run lint`)
- [ ] No type errors (`npm run type-check`)
- [ ] JSDoc comments on component props
- [ ] Clear variable names
- [ ] No TODO comments

### Performance ✅
- [ ] Dashboard loads < 1s
- [ ] History page loads < 2s
- [ ] Audio player loads < 500ms
- [ ] Images optimized (Next.js Image component)
- [ ] SWR caching used for widget

### Accessibility ✅
- [ ] Keyboard navigation works (Tab, Enter, Arrow keys)
- [ ] ARIA labels on interactive elements
- [ ] Screen reader announces playback state
- [ ] Focus indicators visible
- [ ] Color contrast meets WCAG 2.1 AA (4.5:1)

---

## Common Pitfalls to Avoid

**❌ DON'T**:
- ❌ Skip JWT token in API calls
- ❌ Use `any` types in TypeScript
- ❌ Hardcode episode IDs or user IDs
- ❌ Skip error handling (try/catch)
- ❌ Block playback on progress save failure
- ❌ Save progress more frequently than 30s (rate limit)
- ❌ Skip tests
- ❌ Use dangerouslySetInnerHTML

**✅ DO**:
- ✅ Use TypeScript strict mode
- ✅ Add loading states for async operations
- ✅ Show toast notifications for user actions
- ✅ Test on mobile devices
- ✅ Use React Query or SWR for caching
- ✅ Lazy load history page
- ✅ Virtualize long lists (react-window)

---

## Testing Commands

```bash
# Component tests
npm run test

# Component tests with coverage
npm run test:coverage

# E2E tests
npm run test:e2e

# Accessibility tests
npm run test:a11y

# Linting
npm run lint

# Type checking
npm run type-check

# Build (verify no errors)
npm run build
```

---

## Success Criteria

**ALL must be true**:
- ✅ Audio player auto-resumes from saved position
- ✅ Progress saves every 30s while playing
- ✅ Episode marks as completed at 95%
- ✅ History page displays episodes with pagination
- ✅ History page filters work
- ✅ Continue listening widget displays on dashboard
- ✅ All component tests pass (20+ tests, 100% pass rate)
- ✅ All E2E tests pass (15+ tests, 100% pass rate)
- ✅ Test coverage ≥ 85%
- ✅ No linting or type errors
- ✅ Accessibility tests pass (WCAG 2.1 AA)
- ✅ Dashboard loads < 1s
- ✅ Works on Chrome, Firefox, Safari
- ✅ Responsive design works on mobile

---

## Deliverables

After completing implementation, generate report:

**File**: `docs/reports/F031-Part3-implementation-report.md`

**Report must include**:
- Summary of what was implemented
- List of files created/modified
- Test results (component tests, E2E tests, accessibility)
- Performance metrics (dashboard load time, etc.)
- Screenshots of UI components
- Known issues or limitations (if any)
- Next steps (code review)

---

## Getting Help

**If stuck**:
1. Re-read design document Section 4 (Frontend Changes)
2. Check existing components for patterns (`EpisodeAudioPlayer.tsx`)
3. Review Part 2 API documentation (`docs/api-design.md`)
4. Run tests to identify issues

**Common issues**:
- **Resume position not working**: Check JWT token in API call
- **Progress not saving**: Check 30s interval is active
- **History page empty**: Verify API endpoint returns data
- **Widget not showing**: Check if user has incomplete episodes

---

## Ready to Start?

1. Read design document completely: `docs/design/F031-Part3-Frontend-Integration.md`
2. Verify Parts 1 & 2 are complete (run commands above)
3. Start with Phase 1 (API Client Layer)
4. Follow TDD workflow (tests first!)
5. Generate implementation report when done

**Good luck! 🚀**
