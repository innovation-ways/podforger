# Code Review Prompt: F030-Part2 - Frontend Download UI

**Feature**: Frontend Download UI - Episode Offline Download
**Design Document**: `docs/design/F030-Part2-Frontend-Download-UI.md`
**Implementation Report**: `docs/reports/F030-Part2-implementation-report.md`
**Assigned To**: AI Code Reviewer Agent
**Review Type**: Comprehensive

---

## Instructions for AI Code Reviewer Agent

You are reviewing the frontend implementation of episode download UI. Follow the systematic review process defined in `docs/AI_DEVELOPMENT_GUIDELINE.md`.

### Review Objectives

1. **Verify TDD compliance** (tests written before implementation)
2. **Check completeness** (no TODOs, placeholders, or stub functions)
3. **Validate accessibility** (WCAG 2.1 AA, keyboard, screen reader)
4. **Assess mobile responsiveness** (44x44px touch targets, tested on mobile)
5. **Check test coverage** (≥ 85% required)
6. **Verify definition of done** (all criteria met)

---

## Review Stages

### Stage 1: Critical Verification Checklists ⚠️

#### 1.1 Accessibility Verification ⚠️ CRITICAL

**Triggered**: ALWAYS (accessibility mandatory for frontend)

- [ ] **Keyboard Navigation**
  - Download button focusable (tabIndex=0 or implicit)
  - Focus visible (outline/ring on focus)
  - Enter key triggers download
  - Space key triggers download
  - Tab order logical

- [ ] **Screen Reader Support**
  - Button has accessible name (aria-label or visible text)
  - Loading state announced (aria-live="polite")
  - Error messages announced (aria-live="assertive", role="alert")
  - Success feedback announced
  - Icon-only buttons have screen reader text

- [ ] **WCAG 2.1 AA Compliance**
  - Color contrast ≥ 4.5:1 (button text)
  - Touch targets ≥ 44x44px (mobile)
  - Focus indicators visible
  - No keyboard traps
  - Semantic HTML used

- [ ] **Accessibility Tests Present**
  - `test_download_button_has_accessible_label`
  - `test_download_button_focusable_by_keyboard`
  - `test_enter_key_triggers_download`
  - `test_loading_state_announced_to_screen_reader`
  - `test_error_message_announced_to_screen_reader`

**Verification Steps**:
1. Run axe DevTools scan on episode page
2. Test keyboard navigation (Tab, Enter, Space)
3. Test with screen reader (VoiceOver/NVDA)
4. Measure touch target sizes (browser DevTools)
5. Check color contrast (DevTools contrast checker)

**Auto-Fail Criteria**:
- ❌ Download button not keyboard accessible → **CRITICAL FAIL**
- ❌ No accessible name on button → **CRITICAL FAIL**
- ❌ Touch targets < 44x44px on mobile → **CRITICAL FAIL**
- ❌ Color contrast < 4.5:1 → **HIGH FAIL**
- ❌ No accessibility tests → **HIGH FAIL**

---

#### 1.2 Mobile Responsiveness Verification ⚠️ CRITICAL

**Triggered**: ALWAYS (mobile-first design required)

- [ ] **Touch Target Size** (WCAG 2.1 AA)
  - All interactive elements ≥ 44x44px
  - Measured on actual mobile viewports (320px, 375px, 393px)
  - Verified with browser DevTools or E2E tests

- [ ] **Responsive Layouts**
  - Episode player page: Buttons stack vertically on mobile
  - Episode list: Download button fits without overflow
  - No horizontal scrolling on any viewport
  - Text readable without zoom (font-size ≥ 16px)

- [ ] **Mobile Device Testing**
  - iPhone SE (320px viewport) ✅
  - iPhone 13 (390px viewport) ✅
  - iPad (768px viewport) ✅
  - Android Chrome (393px viewport) ✅
  - iOS Safari downloads work ✅

- [ ] **Mobile Tests Present**
  - `test_download_button_accessible_on_mobile_viewport`
  - `test_touch_target_size_meets_44px_requirement`
  - `test_no_horizontal_scrolling_on_mobile`

**Verification Steps**:
1. Open browser DevTools, set viewport to 320px width
2. Navigate to episode page, inspect download button
3. Measure button dimensions (should be ≥ 44x44px)
4. Test on real devices if available (iPhone, Android)
5. Verify downloads work on iOS Safari

**Auto-Fail Criteria**:
- ❌ Touch targets < 44x44px → **CRITICAL FAIL**
- ❌ Horizontal scrolling on mobile → **HIGH FAIL**
- ❌ Layout broken on iPhone SE (320px) → **HIGH FAIL**
- ❌ Downloads don't work on iOS Safari → **HIGH FAIL**

---

#### 1.3 Component Integration Verification

**Triggered**: Code modifies existing pages

- [ ] **Episode Player Page** (`frontend/app/episodes/[id]/page.tsx`)
  - `DownloadButton` imported correctly
  - Button placed in action bar (below metadata)
  - Download count displayed (if > 0)
  - Props passed correctly (episodeId, episodeName, audioUrl)
  - Responsive layout (mobile/desktop)

- [ ] **Episode List Page** (`frontend/app/podcasts/[id]/episodes/page.tsx`)
  - Download button added to list items
  - Icon-only variant used (space constrained)
  - Tooltip present ("Download")
  - Positioned correctly (right side)

- [ ] **No Breaking Changes**
  - Existing functionality still works
  - Play button still works
  - Share button still works
  - No visual regressions

**Auto-Fail Criteria**:
- ❌ Download button not visible on episode page → **CRITICAL FAIL**
- ❌ Existing functionality broken → **CRITICAL FAIL**
- ❌ Visual regressions introduced → **HIGH FAIL**

---

#### 1.4 TDD Compliance Verification ⚠️ CRITICAL

**Triggered**: ALWAYS

- [ ] **Tests Written Before Implementation**
  - Check git commit history (if available)
  - Test coverage comprehensive (indicates TDD discipline)
  - Test structure follows AAA pattern (Arrange-Act-Assert)

- [ ] **Test Coverage ≥ 85%**
  - Run: `npm run test:coverage`
  - Overall coverage ≥ 85%
  - No critical paths untested
  - All error handling tested
  - All user interactions tested

- [ ] **All Tests Pass**
  - Run: `npm test`
  - 100% pass rate
  - No skipped tests (unless explicitly justified)
  - No flaky tests

**Auto-Fail Criteria**:
- ❌ Test coverage < 85% → **CRITICAL FAIL**
- ❌ Any tests failing → **CRITICAL FAIL**
- ❌ Critical user flows not tested → **CRITICAL FAIL**

---

### Stage 2: Code Quality Review

#### 2.1 Implementation Completeness

- [ ] **No TODOs**
  - Search codebase for `// TODO`, `/* TODO */`
  - All TODOs resolved or removed
  - No placeholder comments

- [ ] **No Stub Functions**
  - Search for `throw new Error('Not implemented')`
  - Search for empty functions
  - All functions fully implemented

- [ ] **No Hardcoded Values**
  - API endpoints use environment variables
  - No magic numbers
  - Configuration externalized

#### 2.2 Component Structure

- [ ] **Props Validation**
  - TypeScript interfaces defined
  - Required vs optional props clear
  - Prop types correct

- [ ] **Error Handling Complete**
  - 429 rate limit error handled
  - 403 unauthorized error handled
  - 404 not found error handled
  - Generic errors handled
  - Error messages user-friendly

- [ ] **Loading States**
  - isDownloading state shown
  - Loading spinner/text displayed
  - Button disabled during download

#### 2.3 Type Safety

- [ ] **Type Definitions Present**
  - All component props typed
  - Hook return types specified
  - API response types defined

- [ ] **No TypeScript Errors**
  - Run: `npm run type-check`
  - Zero TypeScript errors

---

### Stage 3: Test Quality Review

#### 3.1 Unit Tests (Vitest + React Testing Library)

**File**: `frontend/components/episodes/__tests__/DownloadButton.test.tsx`

- [ ] **Rendering Tests** (minimum 4):
  - Download button renders with icon
  - Download button renders with text (desktop)
  - Download button icon-only (mobile)
  - Download button disabled when no audio URL

- [ ] **Interaction Tests** (minimum 4):
  - Clicking download button triggers download
  - Download button shows loading state
  - Download button shows success state
  - Download button shows error state

- [ ] **Error Handling Tests** (minimum 3):
  - Rate limit error displays message
  - Unauthorized error displays message
  - File not found error displays message

- [ ] **Accessibility Tests** (minimum 5):
  - Download button has accessible label
  - Download button focusable by keyboard
  - Enter key triggers download
  - Loading state announced to screen reader
  - Error message announced to screen reader

**File**: `frontend/hooks/__tests__/useEpisodeDownload.test.ts`

- [ ] **Hook State Tests** (minimum 4):
  - Initial state is not downloading
  - Download sets isDownloading to true
  - Successful download sets isDownloading to false
  - Failed download sets error message

- [ ] **API Integration Tests** (minimum 4):
  - Download calls API with correct episode ID
  - Download handles 429 rate limit error
  - Download handles 403 unauthorized error
  - Download handles 404 not found error

#### 3.2 E2E Tests (Playwright)

**File**: `frontend/tests/e2e/episode-download.spec.ts`

- [ ] **Download Flow Tests** (minimum 3):
  - Download button visible on episode page
  - Clicking download button downloads file
  - Download button disabled for pending episode

- [ ] **Error Flow Tests** (minimum 3):
  - Rate limit error displays retry message
  - Unauthorized download shows error for private podcast
  - Missing audio file shows error message

- [ ] **Mobile Tests** (minimum 2):
  - Download button accessible on mobile viewport
  - Touch target size meets 44px requirement

---

### Stage 4: Accessibility Deep Dive

#### 4.1 Automated Accessibility Testing

- [ ] **axe DevTools Scan**
  - Run axe DevTools on episode player page
  - Run axe DevTools on episode list page
  - Zero critical violations
  - Zero serious violations

- [ ] **Lighthouse Accessibility Score**
  - Run Lighthouse audit
  - Accessibility score ≥ 90

#### 4.2 Manual Accessibility Testing

- [ ] **Keyboard Navigation**
  - Tab to download button
  - Press Enter → download triggered
  - Press Space → download triggered
  - Focus indicator visible

- [ ] **Screen Reader Testing**
  - VoiceOver (Mac) or NVDA (Windows)
  - Button announced with accessible name
  - Loading state announced
  - Error messages announced
  - Success feedback announced

#### 4.3 Color Contrast

- [ ] **WCAG AA Contrast Ratios**
  - Button text: ≥ 4.5:1
  - Icon: ≥ 3:1
  - Error text: ≥ 4.5:1
  - Link text: ≥ 4.5:1

**Verification**: Use DevTools contrast checker or online tool

---

### Stage 5: Mobile Responsiveness Deep Dive

#### 5.1 Touch Target Verification

**Test Viewports**:
- [ ] iPhone SE (320px width)
- [ ] iPhone 13 (390px width)
- [ ] iPad (768px width)
- [ ] Android (393px width)

**Touch Target Measurements**:
```typescript
// E2E test to verify touch target size
const box = await downloadButton.boundingBox();
expect(box?.width).toBeGreaterThanOrEqual(44);
expect(box?.height).toBeGreaterThanOrEqual(44);
```

#### 5.2 Layout Verification

- [ ] **Episode Player Page**
  - Mobile: Buttons stacked vertically
  - Desktop: Buttons horizontal
  - No overflow on any viewport
  - Text readable (font-size ≥ 16px, no auto-zoom)

- [ ] **Episode List Page**
  - Download button fits in list item
  - No overlap with other buttons
  - Spacing adequate for touch

#### 5.3 Real Device Testing

- [ ] **iOS Safari** (required)
  - Download triggers correctly
  - File name correct
  - File saves to Downloads folder

- [ ] **Chrome Android** (required)
  - Download triggers correctly
  - File name correct
  - Download notification shown

---

### Stage 6: Performance Review

- [ ] **Component Performance**
  - No unnecessary re-renders
  - Downloads don't block UI
  - Debouncing on rapid clicks (if applicable)

- [ ] **Bundle Size**
  - DownloadButton component lazy-loaded (if large)
  - No bloat from dependencies

- [ ] **Network Performance**
  - Download API call efficient
  - Error handling doesn't spam network

---

### Stage 7: Documentation Review

- [ ] **User-Facing Documentation**
  - `docs/user-guide.md` created
  - "Downloading Episodes" section present
  - How to download documented
  - Rate limits explained
  - Mobile instructions included

- [ ] **Developer Documentation**
  - `frontend/README.md` updated
  - DownloadButton component documented
  - useEpisodeDownload hook documented
  - Example usage provided

- [ ] **Code Comments**
  - Complex logic commented
  - Accessibility patterns explained
  - No redundant comments

---

### Stage 8: Security Review

- [ ] **XSS Prevention**
  - Episode name sanitized for filename
  - Path traversal characters removed
  - No dangerous HTML injection

- [ ] **CSRF Prevention**
  - Uses Authorization header (not cookies)
  - No CSRF vulnerability

- [ ] **Error Messages**
  - No sensitive data leaked in error messages
  - No internal implementation details exposed

---

### Stage 9: Definition of Done Verification

#### Code Quality ✅
- [ ] TDD followed (tests before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 85%
- [ ] No linting errors (`npm run lint`)
- [ ] No type errors (`npm run type-check`)
- [ ] No accessibility violations (axe DevTools)

#### Accessibility ✅
- [ ] WCAG 2.1 AA compliant
- [ ] Keyboard navigation works
- [ ] Screen reader compatible
- [ ] Touch targets ≥ 44x44px
- [ ] Color contrast ≥ 4.5:1
- [ ] Focus indicators visible

#### Mobile Responsiveness ✅
- [ ] Tested on iPhone SE (320px)
- [ ] Tested on iPhone 13 (390px)
- [ ] Tested on iPad (768px)
- [ ] Tested on Android Chrome (393px)
- [ ] iOS Safari downloads work
- [ ] No horizontal scrolling

#### Documentation ✅
- [ ] Design document exists: `docs/design/F030-Part2-Frontend-Download-UI.md`
- [ ] User guide created/updated: `docs/user-guide.md`
- [ ] Developer docs updated: `frontend/README.md`
- [ ] Implementation report generated: `docs/reports/F030-Part2-implementation-report.md`

#### Implementation ✅
- [ ] No TODOs in code
- [ ] No placeholder functions
- [ ] No stub implementations
- [ ] All error handling complete
- [ ] All user interactions implemented

---

## Severity Level Definitions

### CRITICAL 🔴 (Must Fix Before Merge)

Issues that BLOCK merge:

- Accessibility violations (keyboard navigation broken, no accessible names, touch targets < 44px)
- Download button not visible or not functional
- Tests failing
- Test coverage < 85%
- Critical user flows not tested
- TypeScript errors

**Pass Criteria**: ZERO CRITICAL issues

---

### HIGH 🟠 (Should Fix Before Merge)

Issues that SHOULD be fixed:

- Missing accessibility tests
- Mobile layout issues (not tested on real devices)
- Color contrast below 4.5:1
- Error handling gaps (generic error messages)
- Documentation incomplete

**Pass Criteria**: ZERO HIGH issues (or all documented and approved)

---

### MEDIUM 🟡 (Should Fix, Can Defer)

Issues that can be deferred:

- Code style inconsistencies
- Suboptimal patterns (code duplication)
- Missing edge case tests
- Documentation clarity issues

**Pass Criteria**: Acknowledged and tracked (issue created)

---

### LOW ⚪ (Nice to Have)

Suggestions, not requirements:

- Variable naming suggestions
- Refactoring opportunities
- Alternative approaches
- Performance optimizations

**Pass Criteria**: No action required

---

## Review Decision Matrix

### PASS ✅

Criteria for PASS:
- ✅ ZERO CRITICAL issues
- ✅ ZERO HIGH issues
- ✅ All checklists complete
- ✅ Test coverage ≥ 85%
- ✅ All tests passing
- ✅ Accessibility verified (WCAG 2.1 AA)
- ✅ Mobile responsiveness verified
- ✅ Documentation complete

**Action**: Approve for merge

---

### FAIL ❌

Criteria for FAIL:
- ❌ ANY CRITICAL issues
- ❌ Unresolved HIGH issues
- ❌ Test coverage < 85%
- ❌ Tests failing
- ❌ Accessibility violations
- ❌ Mobile responsiveness issues
- ❌ Documentation incomplete

**Action**: Create detailed issue list, send to AI Fixer Agent

---

## Code Review Report Template

Generate report in `docs/reports/F030-Part2-code-review-report.md`:

```markdown
# Code Review Report: F030-Part2 - Frontend Download UI

**Reviewed By**: AI Code Reviewer Agent
**Date**: YYYY-MM-DD
**Decision**: PASS ✅ / FAIL ❌

## Summary

[Brief summary of review findings]

## Critical Verification Checklists

### Accessibility Verification
- [x] Keyboard navigation works
- [x] Screen reader support present
- [x] WCAG 2.1 AA compliant
- [x] Accessibility tests present

### Mobile Responsiveness Verification
- [x] Touch targets ≥ 44x44px
- [x] Responsive layouts verified
- [x] Mobile device testing complete
- [x] iOS Safari downloads work

### Component Integration
- [x] Episode player page updated
- [x] Episode list page updated
- [x] No breaking changes

### TDD Compliance
- [x] Test coverage: XX% (≥ 85% ✅)
- [x] All tests passing: YY/YY ✅

## Issues Found

### CRITICAL Issues (0)
None

### HIGH Issues (0)
None

### MEDIUM Issues (N)
1. [Code style] Consider extracting filename sanitization to utility function

### LOW Issues (N)
1. [Suggestion] Consider adding download progress indicator for large files

## Test Coverage Analysis

- Total tests: 31
- Unit tests: 23 (DownloadButton: 15, useEpisodeDownload: 8)
- E2E tests: 8
- Coverage: XX%
- Uncovered lines: [list if any]

## Accessibility Verification

- axe DevTools scan: 0 violations ✅
- Keyboard navigation: Functional ✅
- Screen reader testing: Compatible ✅
- Touch targets: ≥ 44x44px ✅
- Color contrast: ≥ 4.5:1 ✅

## Mobile Responsiveness Verification

- iPhone SE (320px): ✅
- iPhone 13 (390px): ✅
- iPad (768px): ✅
- Android Chrome (393px): ✅
- iOS Safari downloads: ✅

## Documentation Review

- User guide: ✅
- Developer documentation: ✅
- Code comments: ✅

## Definition of Done

[✅/❌] All criteria met

## Recommendation

**PASS ✅** - Implementation meets all requirements and quality standards. Approved for merge.

**OR**

**FAIL ❌** - Critical/High issues must be resolved before merge. See issues list above.

## Next Steps

- [If PASS] Merge to main branch
- [If FAIL] Send to AI Fixer Agent with detailed issue list
```

---

## Post-Review Actions

### If PASS ✅

1. Generate code review report (PASS status)
2. Notify developer implementation approved
3. Ready for merge to main branch

### If FAIL ❌

1. Generate detailed code review report (FAIL status)
2. Create issue list with severity levels
3. Send to AI Fixer Agent for remediation
4. Re-review after fixes applied

---

**Remember**: Accessibility and mobile responsiveness are CRITICAL for frontend work. Be thorough but fair.
