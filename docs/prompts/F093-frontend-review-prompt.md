# Code Review Prompt: F093 - Episode Segment Enhancement (Frontend)

**Feature ID**: F093
**Design Document**: `docs/design/DD-F093-Episode-Segment-Enhancement.md`
**Implementation Report**: `docs/reports/F093-frontend-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-12-19
**Workflow**: Workflow A - Phase 4 (Code Review)

---

## AI Development Strategy Context

This prompt follows the AI Development Strategy. For detailed agent behavior, reference:
- **Code Reviewer Agent**: `docs/prompts/agents/06_CODE_REVIEWER_AGENT.md`

**Key Review Areas**:
- Component implementation
- Type safety
- Accessibility (WCAG 2.1 AA)
- Responsive design
- Test coverage

---

## Mission

You are an **AI Code Reviewer Agent** reviewing the frontend implementation of F093.

**Read These Documents Completely**:
1. Design Document: `docs/design/DD-F093-Episode-Segment-Enhancement.md`
2. Implementation Report: `docs/reports/F093-frontend-implementation-report.md`
3. AI Development Guideline: `docs/AI_DEVELOPMENT_GUIDELINE.md`

---

## Review Stages

### Stage 1: TypeScript Types Verification (CRITICAL)

**Verify Types**:

```bash
# Check types file
grep -A10 "TopicInfo" frontend/lib/types/episode.ts
grep -A15 "TopicReference" frontend/lib/types/episode.ts
grep -A15 "NewsArticle" frontend/lib/types/episode.ts
grep -A10 "EpisodeSegmentEnhanced" frontend/lib/types/episode.ts
```

**Checklist**:
- [ ] `TopicInfo` interface exists with correct fields
- [ ] `TopicReference` interface exists with `source`, `summary`, `fetchedDate`
- [ ] `NewsArticle` interface exists with `articleOrder`, `publishedDate`
- [ ] `EpisodeSegmentEnhanced` extends base segment type
- [ ] All optional fields properly typed with `| null` or `?`
- [ ] Date fields typed as `string` (ISO format from API)

**Type Field Verification**:

| Interface | Required Fields | Optional Fields |
|-----------|----------------|-----------------|
| TopicInfo | topicId, topicTitle | topicDescription |
| TopicReference | resultId, title, source, url, fetchedDate | summary, relevanceScore |
| NewsArticle | articleId, title, source, url, articleOrder | author, publishedDate, summary |

---

### Stage 2: New Components Verification (CRITICAL)

**Verify Component Files Exist**:

```bash
ls -la frontend/components/episodes/ReferencePopover.tsx
ls -la frontend/components/episodes/NewsArticlePopover.tsx
ls -la frontend/components/episodes/ReferencesSection.tsx
ls -la frontend/components/episodes/NewsArticlesSection.tsx
ls -la frontend/components/episodes/ScriptDisplay.tsx
```

**Checklist - ReferencePopover**:
- [ ] File exists
- [ ] Uses Popover component from shadcn/ui
- [ ] Shows title and source domain on trigger
- [ ] Popover content shows:
  - [ ] Full title
  - [ ] External link with proper attributes
  - [ ] Summary text
  - [ ] "Article retrieved on [date]" footer
- [ ] Date formatted correctly

**Checklist - NewsArticlePopover**:
- [ ] File exists
- [ ] Uses Popover component from shadcn/ui
- [ ] Shows title and source domain on trigger
- [ ] Popover content shows:
  - [ ] Full title
  - [ ] External link with proper attributes
  - [ ] Author (when available)
  - [ ] Summary text
  - [ ] "Published on [date]" footer

**Checklist - ReferencesSection**:
- [ ] File exists
- [ ] Returns null when references array is empty
- [ ] Shows count of references
- [ ] Maps over references to render ReferencePopover

**Checklist - NewsArticlesSection**:
- [ ] File exists
- [ ] Returns null when articles array is empty
- [ ] Shows count of articles
- [ ] Maps over articles to render NewsArticlePopover

**Checklist - ScriptDisplay**:
- [ ] File exists
- [ ] Parses "Speaker X:" patterns from script
- [ ] Replaces with actual caster names from participatingCasters
- [ ] Caster names styled bold with accent color (`text-primary`)
- [ ] Handles case where caster not found (fallback to Speaker X)

---

### Stage 3: SegmentDetailPanel Verification (CRITICAL)

**Verify Component Updates**:

```bash
cat frontend/components/episodes/SegmentDetailPanel.tsx
```

**Checklist - Header Logic**:
- [ ] Topic segments show `topicInfo.topicTitle` as header
- [ ] Non-topic segments show descriptive labels:
  - intro → "Introduction"
  - news → "News Headlines"
  - main_transition → "Transition"
  - quick_transition → "Transition"
  - outro → "Closing"
- [ ] No "Segment X" displayed anywhere

**Checklist - Section Layout**:
- [ ] Casters section (existing)
- [ ] Topic description section (topic segments only)
- [ ] References section (topic segments only)
- [ ] News articles section (news segments only)
- [ ] Script section (uses ScriptDisplay component)

**Checklist - Conditional Rendering**:
- [ ] Topic description hidden when null/empty
- [ ] References section hidden when empty array
- [ ] News articles section hidden when empty array
- [ ] Proper null checks for all enhanced fields

---

### Stage 4: Accessibility Verification (HIGH)

**Check Accessibility**:

```bash
# Look for accessibility attributes
grep -n "aria-" frontend/components/episodes/ReferencePopover.tsx
grep -n "aria-" frontend/components/episodes/NewsArticlePopover.tsx
grep -n "role=" frontend/components/episodes/*.tsx
grep -n "tabIndex" frontend/components/episodes/*.tsx
```

**Checklist**:
- [ ] Popover triggers are focusable (button elements)
- [ ] Popover triggers have focus-visible states
- [ ] External links have accessible names
- [ ] External links have `rel="noopener noreferrer"`
- [ ] Icon-only buttons have screen reader text
- [ ] Color contrast meets WCAG AA (4.5:1 for text)
- [ ] Touch targets are at least 44x44px on mobile

**Keyboard Navigation**:
- [ ] Tab navigates through reference items
- [ ] Enter/Space opens popover
- [ ] Escape closes popover
- [ ] Focus returns to trigger after close

---

### Stage 5: Responsive Design Verification (HIGH)

**Check Responsive Styles**:

```bash
# Look for responsive classes
grep -n "md:" frontend/components/episodes/SegmentDetailPanel.tsx
grep -n "sm:" frontend/components/episodes/SegmentDetailPanel.tsx
grep -n "lg:" frontend/components/episodes/SegmentDetailPanel.tsx
```

**Checklist**:
- [ ] Panel layout works on mobile (375px)
- [ ] Popover content fits on mobile screens
- [ ] Text properly wraps/truncates
- [ ] Touch interactions work (tap to open popover)
- [ ] No horizontal scroll on mobile

**Mobile Testing**:
```bash
# Run E2E with mobile viewport
npm run test:e2e -- --grep "responsive" --project=mobile
```

---

### Stage 6: Security Verification (HIGH)

**Check External Links**:

```bash
grep -n 'target="_blank"' frontend/components/episodes/*.tsx
grep -n 'rel="noopener' frontend/components/episodes/*.tsx
```

**Checklist**:
- [ ] All external links have `target="_blank"`
- [ ] All external links have `rel="noopener noreferrer"`
- [ ] URLs are not executed (only rendered as href)
- [ ] No dangerouslySetInnerHTML used for script text
- [ ] XSS protection (React auto-escapes by default)

---

### Stage 7: Test Coverage Verification (CRITICAL)

**Run Tests**:

```bash
# Run unit tests
cd frontend && npm run test -- --testPathPattern="episodes" --coverage

# Run E2E tests
npm run test:e2e -- --grep "Segment Enhancement"
```

**Checklist - Unit Tests**:
- [ ] `SegmentDetailPanel.test.tsx` updated with F093 tests
- [ ] `ReferencePopover.test.tsx` exists
- [ ] `NewsArticlePopover.test.tsx` exists
- [ ] `ScriptDisplay.test.tsx` exists
- [ ] All tests pass

**Test Case Coverage**:
- [ ] Topic segment shows topic title
- [ ] Topic segment shows description
- [ ] References section renders (when present)
- [ ] References section hidden (when empty)
- [ ] News articles section renders
- [ ] Script shows caster names
- [ ] Caster names have correct styling
- [ ] Popover opens on click
- [ ] External link has correct attributes

**E2E Test Coverage**:
- [ ] E2E test file exists
- [ ] Tests topic segment enhancements
- [ ] Tests news segment enhancements
- [ ] Tests responsive behavior
- [ ] All E2E tests pass

---

### Stage 8: Code Quality Review (MEDIUM)

**Run Linting**:

```bash
cd frontend && npm run lint
npm run type-check
```

**Checklist**:
- [ ] No ESLint errors
- [ ] No TypeScript errors
- [ ] No console.log statements
- [ ] Consistent naming conventions
- [ ] Components have JSDoc comments
- [ ] Imports properly organized

**Code Organization**:
- [ ] New components exported from `index.ts`
- [ ] Types exported from types file
- [ ] No circular dependencies
- [ ] Reasonable file sizes (<300 lines)

---

### Stage 9: Build Verification (CRITICAL)

**Run Build**:

```bash
cd frontend && npm run build
```

**Checklist**:
- [ ] Build completes without errors
- [ ] No bundle size warnings
- [ ] All imports resolve correctly

---

## PASS/FAIL Criteria

**Decision Criteria**:
- **PASS**: Zero CRITICAL issues + Zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

**Severity Definitions**:
- **CRITICAL**: Type errors, missing components, broken functionality
- **HIGH**: Accessibility violations, security issues, missing tests
- **MEDIUM**: Code quality, performance, style issues
- **LOW**: Minor improvements, suggestions

---

## Output: Code Review Report

Generate report at: `docs/reports/F093-frontend-code-review-report.md`

**Report Must Include**:
- Review summary (all stages)
- Issues found (categorized by severity)
- PASS/FAIL decision
- Test coverage percentage
- Accessibility audit results
- Recommendations

---

**Review Prompt End**
