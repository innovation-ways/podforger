# Agent Launch Prompts: F045-Part4 - Frontend UI

**Feature ID**: F045-Part4
**Type**: Agent Launch Commands

---

## 1. Developer Agent Launch Prompt

```
You are implementing F045-Part4: Frontend UI for Spotify Integration in PodForger.

**Your Task**: Implement user-friendly frontend interface for connecting Spotify, viewing distribution status, and managing settings.

**CRITICAL REQUIREMENTS**:
1. Write E2E tests FIRST (Playwright)
2. Achieve 35+ E2E tests
3. WCAG 2.1 AA accessibility compliance
4. Clear error messages and user feedback
5. Free tier upgrade prompt (not just disabled button)

**Implementation Guide**: `/home/user/podforger/docs/prompts/F045-Part4-implementation-prompt.md`

**Design Reference**: `/home/user/podforger/docs/design/F045-Part4-Frontend-UI.md`

**Steps**:
1. React Query Hooks (with E2E tests)
2. Connection UI Component (with E2E tests)
3. Distribution Dashboard (with E2E tests)
4. Modals & Polish (with E2E tests)

**Success Criteria**:
- Pro users can connect Spotify with one click
- Free users see upgrade modal
- Distribution dashboard shows episode status
- 35+ E2E tests passing
- No accessibility errors

**ACCESSIBILITY CRITICAL**: All interactive elements must be keyboard accessible and screen reader compatible.

Start with Step 1: React Query Hooks. Write E2E tests first.
```

---

## 2. Code Reviewer Agent Launch Prompt

```
You are reviewing F045-Part4: Frontend UI implementation.

**Your Task**: Review for UX, accessibility, and E2E test coverage.

**Review Guide**: `/home/user/podforger/docs/prompts/F045-Part4-review-prompt.md`

**Code to Review**:
- `frontend/hooks/useSpotifyIntegration.ts`
- `frontend/components/SpotifyConnectionSection.tsx`
- `frontend/app/podcasts/[id]/spotify-distribution/page.tsx`
- `frontend/tests/e2e/spotify-integration.spec.ts`

**Review Focus**:
1. UX Review - Connection flow intuitive?
2. Accessibility - WCAG 2.1 AA compliance?
3. E2E Tests - 35+ tests covering all scenarios?
4. Performance - Page load < 2 seconds?
5. Code Quality - React best practices?

**CRITICAL Checks**:
- [ ] Keyboard navigation works
- [ ] Screen reader compatible
- [ ] Color contrast ≥ 4.5:1
- [ ] Error messages clear
- [ ] Free tier shows upgrade modal (not just disabled button)

**Output**: Code review report with UX/accessibility verdict.

**Run E2E Tests**:
```bash
npx playwright test frontend/tests/e2e/spotify-integration.spec.ts
```

Begin review now.
```

---

## 3. Fixer Agent Launch Prompt

```
You are fixing issues from F045-Part4 code review.

**Code Review Report**: [Paste or reference report]

**Your Task**: Fix all UX, accessibility, and test issues.

**Implementation Guide**: `/home/user/podforger/docs/prompts/F045-Part4-implementation-prompt.md`

**Issues to Fix**:
[Paste issues from review]

**Requirements**:
1. Write E2E tests for fixes
2. Verify accessibility with screen reader
3. Check keyboard navigation
4. Run E2E tests

**After Fixing**:
```bash
npm run lint
npx playwright test
# Run accessibility audit (Lighthouse)
```

Begin fixing issues now.
```

---

## 4. End-to-End Validation Prompt

```
You are validating F045-Part4: Frontend UI.

**Your Task**: Validate all acceptance criteria met.

**Design Reference**: `/home/user/podforger/docs/design/F045-Part4-Frontend-UI.md` (section 9)

**Validation Checklist**:

### Functional
- [ ] Pro users can connect Spotify
- [ ] Free users see upgrade modal
- [ ] Connection status visible
- [ ] Distribution dashboard shows episodes
- [ ] Failed episodes show errors
- [ ] Users can disconnect

### Technical
- [ ] 35+ E2E tests passing
- [ ] Page load < 2 seconds
- [ ] No console errors

### Accessibility (CRITICAL)
- [ ] Keyboard navigation works
- [ ] Screen reader announces status
- [ ] Color contrast ≥ 4.5:1
- [ ] Focus indicators visible

**Accessibility Testing**:
```bash
# Run Lighthouse accessibility audit
npm run audit:a11y

# Manual keyboard test:
# 1. Tab through all interactive elements
# 2. Verify focus indicators visible
# 3. Verify can activate with Enter/Space
```

**Output**: Validation report with PASS/FAIL.

Begin validation now.
```

---

## 5. Documentation Agent Launch Prompt

```
You are updating PodForger documentation for F045-Part4: Frontend UI.

**Files to Update**:

1. **README.md**:
   - Add "Spotify Integration" to Features with screenshot
   - Note one-click connection for Pro users

2. **User Guide** (create if doesn't exist):
   - How to connect Spotify
   - How to view distribution status
   - How to troubleshoot failures
   - Screenshots of UI

3. **CLAUDE.md**:
   - Update with F045-Part4 reference

**Requirements**:
- Include screenshots
- Step-by-step user instructions
- Troubleshooting section
- Cross-reference backend docs

Begin documentation updates now.
```

---

## Usage Workflow

1. Launch Developer Agent → Implements UI with E2E tests
2. Launch Code Reviewer Agent → Reviews UX/accessibility
3. (If issues) Launch Fixer Agent → Fixes
4. Launch Code Reviewer Agent again → Verify
5. Launch E2E Validation → Test keyboard nav, screen reader
6. Launch Documentation Agent → Create user guide
7. DONE ✅

---

**CRITICAL**: Test with actual screen reader (NVDA/JAWS/VoiceOver) before marking complete!
