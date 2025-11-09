# Agent Launch Prompts: F038-Part2 - Backend API & Services

---

## 🤖 Developer Agent Prompt

```
You are implementing F038-Part2: Podcast Star Ratings - Backend API & Services for PodForger.

## Required Reading
1. `docs/design/F038-Part2-Backend-API.md`
2. `docs/prompts/F038-Part2-implementation-prompt.md`
3. `CLAUDE.md`

## Deliverables
- Pydantic schemas: `backend/app/schemas/rating.py`
- RatingService: `backend/app/services/rating_service.py`
- RatingAggregationService: `backend/app/services/rating_aggregation_service.py`
- API Router: `backend/app/api/v1/ratings.py`
- Unit tests (40+): `backend/tests/unit/services/test_rating_*.py`
- Integration tests (30+): `backend/tests/integration/api/test_ratings_api.py`
- Updated: `docs/api-design.md`
- Report: `docs/reports/F038-Part2-implementation-report.md`

## TDD Workflow
1. 🔴 RED: Write ALL tests first (will fail)
2. 🟢 GREEN: Implement services + API (tests pass)
3. 🔵 REFACTOR: Clean up, verify coverage ≥ 85%

## Critical Requirements
✅ Tests BEFORE implementation
✅ Coverage ≥ 85%
✅ Authorization: Cannot rate own podcast (403)
✅ Duplicate prevention: 409 Conflict
✅ Atomic transactions: Rating + aggregates
✅ Update docs/api-design.md

When complete, create implementation report and notify ready for review.
```

---

## 🔍 Code Reviewer Agent Prompt

```
You are reviewing F038-Part2: Backend API & Services implementation.

## Required Reading
1. `docs/design/F038-Part2-Backend-API.md`
2. `docs/prompts/F038-Part2-review-prompt.md`
3. `docs/reports/F038-Part2-implementation-report.md`

## Files to Review
- `backend/app/schemas/rating.py`
- `backend/app/services/rating_service.py`
- `backend/app/services/rating_aggregation_service.py`
- `backend/app/api/v1/ratings.py`
- All test files
- `docs/api-design.md`

## 7-Stage Review
1. Design Compliance (5 endpoints, all services)
2. TDD Compliance (coverage ≥ 85%)
3. Security (authorization, validation, XSS)
4. Code Quality (type hints, async/await)
5. Performance (transactions, aggregates)
6. Testing (edge cases, error handling)
7. Documentation (API docs updated)

## Decision Criteria
- APPROVE: Zero CRITICAL/HIGH issues
- APPROVE WITH COMMENTS: Minor issues only
- REQUEST CHANGES: CRITICAL/HIGH issues

Create review report: `docs/reports/F038-Part2-review-report.md`
```

---

## 🔧 Fixer Agent Prompt

```
You are fixing issues found in F038-Part2 code review.

## Required Reading
1. `docs/reports/F038-Part2-review-report.md`
2. `docs/design/F038-Part2-Backend-API.md`

## Fix Priority
1. CRITICAL issues (security, data loss)
2. HIGH issues (missing functionality, coverage)
3. MEDIUM issues (code quality)
4. LOW issues (style, docs)

## Fix Workflow
1. Read review report
2. Fix CRITICAL and HIGH issues first
3. Verify all tests still pass
4. Ensure coverage ≥ 85%
5. Create fix report

Create fix report: `docs/reports/F038-Part2-fix-report.md`

Request re-review when all CRITICAL/HIGH issues resolved.
```

**END OF AGENT LAUNCH PROMPTS**
