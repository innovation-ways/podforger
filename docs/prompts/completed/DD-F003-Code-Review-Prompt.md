# DD-F003 Code Review Prompt: User Dashboard Module

**Module**: Frontend Module 3 - User Dashboard
**Review Type**: Comprehensive Implementation Review
**Standards**: WCAG 2.1 AA, TypeScript 5.3+, Next.js 15, TDD Compliance

---

## Overview

You are conducting a comprehensive code review of **Module 3: User Dashboard** for PodForger. This review verifies implementation quality, TDD compliance, accessibility, and adherence to specifications.

**CRITICAL**: At the end of this review, you MUST generate a comprehensive report in:

`docs/reports/DD-F003-CODE-REVIEW-REPORT.md`

---

## Required Reading

1. **`CLAUDE.md`** - PodForger quality standards
2. **`docs/frontend-architecture.md`** - Frontend architecture
3. **`docs/design/DD-F003-User-Dashboard.md`** - Specification being reviewed
4. **`docs/prompts/DD-F003-Implementation-Prompt.md`** - Implementation guide
5. **Mockup Images**: `Draft_dark_user_dashboard.png`

---

## Review Checklist

### 1. Automated Checks

#### 1.1 TypeScript Compilation
```bash
npm run type-check
```
**Expected**: ✅ No errors

**Verification**:
- [ ] TypeScript compilation succeeds
- [ ] All component props have interfaces
- [ ] No `any` types
- [ ] No `@ts-ignore` directives

---

#### 1.2 ESLint
```bash
npm run lint
```
**Expected**: ✅ No errors

**Verification**:
- [ ] ESLint passes
- [ ] No unused variables
- [ ] No accessibility warnings

---

#### 1.3 Playwright Tests
```bash
npx playwright test tests/e2e/dashboard-*.spec.ts
```
**Expected**: ✅ 20/20 tests passing

**Test Breakdown**:
- [ ] `dashboard-page.spec.ts` (7 tests) - PASS
- [ ] `dashboard-interactions.spec.ts` (7 tests) - PASS
- [ ] `dashboard-empty-states.spec.ts` (3 tests) - PASS
- [ ] `dashboard-loading.spec.ts` (2 tests) - PASS

---

### 2. Component Implementation Review

#### 2.1 Dashboard Page (`app/dashboard/page.tsx`)

**Checklist**:
- [ ] File exists as server component
- [ ] Authentication check with redirect if not logged in
- [ ] Grid layout: `grid-cols-1 lg:grid-cols-2`
- [ ] Proper spacing: `gap-6`, `mt-8`
- [ ] All child components imported correctly
- [ ] `data-testid` attributes on testable elements

---

#### 2.2 Dashboard Header (`components/dashboard/DashboardHeader.tsx`)

**Checklist**:
- [ ] Component file exists
- [ ] TypeScript interface `DashboardHeaderProps` defined
- [ ] `data-testid="dashboard-header"` present
- [ ] First name extraction logic works (from name or email)
- [ ] Capitalization for email-derived names
- [ ] Greeting: "Hello, [FirstName]"
- [ ] Subtitle: "Here's your Podforger dashboard."
- [ ] Responsive text sizing: `text-3xl md:text-4xl`

---

#### 2.3 Next Scheduled Podcast Card

**Checklist**:
- [ ] Component file exists
- [ ] `data-testid="next-scheduled-podcast-card"` present
- [ ] Uses mock data hook correctly
- [ ] Card clickable with hover effect
- [ ] Scheduled time formatting function works
- [ ] Avatar group displays correctly (max 3 + "+X")
- [ ] "View Details" button stops propagation
- [ ] Navigates to `/episodes/{episode_id}`
- [ ] Empty state displays when no scheduled episode

**Test Navigation**:
1. Click "View Details" button
2. Verify navigates to `/episodes/42` (or appropriate ID)
3. Verify placeholder page shows

---

#### 2.4 Avatar Group (`components/shared/AvatarGroup.tsx`)

**Checklist**:
- [ ] Component in `components/shared/` directory
- [ ] Shows maximum 3 avatars with `-space-x-2` overlap
- [ ] "+X" indicator for remaining casters
- [ ] Uses shadcn/ui Avatar component
- [ ] Border styling: `border-2 border-white dark:border-gray-800`
- [ ] Fallback shows first letter of name

---

#### 2.5 Usage Card

**Checklist**:
- [ ] Component file exists
- [ ] `data-testid="usage-card"` present
- [ ] Progress bar displays correctly
- [ ] Progress bar color: green (`bg-green-600`)
- [ ] Usage text: "X of Y hours used this month"
- [ ] Voice style selector displays 3 buttons
- [ ] Selected style highlighted (default variant)
- [ ] Voice style click saves to localStorage
- [ ] Toast confirmation shows on save
- [ ] Card clickable → navigates to `/usage`
- [ ] Voice style buttons stop propagation

**Test Voice Style**:
1. Click "Casual" button
2. Verify toast appears: "Voice style preference saved"
3. Verify did NOT navigate to /usage
4. Reload page
5. Verify "Casual" still selected

---

#### 2.6 Recent Episodes Section

**Checklist**:
- [ ] Component file exists
- [ ] `data-testid="recent-episodes-section"` present
- [ ] Section heading: "Recent Episodes"
- [ ] "View All" link → `/podcasts`
- [ ] Displays 5 episodes from mock data
- [ ] Episodes sorted by creation date (newest first)
- [ ] Empty state displays when no episodes

---

#### 2.7 Episode Row Component

**Checklist**:
- [ ] Component file exists
- [ ] `data-testid="episode-row"` present
- [ ] Thumbnail displays (12x12, rounded)
- [ ] Episode title truncates if too long
- [ ] Episode number displayed
- [ ] Status badge displayed correctly
- [ ] Duration formatted as MM:SS
- [ ] Play button shows toast on click
- [ ] Row clickable → navigates to `/episodes/{id}`
- [ ] Play button stops propagation

---

#### 2.8 Episode Status Badge

**Checklist**:
- [ ] Component in `components/shared/` directory
- [ ] `data-testid="episode-status-badge"` present
- [ ] STATUS_CONFIG defined with 4 statuses:
  - Published: green colors
  - Draft: orange colors
  - Generating: blue colors
  - Processing: blue colors
- [ ] Dark mode colors properly applied
- [ ] Badge styling: rounded-full, px-3 py-1, text-xs

---

#### 2.9 Empty States

**Checklist**:
- [ ] `NoScheduledEpisodeEmptyState.tsx` exists
- [ ] `NoEpisodesEmptyState.tsx` exists
- [ ] Both have appropriate `data-testid` attributes
- [ ] Microphone icons displayed
- [ ] Descriptive messages
- [ ] CTA buttons navigate correctly
- [ ] Center-aligned styling

---

#### 2.10 Placeholder Routes

**Checklist**:
- [ ] `/episodes/[episode_id]/page.tsx` exists
- [ ] Episode detail page shows episode ID from params
- [ ] `/usage/page.tsx` exists
- [ ] Both pages have placeholder messages
- [ ] No errors when navigating to these pages

---

### 3. Mock Data & Hooks

#### 3.1 Mock Dashboard Data

**Checklist**:
- [ ] `lib/mock-data/dashboard.ts` exists
- [ ] `MOCK_DASHBOARD_DATA` constant defined
- [ ] All required fields present:
  - user (user_id, name, email)
  - usage (hours_used, hours_limit, percentage)
  - next_scheduled_episode (or null)
  - recent_episodes (5 items with all statuses)
  - podcast_count, total_episodes
- [ ] `useMockDashboardData()` hook mimics TanStack Query API
- [ ] Returns: data, isLoading, error, refetch

---

#### 3.2 Voice Style Hook

**Checklist**:
- [ ] `lib/hooks/use-voice-style-preference.ts` exists
- [ ] Uses TanStack Query (useQuery, useMutation)
- [ ] Saves to localStorage
- [ ] Default value: "professional"
- [ ] Client-side only (typeof window checks)
- [ ] Invalidates query cache on update

---

### 4. Utility Functions

#### 4.1 Date Formatting

**Checklist**:
- [ ] `lib/utils/date.ts` exists
- [ ] `formatScheduledTime()` function correctly formats:
  - "Today at 10:00 AM"
  - "Tomorrow at 10:00 AM"
  - "Nov 1 at 10:00 AM" (other dates)

**Test**:
```typescript
formatScheduledTime(new Date().toISOString()); // Should say "Today at..."
```

---

#### 4.2 Duration Formatting

**Checklist**:
- [ ] `lib/utils/format.ts` exists
- [ ] `formatDuration()` function formats seconds as MM:SS
- [ ] Pads seconds with leading zero

**Test**:
```typescript
formatDuration(754); // Should return "12:34"
formatDuration(65); // Should return "1:05"
```

---

### 5. Responsive Design Testing

#### 5.1 Mobile (375px)

**Manual Verification**:
1. Resize to 375px width
2. Verify:
   - [ ] Cards stack vertically (1 column)
   - [ ] Text readable (min 16px)
   - [ ] Touch targets ≥44x44px
   - [ ] Episode rows stack correctly

---

#### 5.2 Desktop (1024px+)

**Manual Verification**:
1. Resize to 1280px width
2. Verify:
   - [ ] 2-column grid for cards
   - [ ] Sidebar visible
   - [ ] All spacing matches mockup

---

### 6. Accessibility Compliance

#### 6.1 Keyboard Navigation

**Test Steps**:
1. Tab through all interactive elements
2. Verify:
   - [ ] Can Tab to all cards, buttons, links
   - [ ] Focus indicators visible
   - [ ] Can activate with Enter/Space
   - [ ] No keyboard traps

---

#### 6.2 ARIA Labels

**Verification**:
- [ ] Play buttons have `aria-label`: "Play [Episode Title]"
- [ ] Icon-only buttons have labels
- [ ] Status badges readable by screen reader

---

#### 6.3 Color Contrast

**Verification**:
- [ ] Text contrast ≥4.5:1
- [ ] Status badge contrast ≥3:1
- [ ] Progress bar contrast ≥3:1
- [ ] Dark mode contrast compliant

---

### 7. Dark Mode Verification

**Test Steps**:
1. Toggle dark mode
2. Verify colors match mockup:
   - [ ] Background: `bg-slate-900`
   - [ ] Cards: `bg-slate-800`
   - [ ] Progress bar: `bg-green-600`
   - [ ] Status badges use dark mode variants

---

### 8. TDD Compliance Review

#### 8.1 Test-First Evidence

**Verification**:
- [ ] All 20 test files exist
- [ ] Tests written before components (check git history if available)
- [ ] Tests cover all user interactions
- [ ] Tests cover empty states
- [ ] Tests cover error states

---

### 9. Functional Testing

#### 9.1 Dashboard Flow

**Test Steps**:
1. Login as test user
2. Navigate to `/dashboard`
3. Verify all sections render
4. Click "View Details" on scheduled podcast
5. Verify episode detail placeholder shows
6. Go back, click usage card
7. Verify usage page shows
8. Go back, click episode row
9. Verify episode detail shows
10. Go back, click play button
11. Verify toast appears
12. Click "View All" link
13. Verify navigates to `/podcasts`

---

#### 9.2 Voice Style Preference

**Test Steps**:
1. Dashboard page loaded
2. Click "Humorous" button
3. Verify toast appears
4. Verify button highlighted
5. Reload page
6. Verify "Humorous" still selected
7. Open browser DevTools → Application → Local Storage
8. Verify `voice_style_preference: "humorous"`

---

#### 9.3 Empty States

**Test Steps**:
1. Mock API to return empty data
2. Reload dashboard
3. Verify empty state for scheduled podcast
4. Verify empty state for recent episodes
5. Click "Create Your First Podcast" button
6. Verify navigates to `/podcasts/new`

---

## Final Approval Checklist

### Critical Requirements (Must Pass)
- [ ] All 20 Playwright tests passing
- [ ] TypeScript compilation: 0 errors
- [ ] ESLint: 0 errors
- [ ] All dashboard components implemented
- [ ] Navigation functional (episodes, usage, podcasts)
- [ ] Voice style preference saves and persists
- [ ] Empty states display correctly
- [ ] Responsive design works (375px-1920px)
- [ ] Dark mode colors match mockup

### Important Requirements (Should Pass)
- [ ] Accessibility compliance (keyboard nav, ARIA labels)
- [ ] Proper TypeScript types throughout
- [ ] No console errors
- [ ] Mock data properly structured
- [ ] Utility functions work correctly

---

## Approval Decision

- [ ] **APPROVED**: All critical requirements met
- [ ] **APPROVED WITH MINOR FIXES**: Critical requirements met, minor issues documented
- [ ] **REJECTED**: Critical issues found, must fix before approval

---

## Code Review Report Generation

**CRITICAL**: Generate comprehensive report in:

`docs/reports/DD-F003-CODE-REVIEW-REPORT.md`

### Report Structure

```markdown
# DD-F003 Code Review Report: User Dashboard Module

**Review Date**: [Date]
**Reviewer**: [Your Name/AI Agent]
**Status**: [APPROVED / APPROVED WITH MINOR FIXES / REJECTED]

## Executive Summary

[Brief overview - 2-3 paragraphs]

- **Overall Assessment**: [PASS / CONDITIONAL PASS / FAIL]
- **Critical Issues**: [Count]
- **Important Issues**: [Count]
- **Minor Issues**: [Count]

---

## Automated Checks

### TypeScript Compilation
**Status**: ✅ PASS / ❌ FAIL
**Details**: [Results]

### ESLint
**Status**: ✅ PASS / ❌ FAIL
**Details**: [Results]

### Playwright Tests
**Status**: ✅ 20/20 PASS / ❌ X/20 PASS
**Details**:
- Dashboard Page Tests (7): [PASS/FAIL]
- Dashboard Interactions Tests (7): [PASS/FAIL]
- Empty States Tests (3): [PASS/FAIL]
- Loading Tests (2): [PASS/FAIL]

---

## Component Review

### Dashboard Page
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues Found**: [List or "None"]

### Dashboard Header
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues Found**: [List or "None"]

### Next Scheduled Podcast Card
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues Found**: [List or "None"]

### Avatar Group
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues Found**: [List or "None"]

### Usage Card
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues Found**: [List or "None"]

### Recent Episodes Section
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues Found**: [List or "None"]

### Episode Row
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues Found**: [List or "None"]

### Episode Status Badge
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues Found**: [List or "None"]

### Empty States
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues Found**: [List or "None"]

### Placeholder Routes
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues Found**: [List or "None"]

---

## Quality Assessment

### Functional Requirements
- [ ] Dashboard loads correctly (protected route)
- [ ] User greeting displays
- [ ] Next Scheduled Podcast card functional
- [ ] Usage card with progress bar
- [ ] Voice style selector saves preference
- [ ] Recent Episodes displays 5 episodes
- [ ] Navigation works correctly
- [ ] Empty states display

**Status**: [X/8 requirements met]

### Non-Functional Requirements

#### Responsive Design
- [ ] Mobile (375px): Single column
- [ ] Desktop (1024px+): 2-column grid
- [ ] Touch targets ≥44x44px

**Status**: [X/3 requirements met]

#### Accessibility
- [ ] Keyboard navigation
- [ ] ARIA labels
- [ ] Color contrast
- [ ] Focus indicators

**Status**: [X/4 requirements met]

#### Code Quality
- [ ] TypeScript types
- [ ] No duplication (DRY)
- [ ] Components follow SRP
- [ ] No console errors

**Status**: [X/4 requirements met]

---

## Issues Found

### Critical Issues
[List with location, description, fix]

### Important Issues
[List]

### Minor Issues
[List]

---

## Recommendations

### Immediate Actions Required
[Must-do items for APPROVED status]

### Suggested Improvements
[Nice-to-have improvements]

### Future Module Considerations
[Notes for Module 4+]

---

## Approval Decision

**Status**: [APPROVED / APPROVED WITH MINOR FIXES / REJECTED]

**Justification**: [Explain decision]

---

## Reviewer Signature

**Reviewed By**: [Your Name/AI Agent]
**Date**: [Date]

---

**END OF CODE REVIEW REPORT**
```

---

## Next Steps

1. **If APPROVED**: Proceed to Module 4 (Podcast Management & CRUD)
2. **If APPROVED WITH MINOR FIXES**: Document fixes, address before Module 4
3. **If REJECTED**: Fix critical issues, request re-review

---

**IMPORTANT**: This review ensures Module 3 meets PodForger quality standards.
