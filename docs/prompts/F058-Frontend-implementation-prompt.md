# F058-Frontend Implementation Prompt

**Feature**: F058 - Enhanced Podcast View (Frontend)
**Task**: Implement React UI components and Next.js pages
**Developer Agent Type**: frontend-developer
**Estimated Effort**: 3-4 days (with TDD + E2E tests)

---

## Your Mission

Implement the **frontend UI** for F058: Enhanced Podcast View. Build a Spotify-inspired master-detail interface with responsive design, interactive audio playback, and comprehensive accessibility.

**READ THESE DOCUMENTS FIRST** (in order):
1. `docs/design/F058-Overview-Enhanced-Podcast-View.md` - UX patterns and user flows
2. `docs/design/F058-Frontend-Enhanced-Podcast-View.md` - YOUR IMPLEMENTATION SPEC
3. `docs/design/F058-Backend-Enhanced-Podcast-View.md` - API contracts you'll consume
4. `docs/frontend-architecture.md` - Frontend architecture patterns
5. `CLAUDE.md` - PodForger coding guidelines

---

## Strict Requirements

### 1. TDD is MANDATORY (Component Tests + E2E)

**Unit/Component Tests** (Vitest + Testing Library):

🔴 **RED**: Write failing component test
- Test component behavior, props, user interactions
- Run: `npm run test -- PodcastHeader.test.tsx`
- Verify test FAILS
- Commit: `test: add failing test for PodcastHeader edit mode`

🟢 **GREEN**: Implement component
- Build component to pass test
- Verify test PASSES
- Commit: `feat: implement PodcastHeader with edit mode`

🔵 **REFACTOR**: Optimize and clean
- Refactor for clarity, performance
- Tests still pass
- Commit: `refactor: improve PodcastHeader accessibility`

**E2E Tests** (Playwright):

After implementing a feature flow:
- Write E2E test covering user journey
- Run: `npx playwright test podcasts/podcast-edit-flow.spec.ts`
- Verify test passes
- Commit: `test: add E2E test for podcast edit flow`

### 2. API URL Alignment

**CRITICAL**: Frontend API URLs MUST match backend exactly.

✅ **CORRECT**:
```typescript
await api.get(`/api/v1/podcasts/${podcastId}`); // Matches backend
```

❌ **WRONG**:
```typescript
await api.get(`/api/v1/podcast/${podcastId}`); // Missing 's', will 404
```

**Verification**: Write integration test that calls actual backend endpoint.

### 3. Accessibility (WCAG 2.1 AA)

**REQUIRED for every component**:

✅ Keyboard navigation (Tab, Enter, Escape)
✅ ARIA labels for icon buttons
✅ Focus management (modals trap focus)
✅ Screen reader announcements (route changes, updates)
✅ Color contrast >= 4.5:1 for text
✅ Alternative text for images
✅ Semantic HTML (header, main, aside, article)

**Test with axe-core**:
```typescript
await checkA11y(page); // Must pass
```

---

## Implementation Checklist

### Phase 1: Foundation Components (TDD)

- [ ] **PodcastListSidebar**
  - [ ] 🔴 Test: Renders podcast list items
  - [ ] 🟢 Implement: Fetch podcasts, map to list items
  - [ ] 🔴 Test: Highlights selected podcast
  - [ ] 🟢 Implement: Active state styling
  - [ ] 🔴 Test: Filter tabs work
  - [ ] 🟢 Implement: All/Active/Archived filtering

- [ ] **PodcastListItem**
  - [ ] 🔴 Test: Displays thumbnail, title, episode count
  - [ ] 🟢 Implement: Component with props
  - [ ] 🔴 Test: Links to podcast detail page
  - [ ] 🟢 Implement: Next.js Link navigation

- [ ] **PodcastHeader**
  - [ ] 🔴 Test: Displays podcast metadata
  - [ ] 🟢 Implement: Cover image, title, description
  - [ ] 🔴 Test: Edit mode toggles fields to inputs
  - [ ] 🟢 Implement: Conditional rendering (view vs edit)

### Phase 2: Edit Form Components (TDD)

- [ ] **ScheduleSelector**
  - [ ] 🔴 Test: Shows day selector when frequency is weekly
  - [ ] 🟢 Implement: Dynamic field visibility
  - [ ] 🔴 Test: Hides time selector when frequency is manual
  - [ ] 🟢 Implement: Conditional rendering logic
  - [ ] 🔴 Test: Validates HH:MM format for time
  - [ ] 🟢 Implement: React Hook Form validation

- [ ] **ContentAreaChipSelector**
  - [ ] 🔴 Test: Renders selected and available chips
  - [ ] 🟢 Implement: Two-section layout
  - [ ] 🔴 Test: Enforces max 5 selection
  - [ ] 🟢 Implement: Disable available chips when 5 selected
  - [ ] 🔴 Test: Shows tooltip when max reached
  - [ ] 🟢 Implement: Tooltip on hover

- [ ] **CasterCard**
  - [ ] 🔴 Test: Displays caster info (bio, traits, expertise)
  - [ ] 🟢 Implement: Card layout with all metadata
  - [ ] 🔴 Test: Voice sample button plays audio
  - [ ] 🟢 Implement: Audio element with play/pause
  - [ ] 🔴 Test: Only one voice sample plays at a time
  - [ ] 🟢 Implement: Pause other audio elements

- [ ] **CoverImageUpload**
  - [ ] 🔴 Test: Handles file drop
  - [ ] 🟢 Implement: Drag-and-drop handlers
  - [ ] 🔴 Test: Opens crop modal after file selection
  - [ ] 🟢 Implement: State management for modal
  - [ ] 🔴 Test: Sends cropped image to API
  - [ ] 🟢 Implement: Upload with FormData

- [ ] **ImageCropModal**
  - [ ] 🔴 Test: Renders image with crop overlay
  - [ ] 🟢 Implement: react-image-crop integration
  - [ ] 🔴 Test: Maintains 1:1 aspect ratio
  - [ ] 🟢 Implement: Aspect ratio lock
  - [ ] 🔴 Test: Calls onSave with crop params
  - [ ] 🟢 Implement: Callback with crop data

### Phase 3: Episode Components (TDD)

- [ ] **EpisodesList**
  - [ ] Test and implement: Fetch completed episodes only
  - [ ] Test and implement: Map to EpisodeCard components

- [ ] **EpisodeCard**
  - [ ] Test and implement: Display title, date, duration
  - [ ] Test and implement: Quick actions (play, download, share, edit, delete)
  - [ ] Test and implement: Click opens episode drawer

- [ ] **EpisodeDetailDrawer**
  - [ ] Test and implement: Slide-in animation with Framer Motion
  - [ ] Test and implement: Close on backdrop click or Escape key
  - [ ] Test and implement: Focus trap inside drawer

- [ ] **EpisodeTimeline**
  - [ ] Test and implement: Render segments proportionally
  - [ ] Test and implement: Color code by segment type
  - [ ] Test and implement: Show mini player on hover

- [ ] **SegmentMiniPlayer**
  - [ ] Test and implement: Play individual segment MP3
  - [ ] Test and implement: Progress bar updates in real-time
  - [ ] Test and implement: Pause main episode player when segment plays

- [ ] **AudioPlayer**
  - [ ] Test and implement: Full episode playback
  - [ ] Test and implement: Scrubber, volume control
  - [ ] Test and implement: Download button

### Phase 4: Pages & Routing (TDD)

- [ ] **app/(dashboard)/podcasts/page.tsx**
  - [ ] Test and implement: Default view (sidebar + empty state)

- [ ] **app/(dashboard)/podcasts/[podcastId]/page.tsx**
  - [ ] Test and implement: Fetch podcast detail on mount
  - [ ] Test and implement: Render sidebar + detail panel
  - [ ] Test and implement: Handle episode drawer when episodeId in URL

- [ ] **URL State Management**
  - [ ] Test: Navigating to /podcasts/123 selects podcast
  - [ ] Test: Navigating to /podcasts/123/456 opens episode drawer
  - [ ] Test: Browser back button navigates correctly

### Phase 5: E2E Tests (Playwright)

- [ ] **Podcast Edit Flow**
  - [ ] Navigate to podcast → click Edit → change title → save → verify update

- [ ] **Content Area Selection**
  - [ ] Select 5 areas → verify 6th disabled → remove one → verify 6th enabled

- [ ] **Cover Image Upload**
  - [ ] Drag image → crop → save → verify new cover appears

- [ ] **Episode Playback**
  - [ ] Click episode → drawer opens → play audio → verify playback

- [ ] **Segment Timeline Interaction**
  - [ ] Hover segment → mini player appears → click play → segment plays

- [ ] **Responsive Design**
  - [ ] Test mobile: sidebar hides when podcast selected
  - [ ] Test tablet: two-column layout works
  - [ ] Test desktop: three-zone layout works

### Phase 6: Accessibility Tests

- [ ] **Axe-core Scan**
  - [ ] Run axe on all pages: `/podcasts`, `/podcasts/123`, `/podcasts/123/456`
  - [ ] Fix all CRITICAL and HIGH issues
  - [ ] Document any LOW issues as known limitations

- [ ] **Keyboard Navigation**
  - [ ] Tab through all interactive elements
  - [ ] Enter/Space activates buttons
  - [ ] Escape closes modals/drawers
  - [ ] Arrow keys navigate lists (optional enhancement)

- [ ] **Screen Reader**
  - [ ] Test with NVDA or JAWS
  - [ ] Verify route announcements
  - [ ] Verify button labels clear
  - [ ] Verify form field labels present

### Phase 7: Performance Optimization

- [ ] Code split heavy components (ImageCropModal, EpisodeDetailDrawer)
- [ ] Prefetch episode detail on hover
- [ ] Use Next.js Image component for cover images
- [ ] Implement stale-while-revalidate for React Query
- [ ] Verify Core Web Vitals (LCP < 2.5s, FID < 100ms, CLS < 0.1)

### Phase 8: Final Quality Checks

- [ ] All tests passing: `npm run test && npx playwright test`
- [ ] Linter passing: `npm run lint`
- [ ] Type checker passing: `tsc --noEmit`
- [ ] No console errors or warnings
- [ ] Generate implementation report

---

## Critical Implementation Notes

### Voice Sample Playback

**Pause other audio when playing**:

```typescript
const handlePlayVoice = () => {
  // Pause all other voice samples
  document.querySelectorAll('audio').forEach((audio) => {
    if (audio !== audioRef.current) {
      audio.pause();
    }
  });

  // Play this sample
  audioRef.current?.play();
  setIsPlaying(true);
};
```

### Content Area Max Enforcement

**Disable chips when limit reached**:

```tsx
{availableAreas.map((area) => (
  <Chip
    key={area.content_area_id}
    disabled={selectedIds.length >= 5}
    onClick={() => handleAdd(area.content_area_id)}
  />
))}
```

### Responsive Drawer (Mobile vs Desktop)

**Use different components based on screen size**:

```tsx
// Mobile: Bottom sheet
<Sheet open={isEpisodeOpen}>
  <SheetContent side="bottom" className="h-[75vh]">
    <EpisodeDetailContent />
  </SheetContent>
</Sheet>

// Desktop: Side drawer
<motion.div
  initial={{ x: '100%' }}
  animate={{ x: 0 }}
  className="fixed right-0 top-0 h-full w-[500px]"
>
  <EpisodeDetailContent />
</motion.div>
```

### API Client Pattern

**Use Tanstack Query for all data fetching**:

```typescript
const { data: podcast, isLoading, error } = useQuery({
  queryKey: ['podcast', podcastId],
  queryFn: () => api.podcasts.getEnhancedDetail(podcastId),
  enabled: !!podcastId,
});

const updateMutation = useMutation({
  mutationFn: (data) => api.podcasts.update(podcastId, data),
  onSuccess: () => {
    queryClient.invalidateQueries({ queryKey: ['podcast', podcastId] });
    toast.success('Podcast updated successfully');
  },
});
```

---

## Testing Standards

### Component Test Example

```typescript
describe('ScheduleSelector', () => {
  it('should show day selector when frequency is weekly', () => {
    const { rerender } = render(
      <ScheduleSelector
        value={{ frequency: 'daily', day_of_week: null, time_of_day: '09:00' }}
        onChange={jest.fn()}
      />
    );

    expect(screen.queryByLabelText('Day of Week')).not.toBeInTheDocument();

    rerender(
      <ScheduleSelector
        value={{ frequency: 'weekly', day_of_week: 0, time_of_day: '09:00' }}
        onChange={jest.fn()}
      />
    );

    expect(screen.getByLabelText('Day of Week')).toBeInTheDocument();
  });
});
```

### E2E Test Example

```typescript
test('should edit podcast and save changes', async ({ page }) => {
  await page.goto('/dashboard/podcasts/123');
  await page.click('button:has-text("Edit")');
  await page.fill('input[name="title"]', 'Updated Title');

  // Select content areas
  await page.click('button:has-text("Technology")');
  await page.click('button:has-text("Business")');

  await page.click('button:has-text("Save")');

  await expect(page.locator('.toast:has-text("Podcast updated")')).toBeVisible();
  await expect(page.locator('h1')).toHaveText('Updated Title');
});
```

---

## Common Pitfalls to Avoid

❌ **DON'T**:
- Implement before writing tests (TDD violation)
- Mismatch API URLs (will cause 404s)
- Skip accessibility attributes (WCAG violation)
- Forget keyboard navigation (accessibility requirement)
- Use inline styles (use Tailwind CSS)
- Leave console.log() in production code
- Skip responsive testing (mobile/tablet/desktop)

✅ **DO**:
- Write test first, component second (TDD)
- Match backend API URLs exactly
- Add ARIA labels to all icon buttons
- Implement keyboard navigation for all interactions
- Use Tailwind CSS utility classes
- Remove all debug logs
- Test on multiple screen sizes

---

## Success Criteria

**Your implementation is complete when**:

✅ All components implemented with TDD (85%+ coverage)
✅ All pages and routes implemented
✅ E2E tests pass for all critical flows
✅ Accessibility tests pass (WCAG 2.1 AA)
✅ API URLs match backend exactly (verified in tests)
✅ Responsive design works (mobile/tablet/desktop tested)
✅ Voice sample playback works with fallback
✅ Cover upload + crop works end-to-end
✅ Content area selector enforces max 5
✅ Schedule selector shows/hides fields correctly
✅ Interactive timeline plays segments on hover
✅ Episode drawer animates smoothly
✅ All tests passing: `npm run test && npx playwright test`
✅ Linter passing: `npm run lint`
✅ Type checker passing: `tsc --noEmit`
✅ Core Web Vitals meet targets
✅ Implementation report generated

---

## Final Steps

1. Run full test suite (unit + E2E + accessibility)
2. Generate implementation report
3. Commit all changes
4. Signal completion: "F058-Frontend implementation complete, ready for code review"

---

**Good luck! Remember: Test first, accessibility always, responsive everywhere.**
