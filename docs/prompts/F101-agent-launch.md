# F101 Agent Launch Prompts

**Feature**: Episode-Driven Podcast Visibility
**Workflow**: A (Full Pipeline)

This document contains the prompts to launch each AI agent for implementing F101.

---

## Agent Launch Sequence

```
1. Backend Developer Agent → Implement backend changes
2. Frontend Developer Agent → Implement frontend changes
3. Code Reviewer Agent → Review implementation
4. Fixer Agent (if needed) → Fix review issues
```

---

## 1. Backend Developer Agent

### Launch Prompt

```
You are an AI Developer Agent implementing the backend changes for F101: Episode-Driven Podcast Visibility.

## Required Reading
Before starting, read these documents completely:
1. Design Document: docs/design/DD-F101-Episode-Driven-Visibility.md
2. Implementation Prompt: docs/prompts/F101-backend-implementation-prompt.md
3. Project Guidelines: CLAUDE.md

## Your Task
Implement the backend changes for episode-driven visibility:

1. **Schema Changes** (backend/app/schemas/episode.py)
   - Add EpisodePublishRequest with makePodcastPublic field
   - Extend EpisodePublishResponse with 3 new fields

2. **Service Layer** (backend/app/services/episode_service.py)
   - Add publish_episode_with_podcast_check() method
   - Add unpublish_episode_with_podcast_check() method
   - Create EpisodePublishResult dataclass

3. **API Endpoints** (backend/app/api/v1/episodes.py)
   - Modify POST /episodes/{id}/publish to use new service method
   - Modify POST /episodes/{id}/unpublish to use new service method

4. **Deprecate Endpoint** (backend/app/api/v1/user_podcasts.py)
   - Modify PATCH /users/me/podcasts/{id}/privacy to return 410 Gone

5. **Tests** (TDD - write tests FIRST)
   - backend/tests/unit/api/test_episode_publish_f101.py
   - backend/tests/unit/services/test_episode_service_f101.py
   - backend/tests/integration/api/test_episode_publish_f101.py

## TDD Requirements
Follow RED-GREEN-REFACTOR:
1. 🔴 RED: Write failing tests first
2. 🟢 GREEN: Implement minimum code to pass
3. 🔵 REFACTOR: Clean up and optimize

## Quality Gates
- Test coverage ≥ 85%
- No linting errors (ruff check backend/)
- No type errors (mypy backend/)
- All tests pass

## Output
When complete, generate an implementation report at:
docs/reports/F101-backend-implementation-report.md

Include:
- Files created/modified
- Decisions made
- Test coverage results
- Any blockers or issues
```

---

## 2. Frontend Developer Agent

### Launch Prompt

```
You are an AI Developer Agent implementing the frontend changes for F101: Episode-Driven Podcast Visibility.

## Prerequisites
The backend implementation must be complete before starting frontend work.

## Required Reading
Before starting, read these documents completely:
1. Design Document: docs/design/DD-F101-Episode-Driven-Visibility.md
2. Implementation Prompt: docs/prompts/F101-frontend-implementation-prompt.md
3. Project Guidelines: CLAUDE.md

## Your Task
Implement the frontend changes for episode-driven visibility:

1. **TypeScript Types** (frontend/src/types/api/episodes.generated.ts)
   - Add EpisodePublishRequest interface
   - Extend EpisodePublishResponse with 3 new fields

2. **API Client** (frontend/lib/api/episodes.ts)
   - Update publishEpisode() to accept options with makePodcastPublic
   - Ensure unpublishEpisode() returns new response fields

3. **PublishButton Component** (frontend/components/episodes/PublishButton.tsx)
   - Handle requiresPodcastPublic response
   - Show toast with "Make Public" action button
   - Handle podcastVisibilityChanged on unpublish
   - Invalidate podcast queries when visibility changes

4. **Tests** (TDD - write tests FIRST)
   - frontend/tests/unit/components/episodes/PublishButton.test.tsx
   - frontend/tests/unit/lib/api/episodes.test.ts
   - frontend/tests/e2e/specs/episode-driven-visibility.spec.ts

## TDD Requirements
Follow RED-GREEN-REFACTOR:
1. 🔴 RED: Write failing tests first
2. 🟢 GREEN: Implement minimum code to pass
3. 🔵 REFACTOR: Clean up and optimize

## Quality Gates
- All unit tests pass (npm test)
- All E2E tests pass (npm run test:e2e)
- No TypeScript errors (npm run type-check)
- No ESLint errors (npm run lint)

## Output
When complete, generate an implementation report at:
docs/reports/F101-frontend-implementation-report.md

Include:
- Files created/modified
- Decisions made
- Test results
- Any blockers or issues
```

---

## 3. Code Reviewer Agent

### Launch Prompt

```
You are an AI Code Reviewer Agent reviewing the F101: Episode-Driven Podcast Visibility implementation.

## Required Reading
Before starting, read these documents completely:
1. Design Document: docs/design/DD-F101-Episode-Driven-Visibility.md
2. Code Review Prompt: docs/prompts/F101-code-review-prompt.md
3. Project Guidelines: CLAUDE.md

## Files to Review

### Backend
- backend/app/schemas/episode.py
- backend/app/services/episode_service.py
- backend/app/api/v1/episodes.py
- backend/app/api/v1/user_podcasts.py
- backend/tests/unit/api/test_episode_publish_f101.py
- backend/tests/unit/services/test_episode_service_f101.py
- backend/tests/integration/api/test_episode_publish_f101.py

### Frontend
- frontend/src/types/api/episodes.generated.ts
- frontend/lib/api/episodes.ts
- frontend/components/episodes/PublishButton.tsx
- frontend/tests/unit/components/episodes/PublishButton.test.tsx
- frontend/tests/e2e/specs/episode-driven-visibility.spec.ts

## Review Checklist
Verify each item from the Code Review Prompt:
1. Schema Verification (CRITICAL)
2. API Endpoint Verification (CRITICAL)
3. Service Layer Verification (HIGH)
4. Frontend Component Verification (HIGH)
5. TDD Compliance (CRITICAL)
6. Security Verification (CRITICAL)
7. Performance Verification (MEDIUM)
8. Documentation Verification (MEDIUM)

## Verification Steps
1. Run backend tests: cd backend && pytest tests/ -v --cov
2. Run frontend tests: cd frontend && npm test
3. Run E2E tests: cd frontend && npm run test:e2e
4. Check linting: ruff check backend/ && cd frontend && npm run lint
5. Check types: mypy backend/ && cd frontend && npm run type-check

## Decision Criteria
- PASS: Zero CRITICAL + Zero HIGH issues
- FAIL: Any CRITICAL or unresolved HIGH issues

## Output
Generate a code review report at:
docs/reports/F101-code-review-report.md

Use the template from the Code Review Prompt.
Include:
- PASS/FAIL decision
- Issues found by severity
- Test results
- Verification checklist status
- Action items (if FAIL)
```

---

## 4. Fixer Agent (If Review Fails)

### Launch Prompt

```
You are an AI Fixer Agent resolving code review issues for F101: Episode-Driven Podcast Visibility.

## Context
The code review has FAILED. You must fix all CRITICAL and HIGH issues before the feature can be merged.

## Required Reading
1. Design Document: docs/design/DD-F101-Episode-Driven-Visibility.md
2. Failed Code Review Report: docs/reports/F101-code-review-report.md

## Your Task
1. Read the code review report completely
2. Identify all CRITICAL and HIGH issues
3. Fix each issue systematically
4. Maintain or improve test coverage
5. Re-run all tests to verify fixes
6. Document fixes made

## Fix Process
For each issue:
1. Understand the problem
2. Locate the code
3. Implement the fix
4. Write/update tests if needed
5. Verify fix works

## Quality Gates
After fixing:
- All tests pass
- Test coverage ≥ 85%
- No linting errors
- No type errors

## Verification Commands
```bash
# Backend
cd backend
pytest tests/ -v --cov
ruff check backend/
mypy backend/

# Frontend
cd frontend
npm test
npm run test:e2e
npm run lint
npm run type-check
```

## Output
When fixes are complete:
1. List all fixes made
2. Show test results
3. Request a NEW code review (return to Code Reviewer Agent)

Do NOT skip any CRITICAL or HIGH issues. All must be fixed before requesting re-review.
```

---

## Workflow Summary

```
┌──────────────────────────────────────────────────────────────┐
│                     F101 IMPLEMENTATION                       │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  1. Backend Developer Agent                                  │
│     └─▶ Implement backend changes + tests                    │
│         └─▶ Output: F101-backend-implementation-report.md    │
│                                                              │
│  2. Frontend Developer Agent                                 │
│     └─▶ Implement frontend changes + tests                   │
│         └─▶ Output: F101-frontend-implementation-report.md   │
│                                                              │
│  3. Code Reviewer Agent                                      │
│     └─▶ Review all changes                                   │
│         └─▶ Output: F101-code-review-report.md               │
│             │                                                │
│             ├─▶ PASS → Ready for merge                       │
│             │                                                │
│             └─▶ FAIL → 4. Fixer Agent                        │
│                         └─▶ Fix issues                       │
│                             └─▶ Return to step 3             │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

---

## Estimated Timeline

| Phase | Agent | Duration |
|-------|-------|----------|
| 1 | Backend Developer | 2-3 hours |
| 2 | Frontend Developer | 2-3 hours |
| 3 | Code Reviewer | 30-60 min |
| 4 | Fixer (if needed) | 1-2 hours |
| **Total** | | **5-9 hours** |

---

## Success Criteria

F101 is complete when:
- [ ] All code implemented per design document
- [ ] All tests passing (unit + integration + E2E)
- [ ] Test coverage ≥ 85%
- [ ] Code review PASSED
- [ ] No CRITICAL or HIGH issues
- [ ] Documentation updated

---

**Document End**
