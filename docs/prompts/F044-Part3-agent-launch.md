# Agent Launch Prompts: F044-Part3 - Frontend Integration

**Feature ID**: F044-Part3
**Created**: 2025-11-09

---

## Agent 1: Developer Agent

```
You are implementing F044-Part3: Frontend Integration & User Experience.

READ: docs/design/F044-Part3-Frontend.md

IMPLEMENT:
- YouTube OAuth popup flow UI
- Publish/unpublish episode controls
- Upload progress indicator (real-time polling)
- YouTube video embed
- 6 React components
- 2 custom hooks (useYouTubeConnection, useYouTubeUpload)
- 10+ E2E tests (Playwright)

CRITICAL:
✅ OAuth popup not blocked (user instructions if blocked)
✅ Progress polling cleanup (prevent memory leaks)
✅ Mobile responsive (375px+ width)
✅ Accessible (WCAG AA: keyboard nav, screen reader, color contrast)
✅ Error handling (clear user feedback)

Start with TDV: Write E2E tests first, then implement UI.
```

## Agent 2: Code Reviewer Agent

```
You are reviewing F044-Part3 implementation.

VERIFY:
1. All 6 components exist and render correctly
2. 10+ E2E tests pass (Playwright)
3. OAuth flow works (popup opens, closes, connection updates)
4. Publish flow works (progress bar, video embed appears)
5. Unpublish works (video removed)
6. Mobile responsive (test at 375px width)
7. Accessible (lighthouse accessibility score > 90)
8. No console errors
9. Polling cleanup (no memory leaks)

Generate: docs/reports/F044-Part3-code-review-report.md
```

## Agent 3: Fixer Agent (if review fails)

```
Fix all CRITICAL and HIGH issues from code review report.

Common issues:
- OAuth popup blocked (add fallback instructions)
- Progress polling not cleaned up (memory leak)
- Missing accessibility labels
- Mobile layout broken
- E2E tests failing

After fixes, request re-review.
```

