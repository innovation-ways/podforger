# Code Review Prompt: F091 - Landing Page Enhancement (Frontend)

**Feature ID**: F091
**Design Document**: `docs/design/DD-F091-Landing-Page-Enhancement.md`
**Implementation Report**: `docs/reports/F091-frontend-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-12-18
**Workflow**: Workflow A - Phase 4 (Code Review)

---

## AI Development Strategy Context

This prompt follows the AI Development Strategy. For detailed agent behavior, reference:
- **Code Reviewer Agent**: `docs/prompts/agents/06_CODE_REVIEWER_AGENT.md`

**Key Review Areas**:
- Component architecture and reusability
- Accessibility compliance (WCAG 2.1 AA)
- Performance optimization (Core Web Vitals)
- Test coverage enforcement (E2E + unit tests)

---

## Mission

You are an **AI Code Reviewer Agent** reviewing the frontend implementation of F091.

**Read These Documents Completely**:
1. Design Document: `docs/design/DD-F091-Landing-Page-Enhancement.md`
2. Implementation Report: `docs/reports/F091-frontend-implementation-report.md`
3. AI Development Guideline: `docs/AI_DEVELOPMENT_GUIDELINE.md`

---

## Review Stages

### Stage 1: Component Structure Verification (CRITICAL)

**Verify New Components**:

```bash
# Check new components exist
ls -la frontend/components/landing/HowItWorksSection.tsx
ls -la frontend/components/landing/PersonasSection.tsx
ls -la frontend/components/landing/CreatorModeBanner.tsx

# Check modified components
ls -la frontend/components/landing/HeroSection.tsx
ls -la frontend/components/landing/FeatureCardsSection.tsx
ls -la frontend/components/landing/SamplePodcastsSection.tsx
ls -la frontend/components/landing/PricingSection.tsx
ls -la frontend/components/layout/PublicHeader.tsx
```

**Checklist**:
- [ ] `HowItWorksSection.tsx` exists with 3-step flow
- [ ] `PersonasSection.tsx` exists with 3 persona cards
- [ ] `CreatorModeBanner.tsx` exists with email capture
- [ ] `HeroSection.tsx` updated with new subtitle and value props
- [ ] `FeatureCardsSection.tsx` updated with 5 benefit-focused features
- [ ] `SamplePodcastsSection.tsx` converted to horizontal carousel
- [ ] `PricingSection.tsx` has Enterprise card removed
- [ ] `PublicHeader.tsx` has transparent/blur scroll behavior

**Critical Issues (FAIL if found)**:
- Component file missing
- Component renders but crashes on certain states
- Component doesn't match design document specifications

---

### Stage 2: Landing Page Integration Verification (CRITICAL)

**Verify Page Structure**:

```bash
# Check landing page imports and structure
cat frontend/app/page.tsx | grep -A50 "export default"
```

**Checklist**:
- [ ] All new sections imported correctly
- [ ] Sections in correct order:
  1. Header (transparent)
  2. Hero
  3. How It Works
  4. Podcast of the Day
  5. Features
  6. Personas
  7. Sample Podcasts
  8. Pricing
  9. Creator Mode Banner
  10. Footer
- [ ] No duplicate section renders
- [ ] Proper spacing between sections

---

### Stage 3: Header Scroll Behavior Verification (HIGH)

**Verify Header Implementation**:

```bash
# Check scroll behavior implementation
grep -A30 "scroll" frontend/components/layout/PublicHeader.tsx
```

**Checklist**:
- [ ] Scroll event listener attached
- [ ] State tracks scroll position (threshold ~20px)
- [ ] Initial state: transparent background
- [ ] Scrolled state: `bg-background/80 backdrop-blur-lg`
- [ ] Smooth transition between states
- [ ] Event listener cleanup on unmount
- [ ] No memory leaks (useEffect cleanup)

---

### Stage 4: Hero Section Verification (HIGH)

**Verify Hero Updates**:

```bash
# Check hero content
grep -B5 -A20 "Stay informed" frontend/components/landing/HeroSection.tsx
grep -A10 "Listen to a Sample" frontend/components/landing/HeroSection.tsx
```

**Checklist**:
- [ ] New subtitle text present (personalized AI podcasts)
- [ ] Audio preview button exists ("Listen to a Sample")
- [ ] Audio player modal or inline player works
- [ ] Value props replaced stats:
  - [ ] "Personalized to your interests"
  - [ ] "Scheduled delivery, your time"
  - [ ] "Fresh content, always current"
- [ ] Two-color styling (green headline + grey description)
- [ ] Sample audio file exists: `frontend/public/assets/sample-podcast.mp3`

---

### Stage 5: How It Works Section Verification (HIGH)

**Verify Component**:

```bash
# Check component structure
cat frontend/components/landing/HowItWorksSection.tsx
```

**Checklist**:
- [ ] 3 steps displayed:
  1. "Choose Your Topics"
  2. "We Gather & Curate"
  3. "Listen Anywhere"
- [ ] Numbered steps with visual flow
- [ ] Connecting lines between steps (optional)
- [ ] Responsive design (stacks on mobile)
- [ ] Consistent styling with brand

---

### Stage 6: Features Section Verification (MEDIUM)

**Verify Updates**:

```bash
# Check feature content
grep -A5 "News that matters" frontend/components/landing/FeatureCardsSection.tsx
```

**Checklist**:
- [ ] 5 features displayed (not more, not less)
- [ ] Correct feature copy:
  1. "News that matters to you"
  2. "Conversations, not monotone"
  3. "Wake up to your podcast"
  4. "Your podcast, your rules"
  5. "Verify any story"
- [ ] Feature descriptions are benefit-focused
- [ ] Cards have consistent styling
- [ ] Icons/visuals appropriate

---

### Stage 7: Personas Section Verification (MEDIUM)

**Verify Component**:

```bash
# Check persona content
grep -A20 "Commuter\|Busy Professional\|Curious Mind" frontend/components/landing/PersonasSection.tsx
```

**Checklist**:
- [ ] 3 personas displayed:
  1. "The Commuter" - "Catch up on the drive"
  2. "The Busy Professional" - "Stay informed, save time"
  3. "The Curious Mind" - "Explore new topics"
- [ ] Each has tagline and description
- [ ] Card styling consistent with design system
- [ ] Responsive layout

---

### Stage 8: Sample Podcasts Carousel Verification (HIGH)

**Verify Carousel**:

```bash
# Check carousel implementation
grep -A30 "carousel\|embla\|scroll-snap" frontend/components/landing/SamplePodcastsSection.tsx
```

**Checklist**:
- [ ] Horizontal scroll implemented (not grid)
- [ ] Carousel library used (Embla or native CSS scroll-snap)
- [ ] Arrow navigation on desktop
- [ ] Touch/swipe on mobile
- [ ] Center card elevated/enlarged (optional)
- [ ] Connected to landing page API
- [ ] Plays audio on click

---

### Stage 9: Pricing Section Verification (HIGH)

**Verify Removals**:

```bash
# Check Enterprise card removed
grep -n "Enterprise\|EnterpriseCard" frontend/components/landing/PricingSection.tsx

# Check Trusted By removed
grep -n "Trusted by\|trust" frontend/components/landing/PricingSection.tsx
```

**Checklist**:
- [ ] Enterprise card/component REMOVED
- [ ] "Trusted by creators worldwide" section REMOVED
- [ ] Only Free and Pro tiers displayed
- [ ] Dynamic pricing still works
- [ ] Billing toggle still functional
- [ ] No orphan imports or dead code

---

### Stage 10: Creator Mode Banner Verification (MEDIUM)

**Verify Component**:

```bash
# Check banner implementation
cat frontend/components/landing/CreatorModeBanner.tsx
```

**Checklist**:
- [ ] Banner displays below pricing
- [ ] "Creator Mode Coming Soon" heading
- [ ] "Notify Me" button triggers modal
- [ ] Email input in modal
- [ ] Submits to `/api/v1/feedback` with:
  - `feedback_type: 'creator_alert'`
  - `content: email address`
- [ ] Success toast on submission
- [ ] Error handling for failed submissions
- [ ] Email validation before submit

---

### Stage 11: API Integration Verification (HIGH)

**Verify API Calls**:

```bash
# Check API integration
grep -r "landing-page" frontend/lib/api/
grep -r "landing-page" frontend/components/landing/
```

**Checklist**:
- [ ] API client method for landing page podcasts
- [ ] Correct endpoint: `/api/v1/public/podcasts/landing-page`
- [ ] No authentication token sent (public endpoint)
- [ ] Error handling for failed fetches
- [ ] Loading states implemented
- [ ] Empty state handled gracefully

---

### Stage 12: TDD Compliance Verification (CRITICAL)

**Run Tests**:

```bash
# Run E2E tests
cd frontend && npm run test:e2e -- --grep "landing"

# Run unit tests
npm run test:unit -- --grep "landing"

# Check test files exist
ls frontend/tests/e2e/specs/landing-*.spec.ts
ls frontend/tests/unit/components/landing/*.test.tsx
```

**Checklist**:
- [ ] E2E test file exists for landing page
- [ ] Unit tests exist for new components
- [ ] All tests pass (100% pass rate)
- [ ] Tests cover:
  - [ ] Header scroll behavior
  - [ ] Hero audio preview
  - [ ] How It Works display
  - [ ] Features display
  - [ ] Personas display
  - [ ] Carousel navigation
  - [ ] Pricing displays (no Enterprise)
  - [ ] Creator Mode email capture
  - [ ] Landing page podcast API integration

---

### Stage 13: Accessibility Review (HIGH)

**Run Accessibility Audit**:

```bash
# Run Playwright accessibility tests
cd frontend && npm run test:a11y

# Manual checks
npx playwright test --project=chromium frontend/tests/e2e/specs/landing-accessibility.spec.ts
```

**Checklist**:
- [ ] All images have alt text
- [ ] Proper heading hierarchy (h1 → h2 → h3)
- [ ] Color contrast meets WCAG 2.1 AA (4.5:1 minimum)
- [ ] Keyboard navigation works for all interactive elements
- [ ] Focus indicators visible
- [ ] Audio player has controls and transcript/captions
- [ ] Form inputs have labels
- [ ] ARIA labels where needed

---

### Stage 14: Performance Review (MEDIUM)

**Check Performance**:

```bash
# Build and analyze bundle
cd frontend && npm run build
npm run analyze

# Check for large dependencies
cat .next/analyze/client.html | grep -i "landing"
```

**Checklist**:
- [ ] No new dependencies >50KB added
- [ ] Images optimized (next/image used)
- [ ] Lazy loading for below-fold sections
- [ ] No render-blocking resources
- [ ] Audio file reasonably sized (<5MB)
- [ ] Carousel doesn't cause layout shift

---

### Stage 15: Code Quality Review (MEDIUM)

**Run Linting**:

```bash
cd frontend
npm run lint
npm run type-check
```

**Checklist**:
- [ ] No ESLint errors
- [ ] No TypeScript errors
- [ ] Proper component typing (Props interfaces)
- [ ] No unused imports
- [ ] Consistent naming conventions
- [ ] No hardcoded strings (use constants or i18n)

---

## PASS/FAIL Criteria

**Decision Criteria**:
- **PASS**: Zero CRITICAL issues + Zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

**Severity Definitions**:
- **CRITICAL**: Broken functionality, crashes, missing components
- **HIGH**: Accessibility violations, performance issues, test failures
- **MEDIUM**: Code quality issues, minor UX problems
- **LOW**: Style inconsistencies, optimization opportunities

---

## Output: Code Review Report

Generate report at: `docs/reports/F091-frontend-code-review-report.md`

**Report Must Include**:
- Review summary (all 15 stages)
- Issues found (categorized by severity)
- PASS/FAIL decision
- Test coverage summary
- Accessibility audit results
- Performance metrics
- Verification commands used
- Recommendations

---

**Review Prompt End**
