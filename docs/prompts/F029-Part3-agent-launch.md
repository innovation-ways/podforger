# Agent Launch Prompts: F029-Part3 - Direct Share Links (Frontend Share UI & Embedded Player)

**Feature ID**: F029-Part3
**Design Document**: `docs/design/F029-Part3-Share-UI-Player.md`
**Created**: 2025-11-09

---

## Overview

This document contains the **copy-paste prompts** to launch each AI agent in sequence for implementing F029-Part3.

**Workflow**:
1. Launch **Developer Agent** → Implements feature → Generates implementation report
2. Launch **Code Reviewer Agent** → Reviews code → Generates review report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2

---

## Agent 1: Developer Agent

### Purpose
Implement the frontend share UI and embedded player following TDD.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing feature F029-Part3: Direct Share Links (Frontend Share UI & Embedded Player).

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F029-Part3-Share-UI-Player.md
2. Implementation Prompt: docs/prompts/F029-Part3-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. Part 1 Design: docs/design/F029-Part1-Share-Links-Database.md (dependency)
6. Part 2 Design: docs/design/F029-Part2-Public-API-Metadata.md (dependency)

YOUR MISSION:
Implement the frontend share UI and embedded player following strict Test-Driven Development (TDD):
- Write tests FIRST (RED phase)
- Write minimal code to pass (GREEN phase)
- Refactor for quality (BLUE phase)

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ Verify Parts 1 & 2 complete: share_token field exists, public API endpoints working
✅ Create ShareModal component: generate/revoke links, QR code, social share, clipboard copy
✅ Create AudioPlayer component: play/pause, seek, volume, speed, skip forward/backward
✅ Create PublicEpisodePage with SSR: generateMetadata function, meta tags server-side
✅ Create EmbeddedPlayer page: minimal iframe-friendly player
✅ Create QRCodeGenerator component: use qrcode.react library
✅ Create SocialShareButtons component: Twitter, LinkedIn, Facebook, Email
✅ Achieve 80%+ test coverage (45+ tests: 30 unit + 15 E2E)
✅ All tests must pass
✅ No linting/type errors (eslint, typescript)
✅ Lighthouse scores: SEO > 90, Performance > 85, Accessibility > 90

KEY VALIDATIONS:
- SSR working (meta tags in HTML source, no hydration errors)
- Clipboard API works (copy share link)
- Keyboard navigation works (Tab, Enter, Space)
- WCAG 2.1 AA compliant (color contrast, ARIA labels, screen reader)
- Audio player controls functional (play/pause, seek, volume, speed)
- E2E tests cover full share flow (generate → copy → access public page → play audio)

WORKFLOW:
1. Verify Parts 1 & 2 complete: alembic current, curl public API
2. Create feature branch: git checkout -b feature/F029-Part3-share-ui-player
3. Install dependencies: npm install qrcode.react dompurify
4. Write ShareModal tests (RED phase): 12+ tests
5. Write ShareModal component (GREEN phase)
6. Write AudioPlayer tests (RED phase): 10+ tests
7. Write AudioPlayer component (GREEN phase)
8. Write PublicEpisodePage tests (RED phase): 8+ tests
9. Write PublicEpisodePage with SSR (GREEN phase): generateMetadata function
10. Create QRCodeGenerator and SocialShareButtons components
11. Create EmbeddedPlayer page (minimal UI)
12. Write E2E tests (RED phase): 15+ tests
13. Refactor (BLUE phase): error handling, loading states, UI polish
14. Verify coverage: npm test -- --coverage (≥80%)
15. Run linting: npm run lint && npm run type-check
16. Run E2E tests: npm run test:e2e
17. Run Lighthouse: npm run lighthouse (SEO > 90)
18. Commit changes with descriptive message
19. Generate implementation report: docs/reports/F029-Part3-implementation-report.md

DELIVERABLES:
- Working code with 80%+ test coverage (45+ tests)
- All tests passing (unit + E2E)
- SSR working (meta tags in HTML source)
- Lighthouse scores met
- Implementation report

DO NOT:
❌ Skip tests
❌ Write implementation before tests
❌ Leave TODO comments
❌ Use `any` type in TypeScript
❌ Client-side render public page (must use SSR)
❌ Skip ARIA labels (accessibility)
❌ Skip HTML sanitization (XSS vulnerability)
❌ Commit broken code

Start by verifying Parts 1 & 2 complete, then begin TDD implementation.
```

### Expected Output
- Implementation complete
- File created: `docs/reports/F029-Part3-implementation-report.md`
- All tests passing (45+ tests)
- 80%+ coverage
- Lighthouse scores met
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review implementation against design document and quality standards, generate PASS/FAIL report.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing feature F029-Part3: Direct Share Links (Frontend Share UI & Embedded Player).

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F029-Part3-Share-UI-Player.md
2. Implementation Report: docs/reports/F029-Part3-implementation-report.md
3. Review Prompt: docs/prompts/F029-Part3-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the implemented code against design document and PodForger quality standards. Generate comprehensive code review report with PASS or FAIL decision.

REVIEW STAGES (follow in order):
1. Parts 1 & 2 Dependency Verification ⚠️ CRITICAL
   - Verify Part 1 migration applied: alembic current
   - Verify Part 2 public API endpoints working: curl /api/v1/public/episodes/share/{token}
   - Verify no broken dependencies

2. Frontend Components Verification ⚠️ CRITICAL
   - Verify 6 components exist: ShareModal, AudioPlayer, QRCodeGenerator, SocialShareButtons, PublicEpisodePage, EmbeddedPlayer
   - Verify ShareModal features: generate, copy, QR code, social share, revoke
   - Verify AudioPlayer features: play/pause, seek, volume, speed, skip

3. SSR & SEO Verification ⚠️ CRITICAL
   - Verify generateMetadata function exists
   - Verify meta tags in HTML source: curl http://localhost:3000/share/{token} | grep "og:"
   - Run Lighthouse: npm run lighthouse (SEO > 90, Performance > 85, Accessibility > 90)
   - Verify SSR works (no hydration errors)

4. TDD Compliance ⚠️ CRITICAL
   - Run tests: npm test
   - Verify 100% pass rate (expected 45+ tests: 30 unit + 15 E2E)
   - Check coverage: npm test -- --coverage (≥80%)
   - Run E2E tests: npm run test:e2e

5. Accessibility & UX Review ⚠️ HIGH
   - Run accessibility tests: npm run test:a11y
   - Verify keyboard navigation works (Tab, Enter, Space)
   - Verify ARIA labels present (audio player controls)
   - Verify color contrast ≥ 4.5:1 (WCAG AA)
   - Verify modal focus trap

6. Code Quality Review 📊 MEDIUM
   - Run linting: npm run lint
   - Run type check: npm run type-check
   - Verify JSDoc comments on components
   - Verify no `any` types
   - Verify error boundaries

7. Performance Review 📊 MEDIUM
   - Verify Lighthouse Core Web Vitals: LCP < 2.5s, CLS < 0.1, FCP < 1s, TTI < 3s
   - Verify bundle size optimized (ShareModal < 50 KB, AudioPlayer < 30 KB)

SEVERITY LEVELS:
🔴 CRITICAL: Missing components, meta tags, tests, SSR broken, accessibility violations → MUST FIX
🟠 HIGH: Test coverage < 80%, Lighthouse SEO < 90, keyboard navigation broken → SHOULD FIX
🟡 MEDIUM: Code style, missing docstrings → CAN DEFER
⚪ LOW: Suggestions only → NICE TO HAVE

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or unresolved HIGH issues

DELIVERABLES:
Generate code review report at: docs/reports/F029-Part3-code-review-report.md

The report must include:
- Review summary (all 7 stages)
- Issues found (categorized by severity)
- PASS/FAIL decision with justification
- Verification commands used
- Test coverage percentage
- Lighthouse scores
- Next steps (merge if PASS, fix if FAIL)

Start by verifying Parts 1 & 2 complete, then proceed with systematic review.
```

### Expected Output
- File created: `docs/reports/F029-Part3-code-review-report.md`
- Decision: PASS or FAIL
- If PASS: Code ready for merge, F029 complete
- If FAIL: Launch Fixer Agent (see below)

---

## Agent 3: Fixer Agent (Launch Only If Review FAILED)

### Purpose
Fix all CRITICAL and HIGH issues identified in code review report.

### When to Launch
**ONLY launch if Code Reviewer Agent returned FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for feature F029-Part3: Direct Share Links (Frontend Share UI & Embedded Player).

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F029-Part3-Share-UI-Player.md
2. Implementation Report: docs/reports/F029-Part3-implementation-report.md
3. Code Review Report: docs/reports/F029-Part3-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for feature F029-Part3 has FAILED. The code review report contains CRITICAL and HIGH severity issues that MUST be fixed before merge.

YOUR MISSION:
Fix all CRITICAL and HIGH issues while maintaining test coverage and code quality.

WORKFLOW:
1. Read code review report completely
2. Identify all CRITICAL issues (🔴)
3. Identify all HIGH issues (🟠)
4. For each issue:
   a. Understand what's wrong
   b. Fix the issue following TDD (write test if needed, then fix)
   c. Verify the fix works
   d. Document what you changed

5. After all fixes:
   - Run all tests: npm test
   - Verify 100% pass rate
   - Check coverage: npm test -- --coverage (≥80%)
   - Run E2E tests: npm run test:e2e
   - Run linting: npm run lint && npm run type-check
   - Run Lighthouse: npm run lighthouse (verify scores met)
   - Verify all checklists now pass

6. Commit fixes with descriptive message
7. Update implementation report with fixes made

CRITICAL FIXES EXAMPLES (will be in code review report):
- Parts 1 or 2 not complete
- Missing ShareModal or AudioPlayer components
- Missing PublicEpisodePage or SSR broken
- Missing meta tags in HTML source
- Test coverage < 80%
- Missing E2E tests
- Lighthouse SEO < 90
- Accessibility violations (WCAG)
- Missing keyboard navigation
- Linting or type errors

DO NOT:
❌ Skip any CRITICAL or HIGH issues
❌ Break existing tests while fixing
❌ Reduce test coverage
❌ Introduce new issues
❌ Leave TODO comments

AFTER FIXING:
Request a NEW code review by launching Code Reviewer Agent again (return to Agent 2).

Start by carefully reviewing all CRITICAL and HIGH issues, then fix them one by one.
```

### Expected Output
- All CRITICAL issues fixed
- All HIGH issues fixed
- Tests still passing (100%)
- Coverage still ≥80%
- Lighthouse scores met
- Ready for re-review

### Next Step After Fixing
**Return to Agent 2** (Code Reviewer) to re-review the code with fixes applied.

---

## Workflow Summary

```
┌──────────────────────────┐
│ 1. Launch Developer      │
│    Agent                 │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ Code Implemented         │
│ - ShareModal             │
│ - AudioPlayer            │
│ - PublicEpisodePage (SSR)│
│ - EmbeddedPlayer         │
│ - 45+ tests (80%+ cov)   │
│ - Lighthouse scores met  │
│ Report Generated         │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ 2. Launch Code Reviewer  │
│    Agent                 │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ Review Report Generated  │
│ Decision: PASS or FAIL?  │
└─────────┬────────────────┘
          │
    ┌─────┴─────┐
    │           │
    ▼           ▼
  PASS        FAIL
    │           │
    │           ▼
    │     ┌──────────────────────────┐
    │     │ 3. Launch Fixer Agent    │
    │     └─────────┬────────────────┘
    │               │
    │               ▼
    │         Fix Issues
    │               │
    │               └──────────┐
    │                          │
    ▼                          ▼
  MERGE              Return to Step 2
  F029 COMPLETE      (Re-review)
```

---

## Checklist for F029-Part3 Implementation

- [ ] Step 1: Design document created (`docs/design/F029-Part3-Share-UI-Player.md`)
- [ ] Step 2: Implementation prompt created (`docs/prompts/F029-Part3-implementation-prompt.md`)
- [ ] Step 3: Review prompt created (`docs/prompts/F029-Part3-review-prompt.md`)
- [ ] Step 4: Agent launch prompts created (`docs/prompts/F029-Part3-agent-launch.md` - this file)
- [ ] Step 5: Launched Developer Agent
- [ ] Step 6: Implementation completed
- [ ] Step 7: Implementation report generated (`docs/reports/F029-Part3-implementation-report.md`)
- [ ] Step 8: Launched Code Reviewer Agent
- [ ] Step 9: Code review report generated (`docs/reports/F029-Part3-code-review-report.md`)
- [ ] Step 10a: If PASSED - Ready for merge ✅ → F029 COMPLETE
- [ ] Step 10b: If FAILED - Launched Fixer Agent
- [ ] Step 11: Issues fixed, re-review completed
- [ ] Step 12: Final PASS, ready for merge ✅ → F029 COMPLETE

---

## Success Criteria

✅ All tests passing (45+ tests)
✅ Coverage ≥ 80%
✅ No CRITICAL or HIGH review issues
✅ SSR working (meta tags in HTML source)
✅ Lighthouse scores: SEO > 90, Performance > 85, Accessibility > 90
✅ WCAG 2.1 AA compliant
✅ Code review report shows PASS

---

**Document End**
