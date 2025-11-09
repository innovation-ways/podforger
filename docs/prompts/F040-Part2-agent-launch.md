# Agent Launch Prompts: F040-Part2 - Content Moderation API Endpoints

---

## Agent 1: Developer Agent (Implementation)

```
Implement F040-Part2: Content Moderation API Endpoints.

DEPENDENCIES: F040-Part1 COMPLETE

DOCS:
- docs/design/F040-Part2-Content-Moderation-API.md
- docs/prompts/F040-Part2-implementation-prompt.md

TASKS (2-3 days):

Day 1: Core Endpoints (6 hours)
- POST /api/v1/moderation/submit
- GET /api/v1/moderation/jobs (admin, with filters/pagination)
- GET /api/v1/moderation/jobs/{id} (admin)
- Tests: 15+ integration tests

Day 2: Admin Actions & Settings (6 hours)
- POST /api/v1/moderation/jobs/{id}/approve (admin override)
- POST /api/v1/moderation/jobs/{id}/reject (admin)
- PATCH /api/v1/podcasts/{id}/moderation-settings
- Add audit logging for all actions
- Tests: 15+ integration tests

Day 3: Workflow Integration (6 hours)
- Integrate moderation with episode generation (after script, before audio)
- Add user notification on rejection (email + in-app)
- Update docs/api-design.md
- Create implementation report

TDD WORKFLOW: 🔴 RED → 🟢 GREEN → 🔵 REFACTOR

DONE WHEN:
✅ All 6 endpoints implemented
✅ Episode generation triggers moderation
✅ Tests ≥ 85% coverage, all passing
✅ docs/api-design.md updated

BEGIN!
```

---

## Agent 2: Code Reviewer Agent

```
Review F040-Part2: Content Moderation API implementation.

DOCS: docs/prompts/F040-Part2-review-prompt.md

REVIEW (6 stages):
1. Test Coverage (≥ 85%)
2. Test Execution (all pass)
3. Code Quality (ruff, mypy, bandit)
4. API Contract (matches spec)
5. Business Logic (authorization, workflow integration)
6. Documentation (docs/api-design.md updated)

OUTPUT: docs/reviews/F040-Part2-code-review-report.md

APPROVAL:
- APPROVED: Zero CRITICAL/HIGH, 85%+ coverage
- CHANGES REQUIRED: 1-3 HIGH issues
- REJECTED: Any CRITICAL

BEGIN REVIEW!
```

---

## Agent 3: Fixer Agent

```
Fix issues from F040-Part2 review.

READ: docs/reviews/F040-Part2-code-review-report.md

TASKS:
1. Fix CRITICAL issues first
2. Fix HIGH issues
3. Re-run tests + quality checks
4. Request re-review

FOR EACH FIX: 🔴 Test → 🟢 Fix → ✅ Verify

BEGIN FIXING!
```

---

**Ready to launch!**
