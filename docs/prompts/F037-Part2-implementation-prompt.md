# Implementation Prompt: F037-Part2 - Episode Likes/Reactions (Frontend)

**Feature ID**: F037-Part2
**Design Document**: `docs/design/F037-Part2-Frontend-Integration.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09
**Dependencies**: F037-Part1 (Backend + API) MUST BE COMPLETE

---

## Mission

You are an **AI Developer Agent** tasked with implementing the frontend UI for episode likes/reactions for PodForger.

**Feature**: Episode Likes/Reactions - Frontend Integration
**Design Document**: `docs/design/F037-Part2-Frontend-Integration.md`

Your mission is to implement this feature following **Test-Driven Validation (TDV)** approach with comprehensive component and E2E testing.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F037-Part2-Frontend-Integration.md`

**Required Reading**:
- [x] Design document `docs/design/F037-Part2-Frontend-Integration.md` (every section)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [x] `docs/api-design.md` (API endpoint specifications)

**Verify Understanding**:
- **Goal**: Enable users to like/unlike episodes via UI, view liked episodes, browse popular episodes
- **Modules Affected**: Frontend (React components, TanStack Query, pages, tests)
- **Components to Build**: LikeButton, LikeCount, LikedEpisodesPage, PopularEpisodesSection
- **Testing Approach**: Component tests (React Testing Library), E2E tests (Playwright)
- **Success Criteria**: All user interactions tested, accessible, mobile responsive, instant feedback

---

### 2. Test-Driven Validation (TDV) - MANDATORY

For **frontend features**, follow **Test-Driven Validation (TDV)**:

**TDV Cycle**:
1. **DEFINE**: Write test cases defining expected behavior
2. **BUILD**: Implement UI component
3. **VALIDATE**: Run tests to verify behavior
4. **REFACTOR**: Improve code quality while tests pass

This is similar to TDD but adapted for UI development where visual validation is important.

#### Example TDV Flow

**DEFINE Phase**:
```typescript
// LikeButton.test.tsx
describe('LikeButton', () => {
  it('should render with unliked state initially', () => {
    render(<LikeButton episodeId={1} initialLiked={false} />);
    const button = screen.getByRole('button', { name: /like episode/i });
    expect(button).toHaveAttribute('aria-pressed', 'false');
  });

  it('should call like mutation when clicked', async () => {
    const { user } = renderWithProviders(<LikeButton episodeId={1} initialLiked={false} />);
    const button = screen.getByRole('button', { name: /like episode/i });

    await user.click(button);

    expect(mockLikeMutation).toHaveBeenCalledWith(1);
  });
});
```

**BUILD Phase**:
```typescript
// LikeButton.tsx
export function LikeButton({ episodeId, initialLiked }: LikeButtonProps) {
  const [isLiked, setIsLiked] = useState(initialLiked);
  const { like, unlike, isLiking } = useEpisodeLike(episodeId);

  const handleClick = () => {
    if (isLiked) {
      unlike();
      setIsLiked(false);
    } else {
      like();
      setIsLiked(true);
    }
  };

  return (
    <button
      onClick={handleClick}
      disabled={isLiking}
      aria-label={isLiked ? 'Unlike episode' : 'Like episode'}
      aria-pressed={isLiked}
      className={cn('like-button', isLiked && 'liked')}
    >
      <HeartIcon className={isLiked ? 'fill-pink-500' : 'fill-none'} />
    </button>
  );
}
```

**VALIDATE Phase**:
```bash
# Run tests
npm test LikeButton.test.tsx

# Verify tests pass
```

**REFACTOR Phase**:
- Extract common logic to hooks
- Improve accessibility
- Optimize re-renders
- Tests still pass

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 Test Coverage Checklist ⚠️ CRITICAL

**Frontend testing is different from backend**:
- No coverage percentage (not applicable)
- Focus on **user interactions** and **behavior validation**

**REQUIRED ACTIONS**:
- [ ] Component tests for all 4 components:
  - LikeButton (15+ tests)
  - LikeCount (8+ tests)
  - PopularEpisodesSection (8+ tests)
  - LikedEpisodesPage (10+ tests)
- [ ] E2E tests for user flows (12+ tests):
  - Like/unlike flow (5 tests)
  - Liked episodes page (4 tests)
  - Popular episodes (3 tests)
- [ ] Accessibility tests (8+ tests):
  - Keyboard navigation
  - Screen reader support
  - ARIA labels
  - Color contrast
  - Touch target sizes
- [ ] All tests pass (100% pass rate)
- [ ] No skipped tests

**VERIFICATION**:
```bash
# Run component tests
npm test -- --testPathPattern="components/episodes"

# Run E2E tests
npx playwright test episode-likes

# Run accessibility tests
npm test -- --testPathPattern="a11y"
```

---

#### 3.2 UI/UX Checklist ⚠️ CRITICAL

**REQUIRED ACTIONS**:
- [ ] Like button renders on:
  - Episode cards (all episode lists)
  - Episode detail page
  - Liked episodes page
- [ ] Instant visual feedback (<100ms perceived latency):
  - Optimistic UI updates (TanStack Query onMutate)
  - Loading state prevents double-clicks
  - Error state reverts optimistic update
- [ ] Responsive design:
  - Mobile: 320px-639px (touch targets ≥44px)
  - Tablet: 640px-1023px
  - Desktop: 1024px+
- [ ] Accessible:
  - Keyboard: Tab, Space/Enter work
  - ARIA: aria-label, aria-pressed present
  - Screen reader: Announces like/unlike correctly
  - Color contrast: ≥4.5:1 (WCAG AA)
- [ ] Error handling:
  - API failures show toast notification
  - Network errors show friendly message
  - Authentication errors redirect to login

**VERIFICATION**:
```bash
# Visual testing (manual)
npm run dev
# Test on Chrome DevTools responsive mode (320px, 768px, 1024px)

# Accessibility testing (automated)
npm test -- --testPathPattern="a11y"
npx playwright test --grep="accessibility"
```

---

#### 3.3 TanStack Query Integration Checklist ⚠️ HIGH

**REQUIRED ACTIONS**:
- [ ] API client functions created in `lib/api/episode-likes.ts`:
  - likeEpisode(episodeId)
  - unlikeEpisode(episodeId)
  - getLikeStatus(episodeId)
  - fetchLikedEpisodes(params)
  - fetchPopularEpisodes(params)
- [ ] TanStack Query hooks created in `hooks/use-episode-likes.ts`:
  - useEpisodeLike(episodeId) - mutations
  - useEpisodeLikeStatus(episodeId) - query
  - useInfiniteQuery for liked episodes
  - useQuery for popular episodes
- [ ] Optimistic updates implemented:
  - onMutate: Update cache immediately
  - onError: Revert to previous state
  - onSuccess: Invalidate related queries
- [ ] Cache strategy:
  - Like status: 1 minute stale time
  - Popular episodes: 5 minutes stale time
  - Invalidate on like/unlike actions

**VERIFICATION**:
```bash
# Test optimistic updates
# 1. Like episode → UI updates immediately (before API response)
# 2. Disconnect network → Unlike episode → UI reverts on error
```

---

### 4. Implementation Workflow

Follow this step-by-step workflow:

#### Step 1: Create Feature Branch
```bash
git checkout -b feature/f037-part2-episode-likes-frontend
```

#### Step 2: Set Up API Client
```bash
# Create API client functions
touch frontend/lib/api/episode-likes.ts

# Implement 5 API client functions (see design doc Section 4.1)
```

#### Step 3: Set Up TanStack Query Hooks
```bash
# Create TanStack Query hooks
touch frontend/hooks/use-episode-likes.ts

# Implement useEpisodeLike and useEpisodeLikeStatus hooks (see design doc Section 4.2)
```

#### Step 4: Build LikeButton Component (TDV)
```bash
# DEFINE: Write tests first
touch frontend/__tests__/components/episodes/LikeButton.test.tsx
# Write 15+ tests (see design doc Section 5.2)

# BUILD: Implement component
touch frontend/components/episodes/LikeButton.tsx
# Implement LikeButton (see design doc Section 3.2)

# VALIDATE: Run tests
npm test LikeButton.test.tsx
# Verify all tests pass

# REFACTOR: Improve code quality
# Tests still pass after refactoring
```

#### Step 5: Build LikeCount Component (TDV)
```bash
# DEFINE: Write tests first
touch frontend/__tests__/components/episodes/LikeCount.test.tsx
# Write 8+ tests

# BUILD: Implement component
touch frontend/components/episodes/LikeCount.tsx

# VALIDATE: Run tests
npm test LikeCount.test.tsx

# REFACTOR: Improve code quality
```

#### Step 6: Build PopularEpisodesSection Component (TDV)
```bash
# DEFINE: Write tests first
touch frontend/__tests__/components/episodes/PopularEpisodesSection.test.tsx
# Write 8+ tests

# BUILD: Implement component
touch frontend/components/episodes/PopularEpisodesSection.tsx

# VALIDATE: Run tests
npm test PopularEpisodesSection.test.tsx

# REFACTOR: Improve code quality
```

#### Step 7: Build LikedEpisodesPage (TDV)
```bash
# DEFINE: Write tests first
touch frontend/__tests__/pages/liked-episodes.test.tsx
# Write 10+ tests

# BUILD: Implement page
mkdir -p frontend/app/\(authenticated\)/liked-episodes
touch frontend/app/\(authenticated\)/liked-episodes/page.tsx

# VALIDATE: Run tests
npm test liked-episodes.test.tsx

# REFACTOR: Improve code quality
```

#### Step 8: Integrate Like Button into Existing Components
```bash
# Modify EpisodeCard component (existing)
# Import and render <LikeButton> and <LikeCount>

# Modify Episode Detail Page (existing)
# Import and render <LikeButton> and <LikeCount>
```

#### Step 9: Write E2E Tests
```bash
# Create E2E test file
touch frontend/e2e/episode-likes.spec.ts

# Write 12+ E2E tests (see design doc Section 5.3)

# Run E2E tests
npx playwright test episode-likes
```

#### Step 10: Write Accessibility Tests
```bash
# Add accessibility tests to component tests
# Test keyboard navigation, ARIA labels, color contrast

# Run Playwright accessibility tests
npx playwright test --grep="accessibility"
```

#### Step 11: Manual Testing
```bash
# Start dev server
npm run dev

# Test on multiple viewports:
# - Mobile (320px)
# - Tablet (768px)
# - Desktop (1024px)

# Test user flows:
# 1. Like episode from episode card
# 2. Unlike episode
# 3. Navigate to liked episodes page
# 4. View popular episodes section
# 5. Test keyboard navigation (Tab, Space, Enter)
# 6. Test error states (disconnect network)
```

#### Step 12: Verify All Tests Pass
```bash
# Run all tests
npm test

# Run E2E tests
npx playwright test

# Verify no failures
```

#### Step 13: Commit Code
```bash
git add .
git commit -m "Implement F037-Part2: Episode Likes Frontend

- Add LikeButton component with optimistic UI
- Add LikeCount component with number formatting
- Add PopularEpisodesSection component (sorted by likes)
- Add LikedEpisodesPage (/liked-episodes route)
- Add TanStack Query integration (mutations + queries)
- Add API client functions (5 endpoints)
- Add component tests (40+ tests)
- Add E2E tests (12+ tests)
- Add accessibility tests (keyboard, ARIA, contrast)
- Integrate like button into EpisodeCard and EpisodeDetailPage
- Responsive design (320px-2560px)
- Optimistic updates for instant feedback

Test Results:
- All component tests passing (40+ tests)
- All E2E tests passing (12+ tests)
- Accessibility tests passing (keyboard, ARIA, a11y scanner)
- Manual testing complete (mobile, tablet, desktop)

Ready for code review."
```

#### Step 14: Generate Implementation Report
```bash
# Create implementation report
touch docs/reports/F037-Part2-implementation-report.md

# Document:
# - Components created
# - Pages created
# - Tests written
# - User flows tested
# - Accessibility verification
# - Responsive design verification
```

---

### 5. Code Quality Standards

#### TypeScript/Frontend Standards

**Type Safety**:
```typescript
interface LikeButtonProps {
  episodeId: number;
  initialLiked: boolean;
  onLikeChange?: (liked: boolean, newCount: number) => void;
  size?: 'sm' | 'md' | 'lg';
  disabled?: boolean;
  className?: string;
}

// Component with full type annotations
export function LikeButton({
  episodeId,
  initialLiked,
  onLikeChange,
  size = 'md',
  disabled = false,
  className,
}: LikeButtonProps) {
  // Implementation
}
```

**Async/Await**:
```typescript
// Use async for API calls
async function likeEpisode(episodeId: number): Promise<LikeEpisodeResponse> {
  const response = await apiClient.post(`/api/v1/episodes/${episodeId}/like`);
  return response.data;
}
```

**Error Handling**:
```typescript
// Try/catch for API calls
try {
  const response = await likeEpisode(episodeId);
  // Handle success
} catch (error) {
  toast({
    title: 'Failed to like episode',
    description: error.message || 'Please try again',
    variant: 'destructive',
  });
}
```

**Component Structure**:
```typescript
// Functional components with hooks
export function LikeButton(props: LikeButtonProps) {
  // Hooks at top
  const [state, setState] = useState(...);
  const { like, unlike } = useEpisodeLike(props.episodeId);

  // Event handlers
  const handleClick = () => { ... };

  // Render
  return ( ... );
}
```

**Naming Conventions**:
- Components: PascalCase (`LikeButton.tsx`)
- Functions/variables: camelCase (`handleClick`, `isLiked`)
- Constants: UPPERCASE (`API_BASE_URL`)
- CSS classes: kebab-case (`like-button`, `is-liked`)

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests before implementation
- Write implementation without tests (violates TDV)
- Commit code with failing tests
- Leave TODO comments in production code
- Hardcode API URLs (use environment variables)
- Ignore accessibility (keyboard, ARIA, contrast)
- Skip responsive design testing (320px-2560px)
- Deploy untested components
- Use `any` type in TypeScript (always type properly)
- Ignore error states (network failures, API errors)
- Skip loading states (prevent double-clicks)

---

### 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F037-Part2-implementation-report.md`

**Report Must Include**:
- **Summary**: What was implemented (1-2 paragraphs)
- **Components Created**:
  - `frontend/components/episodes/LikeButton.tsx`
  - `frontend/components/episodes/LikeCount.tsx`
  - `frontend/components/episodes/PopularEpisodesSection.tsx`
- **Pages Created**:
  - `frontend/app/(authenticated)/liked-episodes/page.tsx`
- **API Integration**:
  - `frontend/lib/api/episode-likes.ts` (5 functions)
  - `frontend/hooks/use-episode-likes.ts` (TanStack Query hooks)
- **Tests Written**:
  - Component tests: 40+ tests (4 files)
  - E2E tests: 12+ tests (1 file)
  - Accessibility tests: 8+ tests
- **User Flows Tested**:
  - Like/unlike episode from card
  - Like/unlike episode from detail page
  - View liked episodes page
  - Browse popular episodes
  - Keyboard navigation
  - Error states
- **Accessibility Verification**:
  - Keyboard accessible (Tab, Space, Enter)
  - ARIA labels present (aria-label, aria-pressed)
  - Screen reader tested
  - Color contrast ≥4.5:1 (WCAG AA)
  - Touch targets ≥44px (mobile)
- **Responsive Design Verification**:
  - Mobile (320px): ✅ Tested
  - Tablet (768px): ✅ Tested
  - Desktop (1024px): ✅ Tested
- **Challenges Encountered**: (If any)
- **Deviations from Design Doc**: (If any, with justification)

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

**1. Working Code**:
- [x] `frontend/components/episodes/LikeButton.tsx`
- [x] `frontend/components/episodes/LikeCount.tsx`
- [x] `frontend/components/episodes/PopularEpisodesSection.tsx`
- [x] `frontend/app/(authenticated)/liked-episodes/page.tsx`
- [x] `frontend/lib/api/episode-likes.ts` (API client)
- [x] `frontend/hooks/use-episode-likes.ts` (TanStack Query hooks)
- [x] Component tests (4 files, 40+ tests)
- [x] E2E tests (1 file, 12+ tests)
- [x] Accessibility tests (integrated in component tests)

**2. Implementation Report**:
- [x] File: `docs/reports/F037-Part2-implementation-report.md`

**3. Verification Results**:
- [x] All component tests passing (40+ tests)
- [x] All E2E tests passing (12+ tests)
- [x] Accessibility tests passing
- [x] Manual testing screenshots (mobile, tablet, desktop)

---

### 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (100% pass rate, 52+ tests total)
✅ **All 4 components functional** (LikeButton, LikeCount, PopularEpisodesSection, LikedEpisodesPage)
✅ **TanStack Query integrated** (optimistic updates, cache invalidation)
✅ **Instant visual feedback** (<100ms perceived latency via optimistic UI)
✅ **Accessible** (keyboard, ARIA, screen reader, contrast, touch targets)
✅ **Responsive** (works on 320px-2560px viewports)
✅ **Error handling** (API failures, network errors, authentication)
✅ **Loading states** (prevent double-clicks)
✅ **E2E flows work** (like/unlike, liked episodes, popular episodes)
✅ **Implementation report complete**

---

### 10. If You Get Stuck

If you encounter blockers:

1. **Document the blocker** in implementation report:
   - What went wrong?
   - What error message or behavior occurred?
   - What have you tried to resolve it?
2. **Isolate the problem**:
   - Can you reproduce it in a test?
   - What specific component causes the issue?
3. **Ask specific questions**:
   - Don't ask "It doesn't work" - explain what you expected vs what happened
   - Provide code snippets and error messages
4. **Do not leave broken code**:
   - Ensure tests pass for what IS implemented
   - Comment out incomplete parts if needed
5. **Mark incomplete parts** in the report

---

## Summary

**Your Task**: Implement F037-Part2 (Episode Likes Frontend) following TDV

**Critical Requirements**:
- ✅ TDV: Tests define behavior, implementation validates
- ✅ All tests pass (52+ tests: 40 component + 12 E2E)
- ✅ TanStack Query with optimistic updates
- ✅ Accessible (keyboard, ARIA, screen reader, contrast, touch)
- ✅ Responsive (320px-2560px)
- ✅ Error handling + loading states
- ✅ Implementation report

**Implementation Order**:
1. API Client → 2. TanStack Query Hooks → 3. LikeButton + Tests → 4. LikeCount + Tests → 5. PopularEpisodesSection + Tests → 6. LikedEpisodesPage + Tests → 7. Integration → 8. E2E Tests → 9. Manual Testing → 10. Report

**Success = All tests pass + All user flows work + Accessible + Responsive**

Good luck! 🚀

---

**Prompt End**
